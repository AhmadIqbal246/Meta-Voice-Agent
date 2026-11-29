import { api } from "@/services/api";

export type WebhookEvent = {
  id: number;
  object_type: string;
  field: string;
  entry_id: string;
  event_kind: string;
  sender_id: string;
  message_text: string;
  payload: Record<string, unknown>;
  received_at: string;
};

export async function listWebhookEvents() {
  const { data } = await api.get<WebhookEvent[]>("/social/webhooks/events");
  return data;
}
