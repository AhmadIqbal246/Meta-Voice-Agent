"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { getErrorMessage } from "@/services/api";
import {
  listDocuments,
  sendTestChat,
  type ChatHistoryItem,
  type ChatRole,
} from "@/services/knowledge";

export type TestChatMessage = {
  id: number;
  role: ChatRole;
  text: string;
  sources: string[];
  failed: boolean;
};

const HISTORY_LIMIT = 6;

export function useTestChat() {
  const [messages, setMessages] = useState<TestChatMessage[]>([]);
  const [sending, setSending] = useState(false);
  const [readyDocuments, setReadyDocuments] = useState<number | null>(null);
  const nextId = useRef(1);

  useEffect(() => {
    let active = true;
    listDocuments()
      .then((documents) => {
        if (active) {
          setReadyDocuments(documents.filter((document) => document.status === "ready").length);
        }
      })
      .catch(() => {
        if (active) {
          setReadyDocuments(null);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const send = useCallback(
    async (question: string) => {
      const text = question.trim();
      if (!text || sending) {
        return;
      }
      const history: ChatHistoryItem[] = messages
        .filter((message) => !message.failed)
        .slice(-HISTORY_LIMIT)
        .map(({ role, text: messageText }) => ({ role, text: messageText }));

      const userMessage: TestChatMessage = {
        id: nextId.current++,
        role: "user",
        text,
        sources: [],
        failed: false,
      };
      setMessages((current) => [...current, userMessage]);
      setSending(true);
      try {
        const response = await sendTestChat(text, history);
        setReadyDocuments((current) => (response.has_documents ? Math.max(current ?? 0, 1) : 0));
        setMessages((current) => [
          ...current,
          {
            id: nextId.current++,
            role: "assistant",
            text: response.answer,
            sources: response.sources,
            failed: response.error,
          },
        ]);
      } catch (err) {
        setMessages((current) => [
          ...current,
          {
            id: nextId.current++,
            role: "assistant",
            text: getErrorMessage(err, "The assistant could not answer. Try again."),
            sources: [],
            failed: true,
          },
        ]);
      } finally {
        setSending(false);
      }
    },
    [messages, sending],
  );

  const clear = useCallback(() => setMessages([]), []);

  return { messages, sending, readyDocuments, send, clear };
}
