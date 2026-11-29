/**
 * AudioWorklet: microphone → 16 kHz, 16-bit mono PCM frames (~40 ms each).
 *
 * Served as a static file because AudioWorklet modules are loaded by URL.
 * If the AudioContext already runs at the target rate, no resampling happens;
 * otherwise samples are linearly interpolated down to the target rate.
 */
class PcmRecorderProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const target = (options && options.processorOptions && options.processorOptions.targetSampleRate) || 16000;
    this.ratio = sampleRate / target; // `sampleRate` is a global in AudioWorkletGlobalScope
    this.frameSize = Math.round(target * 0.04);
    this.frame = new Int16Array(this.frameSize);
    this.offset = 0;
    this.position = 0;
    this.previous = 0;
  }

  process(inputs) {
    const input = inputs[0] && inputs[0][0];
    if (!input || input.length === 0) {
      return true;
    }
    while (this.position < input.length) {
      const index = Math.floor(this.position);
      const fraction = this.position - index;
      const current = index >= 0 ? input[index] : this.previous;
      const next = index + 1 < input.length ? input[index + 1] : current;
      let sample = current + (next - current) * fraction;
      sample = Math.max(-1, Math.min(1, sample));
      this.frame[this.offset++] = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
      if (this.offset === this.frameSize) {
        this.port.postMessage(this.frame.buffer, [this.frame.buffer]);
        this.frame = new Int16Array(this.frameSize);
        this.offset = 0;
      }
      this.position += this.ratio;
    }
    this.position -= input.length;
    this.previous = input[input.length - 1];
    return true;
  }
}

registerProcessor("pcm-recorder", PcmRecorderProcessor);
