"use client";

import { useCallback, useEffect, useState } from "react";

import { getErrorMessage } from "@/services/api";
import {
  listMessengerConversations,
  listMessengerMessages,
  listMessengerPages,
  sendMessengerMessage,
  type MessengerConversation,
  type MessengerMessage,
  type MessengerPageOption,
} from "@/services/messenger";

export function useMessengerData() {
  const [pages, setPages] = useState<MessengerPageOption[]>([]);
  const [selectedPageId, setSelectedPageId] = useState("");
  const [conversations, setConversations] = useState<MessengerConversation[]>([]);
  const [selectedConversationId, setSelectedConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<MessengerMessage[]>([]);
  const [loadingPages, setLoadingPages] = useState(true);
  const [loadingConversations, setLoadingConversations] = useState(false);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const loadPages = useCallback(async () => {
    setLoadingPages(true);
    setError("");
    try {
      const data = await listMessengerPages();
      setPages(data);
      setSelectedPageId((current) => {
        if (current && data.some((page) => page.page_id === current)) {
          return current;
        }
        return data[0]?.page_id || "";
      });
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load Facebook Pages."));
    } finally {
      setLoadingPages(false);
    }
  }, []);

  const loadConversations = useCallback(async (pageId: string) => {
    if (!pageId) {
      setConversations([]);
      return;
    }
    setLoadingConversations(true);
    setError("");
    try {
      const data = await listMessengerConversations(pageId);
      setConversations(data);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load conversations."));
    } finally {
      setLoadingConversations(false);
    }
  }, []);

  const loadMessages = useCallback(async (conversationId: number) => {
    setLoadingMessages(true);
    setError("");
    try {
      const data = await listMessengerMessages(conversationId);
      setMessages(data);
    } catch (err) {
      setError(getErrorMessage(err, "Unable to load messages."));
    } finally {
      setLoadingMessages(false);
    }
  }, []);

  useEffect(() => {
    void loadPages();
  }, [loadPages]);

  useEffect(() => {
    setSelectedConversationId(null);
    setMessages([]);
    void loadConversations(selectedPageId);
  }, [selectedPageId, loadConversations]);

  useEffect(() => {
    if (selectedConversationId == null) {
      setMessages([]);
      return;
    }
    void loadMessages(selectedConversationId);
  }, [selectedConversationId, loadMessages]);

  const sendReply = useCallback(
    async (text: string) => {
      if (selectedConversationId == null) {
        return;
      }
      setSending(true);
      setError("");
      try {
        const created = await sendMessengerMessage(selectedConversationId, text);
        setMessages((prev) => [...prev, created]);
        await loadConversations(selectedPageId);
      } catch (err) {
        setError(getErrorMessage(err, "Unable to send message."));
        throw err;
      } finally {
        setSending(false);
      }
    },
    [selectedConversationId, selectedPageId, loadConversations],
  );

  const refreshAll = useCallback(async () => {
    setLoadingPages(true);
    setError("");
    try {
      const data = await listMessengerPages();
      setPages(data);
      const nextPageId =
        selectedPageId && data.some((page) => page.page_id === selectedPageId)
          ? selectedPageId
          : data[0]?.page_id || "";
      setSelectedPageId(nextPageId);
      if (nextPageId) {
        await loadConversations(nextPageId);
      } else {
        setConversations([]);
      }
      if (selectedConversationId != null) {
        await loadMessages(selectedConversationId);
      }
    } catch (err) {
      setError(getErrorMessage(err, "Unable to refresh Messenger data."));
    } finally {
      setLoadingPages(false);
    }
  }, [selectedPageId, selectedConversationId, loadConversations, loadMessages]);

  return {
    pages,
    selectedPageId,
    setSelectedPageId,
    conversations,
    selectedConversationId,
    setSelectedConversationId,
    messages,
    loadingPages,
    loadingConversations,
    loadingMessages,
    sending,
    error,
    refreshAll,
    sendReply,
  };
}
