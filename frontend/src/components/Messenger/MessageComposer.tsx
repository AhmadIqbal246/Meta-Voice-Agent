"use client";

import { FormEvent, useState } from "react";

import { Button } from "@/components/ReusableUi/Button";

type MessageComposerProps = {
  disabled: boolean;
  sending: boolean;
  onSend: (text: string) => Promise<void>;
};

export function MessageComposer({ disabled, sending, onSend }: MessageComposerProps) {
  const [text, setText] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const value = text.trim();
    if (!value || disabled || sending) {
      return;
    }
    await onSend(value);
    setText("");
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-2 border-t border-border p-3">
      <input
        className="form-input flex-1"
        value={text}
        onChange={(event) => setText(event.target.value)}
        placeholder="Type a reply..."
        disabled={disabled || sending}
      />
      <Button type="submit" disabled={disabled || sending || !text.trim()}>
        {sending ? "Sending..." : "Send"}
      </Button>
    </form>
  );
}
