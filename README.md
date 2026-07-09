# Northstar AI Business Consultant — Chat API

A FastAPI backend that turns your "Chat API Prompt" spec into a working API endpoint.
Send it a **Business Context** (JSON) + a **User Question**, it returns a Markdown-formatted
business consulting answer, following the Northstar AI role/rules exactly as specified —
and it supports multi-turn conversations, so follow-up questions can reference earlier answers.

---

## 1. What you need to set up yourself

**A free Groq API key** (recommended, no credit card, no cost):

1. Go to https://console.groq.com and sign up (email or Google login).
2. Open https://console.groq.com/keys and click **Create API Key**.
3. Copy the key.

That's the only account/setup required. Everything else below runs on your machine.

> Why Groq? It has a genuinely free tier (no credit card, no trial expiry) running
> **Llama 3.3 70B**, which is strong enough for this kind of structured business-analysis
> reasoning, and it's fast. The free tier is rate-limited (roughly 30 requests/minute,
> ~1,000 requests/day at the time of writing) — plenty for development, testing, and
> light production use. If you outgrow it, see "Switching provider" below.

---

## 2. Install & run

```bash
# 1. Unzip / open the project folder
cd northstar-ai-chat-api

# 2. Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env
# then open .env and paste your GROQ_API_KEY

# 5. Run the server
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://127.0.0.1:8000`.
Interactive docs (Swagger UI) are auto-generated at `http://127.0.0.1:8000/docs`.

---

## 3. Endpoints

### `GET /health`
Confirms the server is running and shows which provider/model is configured — costs no tokens.

```json
{ "status": "ok", "provider": "groq", "model": "llama-3.3-70b-versatile" }
```

### `POST /chat`

Supports multi-turn conversations. **First message of a conversation** — no `session_id` yet,
`business_context` is required:

```json
{
  "business_context": { "...": "the structured JSON from your analysis engine" },
  "user_question": "Why are my sales decreasing?"
}
```

Response:

```json
{
  "session_id": "a1b2c3d4e5f6...",
  "answer": "## Answer\n...\n\n## Reasoning\n...\n\n## Recommended Actions\n...\n\n## Expected Impact\n...",
  "provider": "groq",
  "model": "llama-3.3-70b-versatile"
}
```

**Follow-up questions** — reuse the returned `session_id`, `business_context` is optional
(only resend it if the underlying data changed):

```json
{
  "session_id": "a1b2c3d4e5f6...",
  "user_question": "Of the actions you just gave me, which should I do first?"
}
```

The model sees the earlier question and answer from this session, so it can answer
follow-ups naturally instead of treating every question as unrelated.

`business_context` can be a JSON object, a JSON array, or (if you already pre-formatted it
elsewhere) a plain string — the API accepts any of the three.

### `GET /chat/{session_id}/history`
Returns the stored Q&A messages for a session (useful for debugging what the model can see).

### `POST /chat/{session_id}/reset`
Clears a session's context and history. The next `/chat` call with that `session_id` is
treated as a brand-new conversation (`business_context` required again).

Try it with the included examples:

```bash
bash example_request.sh        # single question, no memory
bash example_conversation.sh   # 3-turn conversation demonstrating memory + reset
```

---

## 4. Project structure

```
northstar-ai-chat-api/
├── app/
│   ├── main.py          # FastAPI app + /health, /chat, /chat/{id}/history, /chat/{id}/reset
│   ├── config.py        # Settings, loaded from .env
│   ├── prompts.py        # The Northstar system prompt + context-attachment helper
│   ├── schemas.py        # Request/response validation models
│   ├── llm_client.py      # Picks Groq or OpenAI based on config
│   └── session_store.py   # In-memory conversation memory (see section 5 below)
├── requirements.txt
├── .env.example
├── example_request.sh
├── example_conversation.sh
└── README.md
```

