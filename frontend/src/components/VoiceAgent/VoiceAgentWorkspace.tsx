"use client";

import Link from "next/link";

import { Alert } from "@/components/ReusableUi/Alert";
import { Button } from "@/components/ReusableUi/Button";
import { CallStatus } from "@/components/VoiceAgent/CallStatus";
import { TranscriptPanel } from "@/components/VoiceAgent/TranscriptPanel";
import { useVoiceSession } from "@/hooks/useVoiceSession";

export function VoiceAgentWorkspace() {
  const {
    state,
    error,
    endMessage,
    transferNumber,
    hasDocuments,
    agentSpeaking,
    searching,
    muted,
    transcript,
    start,
    hangUp,
    toggleMute,
  } = useVoiceSession();

  const inCall = state === "connecting" || state === "live" || state === "ending";

  return (
    <div className="flex flex-col gap-5">
      <section className="panel p-5">
        <h1 className="font-display text-2xl font-bold">Voice Agent</h1>
        <p className="muted mt-1 max-w-2xl text-sm">
          Talk to your AI support agent in real time. It listens while it speaks, so you can interrupt
          it. Ask about the business, say goodbye to end the call, or ask for a human to be
          transferred. Headphones give the best results.
        </p>
      </section>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,22rem)_1fr]">
        <section className="panel flex flex-col items-center gap-5 p-6">
          <CallStatus state={state} agentSpeaking={agentSpeaking} searching={searching} muted={muted} />

          <div className="flex flex-wrap justify-center gap-2">
            {inCall ? (
              <>
                <Button variant="secondary" onClick={toggleMute} disabled={state !== "live"}>
                  {muted ? "Unmute" : "Mute"}
                </Button>
                <Button onClick={hangUp} disabled={state === "ending"} className="btn-danger">
                  {state === "ending" ? "Ending..." : "End call"}
                </Button>
              </>
            ) : (
              <Button onClick={() => void start()}>
                {state === "idle" ? "Start call" : "Start new call"}
              </Button>
            )}
          </div>

          <div className="flex w-full flex-col gap-2" aria-live="polite">
            {hasDocuments === false && inCall ? (
              <p className="alert alert-warning text-sm">
                No ready documents: the agent can&apos;t answer business questions yet.{" "}
                <Link href="/dashboard/knowledge-base" className="font-semibold underline">
                  Upload documents
                </Link>
              </p>
            ) : null}
            {transferNumber ? (
              <div className="alert alert-success text-sm">
                <p className="font-semibold">Connecting you to our team</p>
                <p className="mt-1">
                  Please call{" "}
                  <a href={`tel:${transferNumber.replace(/[^\d+]/g, "")}`} className="font-semibold underline">
                    {transferNumber}
                  </a>{" "}
                  to speak with a person.
                </p>
              </div>
            ) : null}
            {state === "ended" && endMessage ? <p className="muted text-center text-sm">{endMessage}</p> : null}
            {error ? <Alert tone="danger">{error}</Alert> : null}
          </div>
        </section>

        <TranscriptPanel entries={transcript} />
      </div>
    </div>
  );
}
