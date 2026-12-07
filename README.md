# 💬 AI Customer Support Chatbot with Tool Calling

**Stack:** Python · FastAPI · Streamlit · Groq API (Llama 3.3) · Supabase

A support chatbot where the LLM decides when to call backend functions (tools) to look up customers, create tickets, check ticket status, and escalate to a human. Conversation history is stored in Supabase.

## How it works

```
Streamlit UI  ->  FastAPI (/chat)  ->  Groq LLM <-> Tools  ->  Supabase
   (app.py)      (backend/main.py)   (service.py)  (tools.py)   (3 tables)
```

1. User sends a message in Streamlit.
2. Backend loads past messages from Supabase and sends everything + tool descriptions to Groq.
3. If the LLM asks for a tool (e.g. `create_ticket`), we run it, send the result back, and repeat.
4. The final answer is saved and shown in the UI.

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit chat UI |
| `backend/main.py` | FastAPI endpoints |
| `backend/service.py` | Chat loop + history |
| `backend/tools.py` | Tool functions + schemas |
| `backend/db.py` | Supabase client |
| `supabase_schema.sql` | Tables + sample data |

## Run locally

```bash
git clone <your-repo-url> && cd ai-support-chatbot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env     # fill in your keys
```

1. Create a free project at [supabase.com](https://supabase.com), run `supabase_schema.sql` in the SQL Editor.
2. Get a free key at [console.groq.com](https://console.groq.com).
3. Enter your Groq API key, Supabase project URL, and Supabase key in the app's **Settings** sidebar, or set them in `.env`.
4. Start the app:

```bash
streamlit run app.py
```

**Optional – run with the FastAPI server:**
```bash
uvicorn backend.main:app --reload          # terminal 1
API_URL=http://localhost:8000 streamlit run app.py   # terminal 2
```
If `API_URL` is not set, Streamlit calls the backend code directly (simplest for deployment).

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app** → pick the repo, main file `app.py`.
3. In **Advanced settings → Secrets**, paste:
```toml
GROQ_API_KEY = "..."
SUPABASE_URL = "..."
SUPABASE_KEY = "..."
```
These settings will be prefilled from Streamlit secrets. To use the FastAPI server in production, host it on Render/Railway, configure `GROQ_API_KEY`, `SUPABASE_URL`, and `SUPABASE_KEY` on that server, and add `API_URL` to Streamlit secrets.

## Try these prompts
- "Hi, I'm asha@example.com. What plan am I on?"
- "My app keeps crashing, please open a high priority ticket."
- "What's the status of ticket 1?"
- "This is unacceptable, I want a human!" → escalates

## Ideas to extend
Add auth, a ticket dashboard page, email notifications, or Supabase Row Level Security.
