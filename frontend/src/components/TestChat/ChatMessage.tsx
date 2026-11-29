import type { TestChatMessage } from "@/hooks/useTestChat";

export function ChatMessage({ message }: { message: TestChatMessage }) {
  const isUser = message.role === "user";
  const bubbleClass = isUser
    ? "chat-bubble-user"
    : `chat-bubble-agent ${message.failed ? "chat-bubble-error" : ""}`;

  return (
    <div className={`flex flex-col gap-1 ${isUser ? "items-end" : "items-start"}`}>
      <div className={`chat-bubble ${bubbleClass}`}>{message.text}</div>
      {!isUser && message.sources.length > 0 ? (
        <div className="flex max-w-[80%] flex-wrap items-center gap-1.5 text-xs">
          <span className="muted">Sources:</span>
          {message.sources.map((source) => (
            <span key={source} className="badge badge-muted">
              {source}
            </span>
          ))}
        </div>
      ) : null}
    </div>
  );
}
