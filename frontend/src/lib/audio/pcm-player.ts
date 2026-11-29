/**
 * Gapless playback of streamed 16-bit mono PCM chunks.
 *
 * Chunks are scheduled back-to-back on one AudioContext. `flush()` stops all
 * queued audio immediately; it's used when the caller interrupts the agent.
 */
export class PcmPlayer {
  private readonly context: AudioContext;
  private readonly sampleRate: number;
  private nextStartTime = 0;
  private readonly sources = new Set<AudioBufferSourceNode>();
  private drainWaiters: Array<() => void> = [];
  private closed = false;
  onActivityChange?: (playing: boolean) => void;

  constructor(sampleRate: number) {
    this.sampleRate = sampleRate;
    this.context = new AudioContext({ sampleRate });
  }

  async resume() {
    if (this.context.state === "suspended") {
      await this.context.resume();
    }
  }

  get playing() {
    return this.sources.size > 0;
  }

  play(chunk: ArrayBuffer) {
    if (this.closed || chunk.byteLength < 2) {
      return;
    }
    const usableBytes = chunk.byteLength - (chunk.byteLength % 2);
    const pcm = new Int16Array(chunk, 0, usableBytes / 2);
    const buffer = this.context.createBuffer(1, pcm.length, this.sampleRate);
    const channel = buffer.getChannelData(0);
    for (let i = 0; i < pcm.length; i += 1) {
      channel[i] = pcm[i] / 0x8000;
    }

    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    const startAt = Math.max(this.context.currentTime + 0.02, this.nextStartTime);
    source.start(startAt);
    this.nextStartTime = startAt + buffer.duration;

    const wasPlaying = this.playing;
    this.sources.add(source);
    if (!wasPlaying) {
      this.onActivityChange?.(true);
    }
    source.onended = () => {
      this.sources.delete(source);
      if (!this.playing) {
        this.onActivityChange?.(false);
        this.resolveDrain();
      }
    };
  }

  /** Stop everything that is playing or queued (barge-in). */
  flush() {
    for (const source of this.sources) {
      source.onended = null;
      try {
        source.stop();
      } catch {
        // already stopped
      }
    }
    const wasPlaying = this.playing;
    this.sources.clear();
    this.nextStartTime = 0;
    if (wasPlaying) {
      this.onActivityChange?.(false);
    }
    this.resolveDrain();
  }

  /** Resolves when queued audio has finished playing (or after `timeoutMs`). */
  waitUntilDrained(timeoutMs: number) {
    if (!this.playing) {
      return Promise.resolve();
    }
    return new Promise<void>((resolve) => {
      const timer = window.setTimeout(resolve, timeoutMs);
      this.drainWaiters.push(() => {
        window.clearTimeout(timer);
        resolve();
      });
    });
  }

  async close() {
    if (this.closed) {
      return;
    }
    this.flush();
    this.closed = true;
    try {
      await this.context.close();
    } catch {
      // ignore
    }
  }

  private resolveDrain() {
    const waiters = this.drainWaiters;
    this.drainWaiters = [];
    waiters.forEach((resolve) => resolve());
  }
}
