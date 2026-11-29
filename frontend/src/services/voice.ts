const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Microphone audio sent to the backend: 16 kHz, 16-bit, mono PCM. */
export const INPUT_SAMPLE_RATE = 16000;
/** Agent audio received from the backend: 24 kHz, 16-bit, mono PCM. */
export const OUTPUT_SAMPLE_RATE = 24000;

export type VoiceEndReason =
  | "user_hangup"
  | "agent_ended"
  | "transferred"
  | "time_limit"
  | "error"
  | "session_closed";

export type VoiceServerEvent =
  | {
      type: "ready";
      has_documents: boolean;
      max_seconds: number;
      output_sample_rate: number;
      /** BCP-47 language for the caller transcript, e.g. "en-US" ("" = auto). */
      language_code: string;
    }
  | { type: "transcript"; role: "user" | "agent"; text: string }
  | { type: "interrupted" }
  | { type: "turn_complete" }
  | { type: "tool"; name: string; status: "started" | "done" }
  | { type: "transfer"; number: string }
  | { type: "ended"; reason: VoiceEndReason }
  | { type: "error"; message: string; code: string };

export function getVoiceSocketUrl() {
  const url = new URL(API_URL);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = "/ws/voice/";
  url.search = "";
  return url.toString();
}

export function parseVoiceEvent(raw: string): VoiceServerEvent | null {
  try {
    const data = JSON.parse(raw);
    return data && typeof data.type === "string" ? (data as VoiceServerEvent) : null;
  } catch {
    return null;
  }
}

export const END_REASON_LABELS: Record<VoiceEndReason, string> = {
  user_hangup: "You ended the call.",
  agent_ended: "The assistant ended the call.",
  transferred: "You were transferred to our team.",
  time_limit: "The call reached its time limit.",
  error: "The call ended because of an error.",
  session_closed: "The call was closed.",
};
