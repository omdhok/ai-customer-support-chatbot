"""Core chatbot logic: history + LLM + tool-calling loop."""
import os
from groq import Groq
from .db import get_db
from .tools import TOOL_SCHEMAS, run_tool

MODEL = "llama-3.3-70b-versatile"
SYSTEM_PROMPT = (
    "You are a friendly customer support agent. "
    "Ask for the customer's email if you need it. Use tools to look up customers, "
    "create tickets, check ticket status, and escalate complex or frustrated cases "
    "to a human. Never invent data - only use tool results. Keep replies short."
)

def load_history(session_id: str, limit: int = 20):
    res = (get_db().table("messages").select("role,content")
           .eq("session_id", session_id).order("id", desc=True).limit(limit).execute())
    return list(reversed(res.data))

def save_message(session_id: str, role: str, content: str):
    get_db().table("messages").insert(
        {"session_id": session_id, "role": role, "content": content}).execute()

def chat(session_id: str, user_message: str):
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += load_history(session_id)
    messages.append({"role": "user", "content": user_message})
    save_message(session_id, "user", user_message)

    tools_used = []
    for _ in range(5):  # max 5 rounds so we never loop forever
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOL_SCHEMAS, tool_choice="auto")
        msg = resp.choices[0].message

        if not msg.tool_calls:  # LLM gave a final answer
            reply = msg.content or ""
            save_message(session_id, "assistant", reply)
            return {"reply": reply, "tools_used": tools_used}

        # LLM wants tools: add its request, run them, feed results back
        messages.append({"role": "assistant", "content": msg.content or "",
            "tool_calls": [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name,
                                         "arguments": tc.function.arguments}}
                           for tc in msg.tool_calls]})
        for tc in msg.tool_calls:
            result = run_tool(tc.function.name, tc.function.arguments)
            tools_used.append({"tool": tc.function.name,
                               "args": tc.function.arguments, "result": result})
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": str(result)})

    return {"reply": "Sorry, something went wrong. Please try again.", "tools_used": tools_used}
