"""FastAPI layer. Run: uvicorn backend.main:app --reload"""
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI
from pydantic import BaseModel
from .service import chat, load_history

app = FastAPI(title="Support Chatbot API")

class ChatRequest(BaseModel):
    session_id: str
    message: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    return chat(req.session_id, req.message)

@app.get("/history/{session_id}")
def history(session_id: str):
    return load_history(session_id)
