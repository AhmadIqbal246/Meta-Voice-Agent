import type { CallState } from "@/hooks/useVoiceSession";

type CallStatusProps = {
  state: CallState;
  agentSpeaking: boolean;
  searching: boolean;
  muted: boolean;
};

function describe({ state, agentSpeaking, searching, muted }: CallStatusProps) {
  switch (state) {
    case "idle":
      return { label: "Ready", detail: "Start a call to talk with the assistant.", orb: "" };
    case "connecting":
      return { label: "Connecting", detail: "Setting up the call...", orb: "" };
    case "live":
      if (searching) {
        return { label: "Searching", detail: "Looking up the knowledge base...", orb: "voice-orb-listening" };
      }
      if (agentSpeaking) {
        return { label: "Speaking", detail: "You can interrupt at any time.", orb: "voice-orb-speaking" };
      }
      return {
        label: muted ? "Muted" : "Listening",
        detail: muted ? "Your microphone is muted." : "Go ahead, the assistant is listening.",
        orb: muted ? "" : "voice-orb-listening",
      };
    case "ending":
      return { label: "Ending", detail: "Finishing the call...", orb: agentSpeaking ? "voice-orb-speaking" : "" };
    case "ended":
      return { label: "Call ended", detail: "", orb: "" };
    case "error":
      return { label: "Error", detail: "", orb: "voice-orb-error" };
  }
}

export function CallStatus(props: CallStatusProps) {
  const { label, detail, orb } = describe(props);
  return (
    <div className="flex flex-col items-center gap-4 text-center" aria-live="polite">
      <div className={`voice-orb ${orb}`}>
        {props.state === "connecting" ? <span className="spinner" aria-hidden="true" /> : label}
      </div>
      {detail ? <p className="muted text-sm">{detail}</p> : null}
    </div>
  );
}
