/**
 * Caller transcript produced in the browser with a FIXED language.
 *
 * Why: Gemini Live's input transcription auto-detects the language of every
 * utterance on the Gemini Developer API (the language hint is ignored there),
 * so accented English is sometimes written in Hindi/Telugu script. The Web
 * Speech API lets us pin the language (e.g. "en-US").
 *
 * This only drives the on-screen transcript. The AI never sees this text; it
 * listens to the raw audio stream.
 */

type RecognitionAlternative = { transcript: string };
type RecognitionResult = { isFinal: boolean; length: number; [index: number]: RecognitionAlternative };
type RecognitionResultEvent = {
  resultIndex: number;
  results: { length: number; [index: number]: RecognitionResult };
};
type RecognitionErrorEvent = { error: string };

type BrowserSpeechRecognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: RecognitionResultEvent) => void) | null;
  onerror: ((event: RecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};

type RecognitionConstructor = new () => BrowserSpeechRecognition;

/** Errors after which recognition can't work in this session. */
const FATAL_ERRORS = new Set(["not-allowed", "service-not-allowed", "audio-capture", "network", "language-not-supported"]);
const MAX_RESTARTS_PER_MINUTE = 20;

function getRecognitionConstructor(): RecognitionConstructor | null {
  if (typeof window === "undefined") {
    return null;
  }
  const scope = window as unknown as {
    SpeechRecognition?: RecognitionConstructor;
    webkitSpeechRecognition?: RecognitionConstructor;
  };
  return scope.SpeechRecognition ?? scope.webkitSpeechRecognition ?? null;
}

export type TranscriberCallbacks = {
  /** Text of the utterance in progress (`final=false`) or a finished utterance (`final=true`). */
  onText: (text: string, final: boolean) => void;
  /** Recognition stopped working permanently; switch to the fallback transcript. */
  onUnavailable: (reason: string) => void;
};

export class SpeechTranscriber {
  private recognition: BrowserSpeechRecognition | null = null;
  private running = false;
  private paused = false;
  private restartTimes: number[] = [];

  constructor(private readonly callbacks: TranscriberCallbacks) {}

  static isSupported() {
    return getRecognitionConstructor() !== null;
  }

  /** Start transcribing in `language` (BCP-47, e.g. "en-US"). Returns false if unsupported. */
  start(language: string) {
    const Recognition = getRecognitionConstructor();
    if (!Recognition || !language) {
      return false;
    }
    const recognition = new Recognition();
    recognition.lang = language;
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => this.handleResult(event);
    recognition.onerror = (event) => this.handleError(event.error);
    // Browsers end recognition after silence or ~1 minute; restart while the call runs.
    recognition.onend = () => this.handleEnd();
    this.recognition = recognition;
    this.running = true;
    this.paused = false;
    return this.safeStart();
  }

  /** Stop listening temporarily (e.g. while muted). */
  pause() {
    if (!this.running || this.paused) {
      return;
    }
    this.paused = true;
    this.recognition?.abort();
  }

  resume() {
    if (!this.running || !this.paused) {
      return;
    }
    this.paused = false;
    this.safeStart();
  }

  stop() {
    this.running = false;
    this.paused = false;
    const recognition = this.recognition;
    this.recognition = null;
    if (recognition) {
      recognition.onresult = null;
      recognition.onerror = null;
      recognition.onend = null;
      try {
        recognition.abort();
      } catch {
        // already stopped
      }
    }
  }

  private handleResult(event: RecognitionResultEvent) {
    let interim = "";
    for (let i = event.resultIndex; i < event.results.length; i += 1) {
      const result = event.results[i];
      const text = result[0]?.transcript ?? "";
      if (result.isFinal) {
        const finalText = text.trim();
        if (finalText) {
          this.callbacks.onText(finalText, true);
        }
      } else {
        interim += text;
      }
    }
    const interimText = interim.trim();
    if (interimText) {
      this.callbacks.onText(interimText, false);
    }
  }

  private handleError(error: string) {
    if (error === "no-speech" || error === "aborted") {
      return; // normal: silence, or our own pause/stop
    }
    if (FATAL_ERRORS.has(error)) {
      this.stop();
      this.callbacks.onUnavailable(error);
    }
  }

  private handleEnd() {
    if (!this.running || this.paused) {
      return;
    }
    const now = Date.now();
    this.restartTimes = this.restartTimes.filter((time) => now - time < 60000);
    if (this.restartTimes.length >= MAX_RESTARTS_PER_MINUTE) {
      // Something keeps killing recognition; give up instead of looping.
      this.stop();
      this.callbacks.onUnavailable("restart-loop");
      return;
    }
    this.restartTimes.push(now);
    this.safeStart();
  }

  private safeStart() {
    try {
      this.recognition?.start();
      return true;
    } catch {
      // start() throws if already started; that's fine.
      return true;
    }
  }
}
