"use client";

import type { MessengerMessage } from "@/services/messenger";

type MessageThreadProps = {
  messages: MessengerMessage[];
  loading: boolean;
};

export function MessageThread({ messages, loading }: MessageThreadProps) {
  if (loading) {
    return <p className="muted p-4 text-sm">Loading messages...</p>;
  }
  if (messages.length === 0) {
    return <p className="muted p-4 text-sm">No messages in this conversation.</p>;
  }
  return (
    <div className="flex flex-1 flex-col gap-3 overflow-y-auto p-4">
      {messages.map((message) => {
        const outbound = message.direction === "outbound";
        return (
          <div
            key={message.id}
            className={`max-w-[80%] rounded-[var(--radius-sm)] px-3 py-2 text-sm ${
              outbound
                ? "ml-auto bg-accent text-accent-fg"
                : "mr-auto border border-border bg-bg-muted"
            }`}
          >
            <p>{message.text || "—"}</p>
            <p className={`mt-1 text-xs ${outbound ? "opacity-80" : "muted"}`}>
              {new Date(message.created_at).toLocaleString()} · {message.status}
              {message.is_ai_generated ? " · AI reply" : ""}
            </p>
          </div>
        );
      })}
    </div>
  );
}
