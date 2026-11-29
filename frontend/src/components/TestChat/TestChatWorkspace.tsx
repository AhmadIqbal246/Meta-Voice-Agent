"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { Button } from "@/components/ReusableUi/Button";
import { ChatMessage } from "@/components/TestChat/ChatMessage";
import { useTestChat } from "@/hooks/useTestChat";
import { MAX_QUESTION_CHARS } from "@/services/knowledge";

const SUGGESTIONS = ["What are your opening hours?", "What is your refund policy?", "What's the capital of France?"];

export function TestChatWorkspace() {
  const { messages, sending, readyDocuments, send, clear } = useTestChat();
  const [text, setText] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, sending]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const value = text.trim();
    if (!value || sending) {
      return;
    }
    setText("");
    await send(value);
  }

  return (
    <section className="panel flex min-h-[560px] flex-col overflow-hidden">
      <div className="flex flex-col gap-3 border-b border-border p-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-bold">Test Chat</h1>
          <p className="muted mt-1 max-w-2xl text-sm">
            Ask questions the way a customer would. Answers use the same knowledge base and rules as
            the Messenger and WhatsApp assistant.
          </p>
        </div>
        <Button variant="secondary" onClick={clear} disabled={messages.length === 0 || sending}>
          Clear chat
        </Button>
      </div>

      {readyDocuments === 0 ? (
        <div className="m-5 mb-0">
          <p className="alert alert-warning text-sm">
            No ready documents yet: the assistant will say it doesn&apos;t have information.{" "}
            <Link href="/dashboard/knowledge-base" className="font-semibold underline">
              Upload documents
            </Link>
          </p>
        </div>
      ) : null}

      <div ref={scrollRef} className="chat-scroll flex-1" aria-live="polite">
        {messages.length === 0 ? (
          <div className="m-auto flex max-w-md flex-col items-center gap-3 text-center">
            <p className="muted text-sm">Try one of these:</p>
            <div className="flex flex-wrap justify-center gap-2">
              {SUGGESTIONS.map((suggestion) => (
                <Button key={suggestion} variant="secondary" disabled={sending} onClick={() => void send(suggestion)}>
                  {suggestion}
                </Button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((message) => <ChatMessage key={message.id} message={message} />)
        )}
        {sending ? (
          <div className="chat-bubble chat-bubble-agent muted flex items-center gap-2">
            <span className="spinner" aria-hidden="true" /> Thinking...
          </div>
        ) : null}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2 border-t border-border p-3">
        <label htmlFor="test-chat-input" className="sr-only">
          Your question
        </label>
        <input
          id="test-chat-input"
          className="field flex-1"
          value={text}
          maxLength={MAX_QUESTION_CHARS}
          onChange={(event) => setText(event.target.value)}
          placeholder="Ask a question about the business..."
          disabled={sending}
          autoComplete="off"
        />
        <Button type="submit" disabled={sending || !text.trim()}>
          {sending ? "Sending..." : "Send"}
        </Button>
      </form>
    </section>
  );
}
