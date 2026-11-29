"use client";

import { useEffect, useRef } from "react";

import type { TranscriptEntry } from "@/hooks/useVoiceSession";

export function TranscriptPanel({ entries }: { entries: TranscriptEntry[] }) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [entries]);

  return (
    <section className="panel flex min-h-[420px] flex-col overflow-hidden">
      <div className="border-b border-border p-4">
        <h2 className="font-display text-lg font-bold">Live transcript</h2>
      </div>
      <div ref={scrollRef} className="chat-scroll max-h-[520px] flex-1">
        {entries.length === 0 ? (
          <p className="muted m-auto text-sm">The conversation will appear here.</p>
        ) : (
          entries.map((entry) => (
            <div key={entry.id} className={`flex flex-col gap-1 ${entry.role === "user" ? "items-end" : "items-start"}`}>
              <span className="muted text-xs">{entry.role === "user" ? "You" : "Assistant"}</span>
              <div className={`chat-bubble ${entry.role === "user" ? "chat-bubble-user" : "chat-bubble-agent"}`}>
                {entry.text}
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}
