"""Streamlit UI. Run: streamlit run app.py"""
import os, sys, uuid
from pathlib import Path
import requests
import streamlit as st
from dotenv import load_dotenv

# Ensure the backend package is importable when Streamlit launches app.py.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv()
# On Streamlit Cloud, secrets live in st.secrets - copy them into env vars
try:
    for k, v in st.secrets.items():
        os.environ.setdefault(k, str(v))
except Exception:
    pass

API_URL = os.getenv("API_URL")  # if set -> call FastAPI, else run logic directly

def ask(session_id, message):
    if API_URL:
        r = requests.post(f"{API_URL}/chat",
                          json={"session_id": session_id, "message": message}, timeout=60)
        r.raise_for_status()
        return r.json()
    from backend.service import chat
    return chat(session_id, message)

st.set_page_config(page_title="Support Chatbot", page_icon="💬")
st.title("💬 AI Customer Support")
st.caption("Try: 'My email is asha@example.com, my app keeps crashing - please open a ticket'")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Settings")
    groq_api_key = st.text_input(
        "Enter your Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
    )
    st.markdown("[Get a free API key here](https://console.groq.com/keys)")
    if groq_api_key:
        os.environ["GROQ_API_KEY"] = groq_api_key
    else:
        os.environ.pop("GROQ_API_KEY", None)

    supabase_url = st.text_input(
        "Supabase Project URL",
        value=os.getenv("SUPABASE_URL", ""),
        placeholder="https://your-project.supabase.co",
    )
    supabase_key = st.text_input(
        "Supabase anon/service key",
        value=os.getenv("SUPABASE_KEY", ""),
        type="password",
    )
    st.markdown(
        "[Find these in your Supabase project settings](https://supabase.com/dashboard)"
    )
    if supabase_url:
        os.environ["SUPABASE_URL"] = supabase_url
    else:
        os.environ.pop("SUPABASE_URL", None)
    if supabase_key:
        os.environ["SUPABASE_KEY"] = supabase_key
    else:
        os.environ.pop("SUPABASE_KEY", None)

    if API_URL:
        st.caption("When using API_URL, configure Groq and Supabase credentials on the API server.")

    st.subheader("Session")
    st.code(st.session_state.session_id[:8])
    if st.button("New conversation"):
        st.session_state.clear()
        st.rerun()

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        for t in m.get("tools", []):
            with st.expander(f"🔧 Tool used: {t['tool']}"):
                st.json({"args": t["args"], "result": t["result"]})

if prompt := st.chat_input("How can we help?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                out = ask(st.session_state.session_id, prompt)
            except Exception as e:
                out = {"reply": f"Error: {e}", "tools_used": []}
        st.write(out["reply"])
        for t in out["tools_used"]:
            with st.expander(f"🔧 Tool used: {t['tool']}"):
                st.json({"args": t["args"], "result": t["result"]})
    st.session_state.messages.append(
        {"role": "assistant", "content": out["reply"], "tools": out["tools_used"]})
