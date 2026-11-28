"""
Integration and route-level tests for FastAPI endpoints (/health, /chat, /).

Why this matters for backend roles:
1. Tests endpoint business logic, HTTP exceptions, and schema contracts directly.
2. Avoids thread-deadlocks and socket timeouts in isolated CI environments.
3. Fast, deterministic, and verifies exact status codes and error payloads.
"""

from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.main import (
    health_check,
    get_ui,
    chat,
    ChatRequest,
    ChatResponse
)


class TestHealthEndpoint:
    """Tests for GET /health deep health check logic."""

    def test_health_check_success(self, monkeypatch):
        """Verifies that when database ping succeeds, health_check returns healthy status."""
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        class MockDBContext:
            def __enter__(self):
                return mock_conn
            def __exit__(self, *args):
                pass

        monkeypatch.setattr("backend.main.get_db_connection", lambda: MockDBContext())

        response = health_check()
        assert response == {"status": "healthy", "database": "connected"}

    def test_health_check_failure(self, monkeypatch):
        """Verifies that when database connection fails, health_check raises HTTP 503."""
        def raise_db_err():
            raise Exception("Database unreachable")

        monkeypatch.setattr("backend.main.get_db_connection", raise_db_err)

        with pytest.raises(HTTPException) as exc_info:
            health_check()

        assert exc_info.value.status_code == 503
        assert "unhealthy" in exc_info.value.detail["status"]


class TestRootEndpoint:
    """Tests for GET / static UI endpoint."""

    def test_get_root_serves_html(self):
        """Verifies that root URL returns the streaming chat UI HTML content."""
        html_content = get_ui()
        assert "ReAct Agent" in html_content
        assert "<!DOCTYPE html>" in html_content


class TestChatRequestResponseSchemas:
    """Tests for Pydantic request/response schema validation."""

    def test_chat_request_valid(self):
        """Valid request payload is successfully parsed."""
        req = ChatRequest(message="Add 5 and 10", user_name="ameer")
        assert req.message == "Add 5 and 10"
        assert req.user_name == "ameer"
        assert req.thread_id is None

    def test_chat_request_missing_message_fails(self):
        """Missing required message field raises Pydantic ValidationError."""
        with pytest.raises(ValidationError):
            ChatRequest()

    def test_chat_response_schema(self):
        """ChatResponse schema guarantees response string and thread_id."""
        res = ChatResponse(response="15", thread_id="test-uuid-123")
        assert res.response == "15"
        assert res.thread_id == "test-uuid-123"


class TestChatEndpointLogic:
    """Tests for POST /chat execution logic."""

    def test_chat_invalid_thread_id_raises_404(self, monkeypatch):
        """
        Fail-Fast Test:
        Passing a non-existent thread_id must immediately raise HTTPException(404)
        WITHOUT calling the agent or consuming LLM tokens.
        """
        monkeypatch.setattr("backend.main.create_user", lambda username: 1)
        monkeypatch.setattr("backend.main.conversation_exists", lambda thread_id: False)

        request = ChatRequest(
            message="Add 2 and 3",
            user_name="ameer",
            thread_id="00000000-0000-0000-0000-000000000000"
        )

        coro = chat(request)
        with pytest.raises(HTTPException) as exc_info:
            try:
                coro.send(None)
            finally:
                coro.close()

        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Conversation thread not found"
