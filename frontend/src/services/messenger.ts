import { api } from "@/services/api";

export type MessengerPageOption = {
  id: number;
  page_id: string;
  name: string;
  category: string;
};

export type MessengerConversation = {
  id: number;
  channel: string;
  page_id: string;
  page_name: string;
  participant_id: string;
  participant_name: string;
  last_message_text: string;
  last_message_at: string | null;
  created_at: string;
  updated_at: string;
};

export type MessengerMessage = {
  id: number;
  direction: "inbound" | "outbound";
  text: string;
  provider_message_id: string;
  status: string;
  is_ai_generated: boolean;
  created_at: string;
};

export async function listMessengerPages() {
  const { data } = await api.get<MessengerPageOption[]>("/social/messenger/pages");
  return data;
}

export async function listMessengerConversations(pageId: string) {
  const { data } = await api.get<MessengerConversation[]>("/social/messenger/conversations", {
    params: { page_id: pageId },
  });
  return data;
}

export async function listMessengerMessages(conversationId: number) {
  const { data } = await api.get<MessengerMessage[]>(
    `/social/messenger/conversations/${conversationId}/messages`,
  );
  return data;
}

export async function sendMessengerMessage(conversationId: number, text: string) {
  const { data } = await api.post<MessengerMessage>(
    `/social/messenger/conversations/${conversationId}/messages`,
    { text },
  );
  return data;
}
