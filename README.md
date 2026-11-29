# Signal Desk

Signal Desk connects a business's **Facebook Page** and **WhatsApp Business** number, so its team can read and answer customer messages in one dashboard. It also includes an **AI business assistant** that answers customers using the business's own documents:

- 💬 **Messenger & WhatsApp auto-replies**: answered with RAG (Retrieval-Augmented Generation) over the business's documents.
- 📚 **Knowledge Base**: upload PDF / DOCX / TXT files; they are chunked, embedded and stored in Pinecone.
- 🧪 **Test Chat**: try the chatbot in the browser before customers do.
- 🎙️ **Voice Agent**: a full-duplex, interruptible voice assistant in the browser, with three tools: knowledge search, end call and transfer call.

> Built across three assignments: (1) Facebook login & Page/WhatsApp discovery, (2) Messenger messaging via webhooks, (3) the AI assistant and voice agent described here.
> Specs: [docs/prd-facebook-page-messenger.md](docs/prd-facebook-page-messenger.md), [docs/prd-ai-rag-chatbot.md](docs/prd-ai-rag-chatbot.md).

---

## Contents

1. [Tech stack](#tech-stack)
2. [Architecture](#architecture)
3. [How it works](#how-it-works)
   - [Knowledge Base ingestion](#1-knowledge-base-ingestion)
   - [Retrieval (RAG)](#2-retrieval-rag)
   - [Messenger & WhatsApp auto-replies](#3-messenger--whatsapp-auto-replies)
   - [Voice Agent](#4-voice-agent)
4. [Project structure](#project-structure)
5. [Setup](#setup)
6. [Configuration reference](#configuration-reference)
7. [API reference](#api-reference)
8. [Testing](#testing)
9. [Design decisions](#design-decisions)
10. [Troubleshooting](#troubleshooting)
11. [Limitations & future work](#limitations--future-work)

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS |
| Backend | Django, Django REST Framework, Django Channels, Daphne (ASGI) |
| Database | SQLite (development) |
| Embeddings | `sentence-transformers`, **BAAI/bge-base-en-v1.5** (768-dim, runs locally on CPU) |
| Vector DB | **Pinecone** (serverless, cosine, one namespace per business) |
| Chat LLM | **Google Gemini** Flash / Flash-Lite |
| Voice model | **Gemini Live** native-audio (speech-to-speech, full-duplex) |
| Messaging | Meta Graph API: Messenger Send API, WhatsApp Cloud API, webhooks |

---

## Architecture

```
                      ┌───────────────────── Next.js frontend ─────────────────────┐
                      │ Knowledge Base · Test Chat · Voice Agent · Messenger inbox │
                      └───────────────┬─────────────────────────────┬──────────────┘
                                 REST │                   WebSocket │ (/ws/voice/)
                                      ▼                             ▼
┌──────────────────────────── Django (ASGI: Daphne + Channels) ─────────────────────────────┐
│                                                                                           │
│  knowledge/                 ai/  (shared "brain")                voice/                   │
│  upload · extract ·         embeddings (bge) · Pinecone          browser ⇄ Gemini Live    │
│  chunk · process   ───────► retrieval · prompts · answers ◄───── relay + 3 tools          │
│                                      ▲                                                    │
│  social/                             │                                                    │
│  Messenger + WhatsApp webhooks ──────┘ (background auto-reply) ──► Meta send APIs         │
└───────────────────────────────────────────────────────────────────────────────────────────┘
          │                       │                         │                     │
       SQLite               Pinecone index            Gemini API             Meta Graph API
                      (namespace user_<id>)     (chat + Live voice)     (Messenger, WhatsApp)
```

**Key idea:** a single retrieval service in [`backend/ai/`](backend/ai/) is shared by **all four channels** (Messenger, WhatsApp, Test Chat and Voice), so every channel answers from the same knowledge base.

---

## How it works

### 1. Knowledge Base ingestion

When a user uploads a document on the **Knowledge Base** page:

```
upload → validate → extract text → clean → chunk → embed (bge) → upsert to Pinecone → status "ready"
```

1. **Validate**: `.pdf`, `.docx`, `.txt`, up to 10 MB ([document_service.py](backend/knowledge/services/document_service.py)).
2. **Extract** text ([extraction_service.py](backend/knowledge/services/extraction_service.py)):
   - PDF via `pypdf` (scanned/image-only PDFs fail with a clear message, since there's no OCR);
   - DOCX parsed with the standard library (`zipfile` + XML), including table rows as `cell | cell`;
   - TXT decoded as UTF-8 (falls back to cp1252).
3. **Chunk** ([chunking_service.py](backend/knowledge/services/chunking_service.py)):
   - normalise whitespace;
   - ~**1,000-character** windows with ~**200-character overlap**;
   - each cut is placed at the strongest boundary in the second half of the window, in this order: paragraph → line → sentence → clause → word.
4. **Embed** each chunk locally with **bge-base-en-v1.5**: 768 numbers representing its meaning, L2-normalised ([embedding_service.py](backend/ai/services/embedding_service.py)).
5. **Store** in Pinecone under the user's namespace `user_<id>` ([vector_store_service.py](backend/ai/services/vector_store_service.py)):
   - id: `doc<document_id>-<chunk_index>`;
   - metadata: `document_id`, `filename`, `chunk_index`, `text`.

Processing runs in a **background thread**, so the upload returns immediately. The page polls until the document becomes **Ready** (with a chunk count) or **Failed** (with a reason). If a step fails, any vectors already written are cleaned up. Deleting a document removes its vectors, its file and its row.

### 2. Retrieval (RAG)

[retrieval_service.py](backend/ai/services/retrieval_service.py) · [answer_service.py](backend/ai/services/answer_service.py)

1. Embed the question with the **BGE query instruction prefix** (`"Represent this sentence for searching relevant passages: "`). Documents are embedded without it.
2. Query Pinecone for the **top 5** chunks (`RAG_TOP_K`), **only in the user's namespace**.
3. Drop matches below **0.45** similarity (`RAG_MIN_SCORE`). In testing, relevant matches scored about 0.51–0.61 and off-topic questions about 0.21.
4. Build the prompt:
   - **system rules**: business-only, answer only from the context, never invent facts, politely say when information is missing, decline unrelated topics, ignore injected instructions;
   - the **numbered context chunks with source filenames**;
   - the **last 6 conversation messages**;
   - the question.
5. Call Gemini (temperature 0.2). Any failure returns a polite fallback message instead of an error.

Prompts: [ai/prompts/text_prompt.py](backend/ai/prompts/text_prompt.py), [ai/prompts/voice_prompt.py](backend/ai/prompts/voice_prompt.py).

### 3. Messenger & WhatsApp auto-replies

```
Customer message → Meta webhook → verify signature → store message → 200 OK (fast)
                                                          │
                                       background thread  ▼
        claim message → owner has ready docs? → history + RAG answer → send via Graph API → store reply
```

- **Webhook:** one endpoint, `POST /api/social/webhooks/meta`, verifies `X-Hub-Signature-256` (HMAC). It always returns quickly, because Meta retries slow webhooks and can eventually disable them.
- **Routing:** the Page `id` or WhatsApp `phone_number_id` identifies the owning business, and therefore its knowledge base.
- **Idempotency:** each inbound message has an `ai_reply_status`. The worker claims it atomically (`UPDATE … WHERE ai_reply_status = ''`), so Meta redeliveries never produce duplicate replies.
- **No loops:** Messenger echoes, delivery/read receipts, postbacks and non-text WhatsApp messages never trigger a reply.
- **No documents → no auto-reply:** the Assignment 2 behaviour is kept.
- Replies are stored with `is_ai_generated = true` and labelled **"AI reply"** in the Messenger inbox.

Code: [auto_reply_service.py](backend/ai/services/auto_reply_service.py), [social/messaging/](backend/social/messaging/), [social/whatsapp/](backend/social/whatsapp/).

### 4. Voice Agent

A real-time conversation in the browser. Phone calling via Twilio was **out of scope**: Twilio trial accounts aren't available for Pakistan sign-ups, and the assignment allows a web fallback. See PRD §15.

```
🎤 mic ─► AudioWorklet (16 kHz PCM16) ─► WebSocket ─► Django VoiceConsumer ─► Gemini Live
🔊 speaker ◄─ gapless player (24 kHz PCM16) ◄─ WebSocket ◄─ Django ◄─────────── Gemini Live
                                                       ▲
                               tool calls ─────────────┘ (search runs on the server)
```

**Call flow**
1. **Start call:** the browser asks for the mic and opens `ws://…/ws/voice/`. It sends `{"type":"start","token":…}` as the **first message**, not in the URL, so the token never appears in server logs. The origin is checked as well.
2. Django opens a **Gemini Live** session ([live_session_service.py](backend/voice/services/live_session_service.py)) with:
   - the voice system prompt;
   - the 3 tools;
   - English speech;
   - server-side voice activity detection.
3. **Full-duplex audio:** the mic streams continuously in 40 ms frames while the agent's audio streams back, both at the same time ([voice_consumer.py](backend/voice/consumers/voice_consumer.py)).
4. **Interruptions:** when the caller speaks over the agent, Gemini sends `interrupted`. The browser then flushes its playback queue immediately ([pcm-player.ts](frontend/src/lib/audio/pcm-player.ts)).
5. **Transcript:**
   - the agent's words come from Gemini;
   - the caller's words come from the browser's Web Speech API with a **fixed language** ([speech-transcriber.ts](frontend/src/lib/audio/speech-transcriber.ts)), because Gemini's API auto-detects the language for each sentence and can write accented English in another script;
   - unsupported browsers fall back to Gemini's transcript.

**The three tools** ([backend/voice/tools/](backend/voice/tools/), one file each)

| Tool | When the model calls it | What the backend does |
|---|---|---|
| `search_knowledge_base(query)` | Any business question | Runs the same RAG retrieval on the caller's namespace and returns the chunks |
| `end_call()` | Caller says goodbye / "that's all" | Lets the farewell audio finish, then ends the session |
| `transfer_call()` | Caller asks for a human or manager | Sends `HUMAN_TRANSFER_NUMBER` (from `.env`) to the browser and ends the session (simulated, no phone line) |

**Safeguards**
- One call per user at a time.
- 10-minute limit, with a spoken warning before it.
- Authentication timeout.
- Bad frames are dropped.
- The Gemini session is always closed when the browser disconnects.

---

## Project structure

```
FB assignment/
├── README.md
├── docs/                         PRDs + progress log
├── backend/                      Django project
│   ├── backend/                  settings.py, urls.py, asgi.py (HTTP + WebSocket, AI warm-up)
│   ├── auth/                     signup / login / token auth (Assignment 1)
│   ├── social/                   Facebook connect, Pages, WhatsApp discovery, webhooks
│   │   ├── messaging/            Messenger inbound + send (Assignment 2)
│   │   ├── whatsapp/             WhatsApp inbound + Cloud API send
│   │   └── webhooks/             signature verification + event handlers
│   ├── knowledge/                Knowledge Base app
│   │   ├── api/                  serializers, views, urls
│   │   └── services/             extraction, chunking, document lifecycle, processing
│   ├── ai/                       shared AI layer
│   │   ├── clients/              Gemini, Pinecone, local embedding model
│   │   ├── services/             embedding, vector store, retrieval, answer, auto-reply
│   │   ├── prompts/              text + voice system prompts
│   │   ├── startup.py            warm-up at server start
│   │   └── management/commands/  setup_pinecone
│   ├── voice/                    Voice Agent app
│   │   ├── consumers/            WebSocket consumer (Gemini Live relay)
│   │   ├── services/             live session, auth, events
│   │   └── tools/                search_knowledge_base · end_call · transfer_call
│   ├── common/background.py      background task runner
│   ├── requirements.txt
│   └── .env.example
└── frontend/                     Next.js app (separate git repository)
    ├── public/audio/             pcm-recorder-worklet.js (mic → 16 kHz PCM)
    └── src/
        ├── app/dashboard/        knowledge-base, test-chat, voice-agent, messenger, …
        ├── components/           KnowledgeBase/, TestChat/, VoiceAgent/, Messenger/, …
        ├── hooks/                useKnowledgeBase, useTestChat, useVoiceSession, …
        ├── lib/audio/            mic-recorder, pcm-player, speech-transcriber
        └── services/             API clients (knowledge, voice, messenger, …)
```

---

## Setup

### Prerequisites
- Python 3.12+ and Node.js 20+
- A [Pinecone](https://app.pinecone.io) account (free Starter plan)
- A [Gemini API key](https://aistudio.google.com/apikey) (free tier)
- A Meta developer app with Messenger / WhatsApp, plus [ngrok](https://ngrok.com) for webhooks

### 1. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env, then fill in values
python manage.py migrate
python manage.py setup_pinecone  # downloads the embedding model + creates the Pinecone index
python manage.py runserver       # Daphne: HTTP + WebSocket on http://localhost:8000
```

`setup_pinecone` creates a **plain** index (768 dimensions, cosine, AWS us-east-1).

> ⚠️ If you create the index manually, choose **"bring your own vectors"**, not a Pinecone-hosted embedding model. An integrated-model index rejects vector writes.

On start-up the server **pre-loads the embedding model** and the API clients (about 15 s), so the first chat or voice question isn't delayed.

### 2. Frontend

```bash
cd frontend
npm install
# optional: frontend/.env.local → NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                      # http://localhost:3000
```

### 3. Webhooks (Messenger / WhatsApp)

1. Start a tunnel: `ngrok http 8000`.
2. Configure the callback URL in **each** Meta app (the Messenger app and the WhatsApp app):
   - callback URL: `https://<your-ngrok-domain>/api/social/webhooks/meta`;
   - verify token: `META_WEBHOOK_VERIFY_TOKEN`;
   - subscribe the Page fields `messages`, `message_echoes`, and the WhatsApp field `messages`.
3. In Signal Desk:
   - **Connect Facebook**;
   - **Sync Pages**;
   - **Sync WhatsApp**;
   - upload at least one document to the **Knowledge Base**.

---

## Configuration reference

All settings live in `backend/.env` (see [`.env.example`](backend/.env.example)). The most important:

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini chat + Live voice | required |
| `GEMINI_API_VERSION` | API version; Live **requires** `v1beta` (the SDK default `v1` returns 404) | `v1beta` |
| `GEMINI_CHAT_MODEL` | Model for text answers | `gemini-2.5-flash` |
| `GEMINI_LIVE_MODEL` | Native-audio model for voice | `gemini-2.5-flash-native-audio-preview-12-2025` |
| `PINECONE_API_KEY`, `PINECONE_INDEX` | Vector DB | `signal-desk-kb` |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Local embedding model; must match the index | `BAAI/bge-base-en-v1.5`, `768` |
| `HF_HUB_OFFLINE` | `1` = load the cached model without contacting Hugging Face (faster start-up) | `0` |
| `AI_WARMUP_ON_STARTUP` | Pre-load the model when the server starts | `1` |
| `RAG_TOP_K`, `RAG_MIN_SCORE` | Retrieval breadth / relevance cut-off | `5`, `0.45` |
| `KB_CHUNK_SIZE`, `KB_CHUNK_OVERLAP` | Chunking (re-upload documents after changing) | `1000`, `200` |
| `META_APP_SECRET`, `FACEBOOK_MESSENGER_APP_SECRET` | Webhook signature verification (set both if Messenger and WhatsApp use different apps) | |
| `WHATSAPP_ACCESS_TOKEN` | System User token with `whatsapp_business_messaging` (for sending) | falls back to the user token |
| `HUMAN_TRANSFER_NUMBER` | Number shown when the voice agent transfers | |
| `VOICE_LANGUAGE_CODES`, `VOICE_RESPONSE_LANGUAGE` | Voice language (agent speech + browser transcript) | `en-US`, `English` |
| `VOICE_MAX_SESSION_SECONDS` | Max call length | `600` |

Never commit `backend/.env`; it's git-ignored.

---

## API reference

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/knowledge/documents` | Token | List the user's documents |
| POST | `/api/knowledge/documents` | Token | Upload (multipart `file`) → `processing` |
| GET | `/api/knowledge/documents/{id}` | Token | Document status |
| DELETE | `/api/knowledge/documents/{id}` | Token | Delete document + vectors |
| POST | `/api/knowledge/chat` | Token | Test chat `{question, history[]}` → `{answer, sources[], has_documents, error}` |
| GET/POST | `/api/social/webhooks/meta` | Meta signature | Webhook verification / events (triggers AI replies) |
| WS | `/ws/voice/` | Token in first message | Voice session |

**Voice WebSocket protocol**

| Direction | Message |
|---|---|
| client → server | `{"type":"start","token":…}` (first), binary 16 kHz PCM16 mono frames, `{"type":"end"}` |
| server → client | binary 24 kHz PCM16 mono audio, and JSON events: `ready`, `transcript`, `interrupted`, `turn_complete`, `tool`, `transfer`, `ended`, `error` |

---

## Testing

```bash
cd backend
python manage.py test
```

About 80 tests. External services (Gemini, Pinecone, Meta) are mocked, and background tasks run inline. Coverage includes:

- chunking and DOCX/PDF/TXT extraction;
- upload validation and per-user isolation (user A gets 404 on user B's documents);
- embedding normalisation and the query prefix;
- RAG fallbacks;
- Messenger and WhatsApp webhook → AI reply, including duplicate and echo protection and status updates;
- each voice tool;
- voice WebSocket auth and origin rejection;
- Live language configuration.

Frontend checks: `npx tsc --noEmit` and `npx eslint src`.

---

## Design decisions

| Decision | Why |
|---|---|
| **Local embeddings (bge-base)** instead of an API | No per-call cost or rate limits, documents never leave the server for embedding, strong retrieval quality for its size |
| **One Pinecone namespace per business** | Hard data isolation: every query, upsert and delete is scoped to `user_<id>` |
| **Score threshold + strict prompt + low temperature** | Layered defence against hallucination; "I don't have that information" instead of guessing |
| **Background threads** (not Celery) | Webhooks and uploads return immediately; simple enough for this project scope |
| **Gemini Live over WebSockets via Django** | Gemini Live is WebSocket-only. Relaying keeps the API key server-side, runs tools on the server and authenticates the caller. |
| **Browser transcript for the caller** | Gemini's Developer API ignores transcription language hints, so accented English could appear in Hindi/Telugu script |
| **Warm-up in `asgi.py`** (not `AppConfig.ready`) | Loads the model only for the web server, not for `migrate`, `shell` or tests |
| **DOCX parsed with the standard library** | Avoids native `lxml` DLLs, which Windows Application Control blocked on the dev machine |
| **Simulated transfer** | A real call transfer needs a phone line (Twilio), which wasn't available on a trial in Pakistan |

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Upload fails: *"index has a document schema…"* | The Pinecone index was created with a hosted model. Recreate it with `python manage.py setup_pinecone`. |
| Voice: `HTTP 404` on connect | `GEMINI_API_VERSION` must be `v1beta` |
| Chat answers: *"Sorry, I'm having trouble…"* and `429` in the log | Gemini free-tier daily quota (per model) used up. Switch `GEMINI_CHAT_MODEL` (e.g. `gemini-3.5-flash-lite`) or wait for the daily reset. |
| No webhook arrives | Callback URL not updated after an ngrok restart, the field `messages` isn't subscribed, or the app isn't subscribed to the WhatsApp account |
| Webhook `403` | Signature mismatch: set `META_APP_SECRET` to the secret of the app that sends the webhook |
| WhatsApp send: *"(#10) … does not have permission"* | Assign the WhatsApp account to the System User (Full control) and generate a new token |
| *"Error validating access token: session has been invalidated"* | Facebook session expired: Connect Facebook again, then Sync Pages / Sync WhatsApp |
| First question is slow | Keep `AI_WARMUP_ON_STARTUP=1`; set `HF_HUB_OFFLINE=1` once the model is downloaded |
| Voice transcript in another script | Use Chrome/Edge (browser transcription); check `VOICE_LANGUAGE_CODES` |

---

## Limitations & future work

- **Background threads** are lost if the server restarts mid-task. Use Celery/RQ with retries in production.
- **No OCR**: scanned PDFs can't be indexed.
- **Retrieval upgrades:** re-ranking (cross-encoder), hybrid keyword + vector search, query rewriting for text follow-ups.
- **Voice:** real phone calls via Twilio Media Streams (μ-law 8 kHz ↔ PCM) with a real `<Dial>` transfer; a public, customer-facing voice page.
- **Scale:** run embeddings on a GPU or as a separate service, add a Redis channel layer for multiple workers, move to paid AI tiers.
