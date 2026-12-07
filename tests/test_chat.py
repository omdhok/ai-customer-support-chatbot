"""Offline tests for the chatbot orchestration and tool dispatcher."""

import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from backend import service
from backend.db import ConfigurationError
from backend.main import app
from backend.tools import get_customer_info, run_tool
from fastapi.testclient import TestClient


def completion_message(content=None, tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def completion_response(message):
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class ToolTests(unittest.TestCase):
    def test_customer_lookup_normalizes_email_and_returns_profile(self):
        response = SimpleNamespace(
            data={"name": "Asha Patel", "email": "asha@example.com", "plan": "pro"}
        )
        query = MagicMock()
        query.select.return_value = query
        query.eq.return_value = query
        query.maybe_single.return_value = query
        query.execute.return_value = response
        database = MagicMock()
        database.table.return_value = query

        with patch("backend.tools.get_db", return_value=database):
            customer = get_customer_info(" Asha@Example.com ")

        query.eq.assert_called_once_with("email", "asha@example.com")
        self.assertEqual(customer["plan"], "pro")

    def test_run_tool_rejects_malformed_and_unknown_calls(self):
        self.assertIn("error", run_tool("create_ticket", "{bad json"))
        self.assertIn("error", run_tool("not_a_tool", "{}"))
        self.assertIn("error", run_tool("create_ticket", "[]"))


class ChatTests(unittest.TestCase):
    def test_chat_runs_tool_then_saves_final_reply(self):
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="create_ticket",
                arguments='{"email":"asha@example.com","subject":"App crash",'
                '"description":"The app closes unexpectedly.","priority":"high"}',
            ),
        )
        client = MagicMock()
        client.chat.completions.create.side_effect = [
            completion_response(completion_message(tool_calls=[tool_call])),
            completion_response(completion_message(content="Ticket created.")),
        ]

        with (
            patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}),
            patch("backend.service.Groq", return_value=client),
            patch("backend.service.load_history", return_value=[]),
            patch("backend.service.save_message") as save_message,
            patch(
                "backend.service.run_tool",
                return_value={"ticket_id": 42, "status": "open"},
            ),
        ):
            result = service.chat("session-1", "Please open a ticket.")

        self.assertEqual(result["reply"], "Ticket created.")
        self.assertEqual(result["tools_used"][0]["result"]["ticket_id"], 42)
        save_message.assert_any_call("session-1", "user", "Please open a ticket.")
        save_message.assert_any_call("session-1", "assistant", "Ticket created.")

        second_call_messages = client.chat.completions.create.call_args_list[1].kwargs[
            "messages"
        ]
        tool_message = next(item for item in second_call_messages if item["role"] == "tool")
        self.assertEqual(json.loads(tool_message["content"])["ticket_id"], 42)

    def test_chat_reports_missing_groq_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ConfigurationError, "GROQ_API_KEY"):
                service.chat("session-1", "Hello")


class ApiTests(unittest.TestCase):
    def test_health_endpoint(self):
        response = TestClient(app).get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_chat_endpoint_returns_clear_configuration_error(self):
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).post(
                "/chat",
                json={"session_id": "session-1", "message": "Hello"},
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("GROQ_API_KEY", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
