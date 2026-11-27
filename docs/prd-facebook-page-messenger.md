# PRD: Facebook Page Messenger (Assignment 2)

## 1. Summary

Implement basic Facebook Messenger messaging in Signal Desk so a logged-in user can select a connected Facebook Page, receive inbound messages via Meta Page webhooks, send replies through the Messenger Send API, and view conversation history in the dashboard.

WhatsApp messaging is treated as already delivered. This PRD covers **Facebook Page Messenger only**.

## 2. Goals

- Complete the Messenger half of Assignment 2 messaging flow.
- Reuse the existing webhook endpoint and connected `FacebookPage` records.
- Keep scope to basic send/receive + history (no AI chatbot).

## 3. Non-goals

- AI auto-replies or chatbot flows
- Broadcast / bulk messaging
- Template message builders beyond plain text
- Instagram messaging
- Changing Facebook Login / Connect OAuth (except scopes if Messenger requires them)
- Redesigning WhatsApp (already considered done)

## 4. Current baseline

| Area | Status |
|---|---|
| Facebook Connect + Page sync (`FacebookPage` + page access token) | Done |
| Webhook verify + receive (`/api/social/webhooks/meta`) | Done |
| Raw `WebhookEvent` storage + Webhook Events UI | Done |
| Page payload parsing in webhook handlers | Done |
| Conversation / Message models | Missing |
| Messenger Send API | Missing |
| Select Page + chat UI | Missing |
| Meta Connect-app **Page** webhook subscription | Must be configured |

## 5. Users and primary flow

**User:** Signal Desk account that has Connect Facebook completed and at least one synced Page.

**Happy path**

1. User opens **Messenger** in the dashboard.
2. User selects a synced Facebook Page.
3. Inbound Messenger messages for that Page arrive via webhook and appear in a conversation thread.
4. User opens a conversation and sends a text reply.
5. Backend calls Messenger Send API with the Page access token.
6. Outbound message is stored and shown in the thread.
7. Message history remains available after refresh.

## 6. Functional requirements

### 6.1 Page selection

- List synced Facebook Pages owned by the current user.
- Require selecting one Page before viewing/sending chats.
- If no pages exist, show empty state directing user to Connect Facebook → Sync Pages.

### 6.2 Receive messages (webhooks)

- Continue using existing callback:
  - `https://<ngrok>/api/social/webhooks/meta`
  - Verify token from `META_WEBHOOK_VERIFY_TOKEN`
- On Connect Meta app, subscribe **Page** object fields:
  - `messages`
  - `message_deliveries`
  - `message_reads`
  - `message_reactions`
  - `message_echoes`
  - `messaging_postbacks`
- When a Page webhook arrives:
  - Map `entry.id` → `FacebookPage.page_id`
  - Upsert conversation by `(page, participant_psid)`
  - Store inbound text messages
  - Optionally update delivery/read status when those events arrive
- Keep writing raw `WebhookEvent` rows for debugging (existing behavior).

### 6.3 Send messages

- Authenticated API to send a text reply to a conversation / PSID.
- Use that Page’s stored `page_access_token`.
- Call Graph:
  - `POST /{page-id}/messages`
  - body: recipient PSID + message text
- Persist outbound message with direction `outbound` and Graph message id when available.
- Return clear errors if page token missing, Graph fails, or conversation not found.

### 6.4 Message management

Store structured records:

- **Conversation**
  - user
  - facebook page
  - participant PSID
  - participant name (optional / best-effort)
  - last message preview + timestamp
- **Message**
  - conversation
  - direction: `inbound` | `outbound`
  - text
  - provider message id (mid)
  - status: `received` | `sent` | `delivered` | `read` | `failed` (as available)
  - raw payload (optional)
  - timestamps

### 6.5 Frontend

- New dashboard route: Messenger inbox.
- Page selector.
- Conversation list for selected Page.
- Thread view with chronological messages.
- Composer to send text replies.
- Loading / empty / error states.
- Sidebar link: **Messenger**.

## 7. API contract (proposed)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/social/messenger/pages` | Token | List selectable pages (reuse pages list if preferred) |
| GET | `/api/social/messenger/conversations?page_id=` | Token | List conversations for a page |
| GET | `/api/social/messenger/conversations/{id}/messages` | Token | Message history |
| POST | `/api/social/messenger/conversations/{id}/messages` | Token | Send text reply |
| existing | `/api/social/webhooks/meta` | Public | Verify + receive Page events |

Send body example:

```json
{ "text": "Thanks, we got your message." }
```

## 8. Meta configuration checklist

On **Connect / Pages** Meta app (not Login, not WA-Waba):

1. Webhooks → **Page**
2. Callback URL = ngrok webhook URL
3. Verify token = `.env` value
4. Subscribe messaging fields listed above
5. Subscribe the actual Facebook Page to the app
6. Ensure Page has Messenger messaging capability enabled
7. App Live if Meta blocks production webhook delivery while unpublished

## 9. Acceptance criteria

1. User with synced Page can open Messenger and select that Page.
2. Inbound Messenger text creates/updates a conversation and appears in history.
3. User can send a text reply from Signal Desk and recipient receives it in Messenger.
4. Outbound reply is stored and visible in the same thread.
5. Wrong verify token still fails webhook verification.
6. Unauthorized users cannot read/send another user’s conversations.
7. Webhook Events page still shows raw Page events.
8. Tests cover: inbound webhook → stored message; send reply API success path; auth required on messenger endpoints.

## 10. Out of scope edge cases (defer)

- Attachments, stickers, audio, images
- Typing indicators
- Handover protocol
- Multi-agent assignment
- Soft-delete / archive conversations

## 11. Implementation phases

1. Models + migrations (`Conversation`, `Message`)
2. Extend webhook handler to persist Messenger conversations/messages
3. Send service + API endpoints
4. Frontend Messenger inbox UI
5. Meta Page webhook configuration + end-to-end test
6. Tests

## 12. Risks

| Risk | Mitigation |
|---|---|
| Page webhook not configured on Connect app | Explicit Meta checklist before QA |
| Unpublished app blocks live events | Publish/Live mode like WhatsApp |
| Missing `pages_messaging` / Messenger permissions | Add required Connect scopes and reconnect |
| No synced pages | Empty state + Sync Pages CTA |
| Page access token expired | Surface Graph error; prompt reconnect/sync |

## 13. Success definition

Assignment 2 Facebook Messenger is complete when a user can select a connected Page, see real inbound Messenger messages in Signal Desk, reply from the UI, and review history — using webhooks + Messenger Send API end to end.