**Where the prompt logic lives:** `app/prompts.py` contains the exact Role, Responsibilities,
Guidelines, Business Priorities, and Output Style from your spec as `SYSTEM_PROMPT`. On every
request, `build_system_prompt_with_context()` attaches that session's Business Context to it,
and this combined text is sent as the system message. Only the user's raw question is sent as
the user message; prior turns in the conversation are replayed as their own user/assistant
messages (see section 5).

---

## 5. How conversation memory works

Groq/OpenAI-style chat APIs have no memory of their own — every call is stateless on their
end. "Memory" only exists because we store the transcript ourselves and resend it. Concretely,
per session (`session_id`):

- **Business context is pinned, not trimmed.** It's stored once (on the first message) and
  re-attached to the system prompt on every request in that session. This guarantees the model
  never loses the underlying business data, even in a very long conversation.
- **Q&A turns are stored and replayed, but trimmed if the conversation runs long.** Each
  question/answer pair is added to a growing list, capped at `MAX_HISTORY_MESSAGES` (default
  20 messages = 10 turns). Once the cap is hit, the *oldest* Q&A turns are dropped first — the
  business context is unaffected since it's stored separately.
- **Idle sessions expire.** A session not used for `SESSION_TTL_MINUTES` (default 60) is
  evicted automatically to avoid unbounded memory growth.

Both are configurable in `.env`.

**Current storage is in-memory (a Python dict in `app/session_store.py`).** This is fine for
development, demos, and single-instance deployments, but has two real limitations:
- History is lost if the server process restarts.
- History is NOT shared across multiple worker processes (e.g. `uvicorn --workers 4`) or
  multiple server instances — each has its own memory, so a session could unexpectedly
  "forget" if a later request lands on a different worker/instance.

If you outgrow a single process (real production traffic, multiple workers, or you need
history to survive restarts), swap `SessionStore` for Redis or a database. The interface
(`get_context` / `set_context` / `get_history` / `append` / `reset`) is intentionally small
so the rest of the app (`main.py`) doesn't need to change.

---

## 6. Switching provider (optional)

The code uses the OpenAI Python SDK pointed at Groq's OpenAI-compatible endpoint, so
switching to real OpenAI (or any other OpenAI-compatible provider) only means changing
`.env` — no code changes:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

Set `LLM_PROVIDER=groq` to go back to the free tier.

---

## 7. Notes on the free tier

- No credit card is required for Groq's free tier.
- Limits are roughly 30 requests/minute and ~1,000 requests/day per model (shared across
  your whole account, not per API key) — fine for a single business's chat assistant,
  tight if you're serving many businesses concurrently.
- If you hit limits, Groq's paid "Developer" tier (still no minimum spend) raises them
  ~10x and is inexpensive per token if you ever need it.

---

## 8. Troubleshooting

**`TypeError: Client.__init__() got an unexpected keyword argument 'proxies'`**
This is a known incompatibility between older `openai` SDK releases and `httpx>=0.28`
(which removed the `proxies` argument the old SDK still passed internally). Fix:

```bash
pip install -U "openai>=1.60.0,<2.0.0"
```

`requirements.txt` is already updated to pin a compatible range, so a fresh
`pip install -r requirements.txt` on a new environment won't hit this.

**`400: business_context is required for the first message of a new session`**
You sent a `session_id` that the server doesn't recognize (e.g. it expired, the server
restarted, or it was never used before) without `business_context`. Either omit `session_id`
to start fresh, or include `business_context` again.

---

## 9. Deploying

This is a standard FastAPI app — deploy it anywhere that runs Python (Render, Railway,
Fly.io, a VPS, etc.). In production:
- Set `ALLOWED_ORIGINS` in `.env` to your actual frontend domain(s) instead of `*`.
- Never commit your `.env` file (already excluded via `.gitignore`).
- Put the API behind HTTPS and, if it's public, add your own authentication layer —
  this project intentionally leaves that out so you can plug in whatever auth
  (API key header, JWT, etc.) fits your app.
- If you need conversation memory to survive restarts or run across multiple workers/instances,
  replace the in-memory `SessionStore` with Redis or a database first (see section 5).
