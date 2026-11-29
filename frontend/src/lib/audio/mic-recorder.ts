/**
 * Captures the microphone and emits 16 kHz, 16-bit mono PCM frames.
 */
const WORKLET_URL = "/audio/pcm-recorder-worklet.js";
const WORKLET_NAME = "pcm-recorder";

export class MicPermissionError extends Error {}
export class AudioUnsupportedError extends Error {}

export class MicRecorder {
  private stream: MediaStream | null = null;
  private context: AudioContext | null = null;
  private node: AudioWorkletNode | null = null;

  static isSupported() {
    return (
      typeof window !== "undefined" &&
      !!navigator.mediaDevices?.getUserMedia &&
      typeof AudioWorkletNode !== "undefined"
    );
  }

  /** Ask for microphone permission. Call this from a user gesture. */
  async requestMicrophone() {
    if (!MicRecorder.isSupported()) {
      throw new AudioUnsupportedError("This browser does not support live audio. Try Chrome or Edge.");
    }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
    } catch (err) {
      const name = err instanceof DOMException ? err.name : "";
      if (name === "NotAllowedError" || name === "SecurityError") {
        throw new MicPermissionError("Microphone access was blocked. Allow it in the browser and try again.");
      }
      if (name === "NotFoundError" || name === "OverconstrainedError") {
        throw new MicPermissionError("No microphone was found.");
      }
      throw new MicPermissionError("Could not access the microphone.");
    }
  }

  /** Start streaming frames to `onFrame`. `requestMicrophone()` must have succeeded. */
  async start(targetSampleRate: number, onFrame: (frame: ArrayBuffer) => void) {
    if (!this.stream) {
      throw new MicPermissionError("Microphone is not available.");
    }
    // Prefer a context at the target rate so the browser resamples with proper
    // filtering; fall back to the default rate where that isn't supported.
    let context: AudioContext;
    let source: MediaStreamAudioSourceNode;
    try {
      context = new AudioContext({ sampleRate: targetSampleRate });
      source = context.createMediaStreamSource(this.stream);
    } catch {
      context = new AudioContext();
      source = context.createMediaStreamSource(this.stream);
    }
    this.context = context;
    await context.audioWorklet.addModule(WORKLET_URL);
    const node = new AudioWorkletNode(context, WORKLET_NAME, {
      processorOptions: { targetSampleRate },
    });
    node.port.onmessage = (event: MessageEvent<ArrayBuffer>) => onFrame(event.data);
    source.connect(node);
    // The worklet writes no output; connecting keeps it in the render graph.
    node.connect(context.destination);
    this.node = node;
    if (context.state === "suspended") {
      await context.resume();
    }
  }

  setMuted(muted: boolean) {
    this.stream?.getAudioTracks().forEach((track) => {
      track.enabled = !muted; // a disabled track produces silence
    });
  }

  async stop() {
    if (this.node) {
      this.node.port.onmessage = null;
      this.node.disconnect();
      this.node = null;
    }
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    if (this.context) {
      try {
        await this.context.close();
      } catch {
        // ignore
      }
      this.context = null;
    }
  }
}
