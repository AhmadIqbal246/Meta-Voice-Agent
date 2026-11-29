"use client";

import type { MessengerConversation } from "@/services/messenger";

type ConversationListProps = {
  conversations: MessengerConversation[];
  selectedId: number | null;
  loading: boolean;
  onSelect: (id: number) => void;
};

export function ConversationList({
  conversations,
  selectedId,
  loading,
  onSelect,
}: ConversationListProps) {
  if (loading) {
    return <p className="muted p-4 text-sm">Loading conversations...</p>;
  }
  if (conversations.length === 0) {
    return (
      <p className="muted p-4 text-sm">
        No conversations yet. Message this Page from Messenger, then refresh.
      </p>
    );
  }
  return (
    <ul className="divide-y divide-border">
      {conversations.map((conversation) => {
        const active = conversation.id === selectedId;
        return (
          <li key={conversation.id}>
            <button
              type="button"
              className={`w-full cursor-pointer px-4 py-3 text-left ${
                active ? "bg-bg-muted" : "hover:bg-bg-muted/60"
              }`}
              onClick={() => onSelect(conversation.id)}
            >
              <p className="font-medium">
                {conversation.participant_name || conversation.participant_id}
              </p>
              <p className="muted mt-1 line-clamp-1 text-sm">
                {conversation.last_message_text || "No messages yet"}
              </p>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
