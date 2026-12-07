"""Functions the LLM can call. Each one reads/writes Supabase."""
import json
from .db import get_db

def get_customer_info(email: str):
    res = get_db().table("customers").select("*").eq("email", email).execute()
    return res.data[0] if res.data else {"error": "No customer found with that email."}

def create_ticket(email: str, subject: str, description: str, priority: str = "medium"):
    row = {"customer_email": email, "subject": subject,
           "description": description, "priority": priority}
    res = get_db().table("tickets").insert(row).execute()
    return {"ticket_id": res.data[0]["id"], "status": "open"}

def get_ticket_status(ticket_id: int):
    res = get_db().table("tickets").select("*").eq("id", ticket_id).execute()
    return res.data[0] if res.data else {"error": "Ticket not found."}

def escalate_to_human(ticket_id: int, reason: str):
    res = (get_db().table("tickets")
           .update({"escalated": True, "status": "escalated", "escalation_reason": reason})
           .eq("id", ticket_id).execute())
    return {"escalated": True} if res.data else {"error": "Ticket not found."}

# Map tool name -> Python function
TOOL_FUNCTIONS = {
    "get_customer_info": get_customer_info,
    "create_ticket": create_ticket,
    "get_ticket_status": get_ticket_status,
    "escalate_to_human": escalate_to_human,
}

def _tool(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": required}}}

# Descriptions the LLM reads to decide which tool to use
TOOL_SCHEMAS = [
    _tool("get_customer_info", "Look up a customer's profile and plan by email.",
          {"email": {"type": "string"}}, ["email"]),
    _tool("create_ticket", "Create a support ticket for a customer issue.",
          {"email": {"type": "string"}, "subject": {"type": "string"},
           "description": {"type": "string"},
           "priority": {"type": "string", "enum": ["low", "medium", "high"]}},
          ["email", "subject", "description"]),
    _tool("get_ticket_status", "Check the status of an existing ticket.",
          {"ticket_id": {"type": "integer"}}, ["ticket_id"]),
    _tool("escalate_to_human", "Escalate a ticket to a human agent for complex or angry cases.",
          {"ticket_id": {"type": "integer"}, "reason": {"type": "string"}},
          ["ticket_id", "reason"]),
]

def run_tool(name: str, arguments: str):
    """Run a tool the LLM asked for. `arguments` is a JSON string."""
    try:
        return TOOL_FUNCTIONS[name](**json.loads(arguments))
    except Exception as e:
        return {"error": str(e)}
