# Assignment 3: Progress Log

_Last updated: 2026-11-28_

Spec: [prd-ai-rag-chatbot.md](prd-ai-rag-chatbot.md)

## Key decisions

| Topic | Decision |
|---|---|
| Phone calling (Twilio) | **Out of scope.** Twilio trials aren't available for Pakistan sign-ups. The voice agent runs in the browser instead (full-duplex, same 3 tools). Rationale is in the PRD §15. |
| Chat LLM | Gemini Flash (`GEMINI_CHAT_MODEL`) |
| Voice model | Gemini Live native audio (`GEMINI_LIVE_MODEL`), browser ⇄ Django Channels WebSocket ⇄ Gemini |
| Embeddings | **Local `sentence-transformers`, `BAAI/bge-base-en-v1.5`** (768-dim, normalised, BGE query prefix). Not Gemini. |
| Vector DB | Pinecone serverless, one index, **namespace per user** `user_<id>` |
| Transfer Call | Simulated: shows `HUMAN_TRANSFER_NUMBER` from `.env` (no phone line) |
| DOCX parsing | Standard library (`zipfile` + `xml.etree`). `python-docx`/`lxml` are blocked by Windows Application Control on this machine. |
| Voice WS auth | Token sent in the first WS message (not the URL); origin checked against `VOICE_ALLOWED_ORIGINS` |

## Done

### Backend (`backend/`)
- [x] `common/background.py`: background thread runner (runs after the DB commit; inline in tests)
- [x] `ai/`: clients (Gemini, Pinecone, local embedding model), services (embedding, vector store, retrieval, answer, auto-reply, business name), prompts (text + voice), `manage.py setup_pinecone`
- [x] `knowledge/`: `Document` model, upload/list/detail/delete API, test chat API, extraction (PDF/DOCX/TXT), chunking, background processing with status + cleanup on failure
- [x] `voice/`: WebSocket consumer (Gemini Live relay, barge-in, 10-min limit with warning, graceful end), 3 tools in separate files (`search_knowledge_base`, `end_call`, `transfer_call`), auth service, routing, ASGI + origin validation
- [x] `social/`: WhatsApp conversations + inbound persistence + Cloud API send (`social/whatsapp/`), AI auto-reply hooked into Messenger and WhatsApp webhooks (idempotent, no echo loops, skips if no ready docs, most recently synced owner only)
- [x] Models: `Conversation` supports WhatsApp; `Message.is_ai_generated`, `Message.ai_reply_status` (migration `social/0004`, `knowledge/0001`, both applied locally)
- [x] `requirements.txt`, `.env.example`, `.gitignore` (`backend/media/`)
- [x] Tests: **76 passing** (`python manage.py test`). Also fixed 2 webhook tests that were failing before this work.
- [x] Smoke-tested against the live ASGI server: auth, upload validation, chat fallback, voice WS "not configured" path, bad origin rejected
- [x] Real bge embeddings verified locally (model cached in the Hugging Face cache)

### Frontend (`frontend/`, a separate git repo)
- [x] Pages: `/dashboard/knowledge-base`, `/dashboard/test-chat`, `/dashboard/voice-agent` + sidebar links
- [x] Components: `KnowledgeBase/`, `TestChat/`, `VoiceAgent/`; hooks `useKnowledgeBase`, `useTestChat`, `useVoiceSession`; services `knowledge.ts`, `voice.ts`
- [x] Audio: `lib/audio/mic-recorder.ts`, `lib/audio/pcm-player.ts`, `public/audio/pcm-recorder-worklet.js`
- [x] "AI reply" label in the Messenger thread
- [x] Theme: all colours from `globals.css` tokens (added `--accent-fg` + new component classes)
- [x] New files pass `tsc` and ESLint

## Left to do

### 1. Configuration
- [x] `PINECONE_API_KEY` set; index `signal-desk-kb` recreated as a **plain** index (768, cosine, aws us-east-1, no hosted model). An index created with a Pinecone model (`llama-text-embed-v2`) rejects our vector writes.
- [x] `GEMINI_API_KEY` set and verified: chat `gemini-2.5-flash` OK; Live `gemini-2.5-flash-native-audio-preview-12-2025` OK (audio + transcript); all 3 voice tools called correctly
- [x] Fixed: google-genai 3.x defaults to API `v1`, where Live returns HTTP 404. The client now uses `GEMINI_API_VERSION=v1beta`.
- [x] `HUMAN_TRANSFER_NUMBER` set
- [x] Messenger AI auto-replies verified end to end
- [x] WhatsApp AI auto-replies verified end to end from +1 555-778-8050. The fix was in Meta: the System User needs the **Messaging account** (ID 1164321809976059) assigned, not only the WhatsApp account. Changing assets invalidates existing tokens, so a new System User token was generated afterwards.
- [x] `pip install -r requirements.txt`, `migrate`, `setup_pinecone` done locally

### 2. End-to-end manual testing (PRD §11 acceptance criteria)
- [ ] Knowledge Base: upload PDF/DOCX/TXT → `ready`; scanned PDF → `failed`; delete removes vectors (check in the Pinecone console)
- [ ] Test Chat: covered question, uncovered question, off-topic question, prompt injection
- [ ] Tune `RAG_MIN_SCORE` (default 0.45) if good answers get dropped or noise gets through
- [ ] Messenger: real message to the Page → AI reply arrives; "AI reply" label shows in the inbox
- [ ] WhatsApp: real message → AI reply. Needs `WHATSAPP_ACCESS_TOKEN` (system-user token) **or** add the `whatsapp_business_messaging` scope to `FACEBOOK_CONNECT_SCOPES` and reconnect. Webhook field `messages` must be subscribed for the WABA.
- [ ] Voice Agent in Chrome/Edge (with headphones): greeting, KB question (search indicator), interruption, "bye" → `end_call`, "manager please" → `transfer_call` shows number, mute, End call button, mic-denied message

### 3. Known issues outside this assignment's code (were already there)
- [ ] `LoginForm.tsx` / `SignupForm.tsx`: TS errors (`login`/`signup` missing on the auth context), so `next build` fails until fixed
- [ ] Undefined CSS classes used by the existing Messenger/Webhooks UI: `form-input`, `alert-error`
- [ ] ESLint `react-hooks/set-state-in-effect` errors in existing hooks/contexts (8)

### 4. Wrap-up
- [ ] Commit backend (root repo) and frontend (separate repo). Assignment 2 Messenger/Webhooks frontend files are also still uncommitted in the frontend repo.
- [ ] Write the short R&D note for submission (Twilio trial unavailable in Pakistan → web voice agent; see PRD §15)

## How to run
```bash
# backend
cd backend
venv\Scripts\activate
python manage.py runserver        # daphne/ASGI: HTTP + ws://localhost:8000/ws/voice/

# frontend
cd frontend
npm run dev                       # http://localhost:3000
```
Messenger/WhatsApp webhooks still need ngrok pointing at port 8000 (as in Assignment 2).
