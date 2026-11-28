"""
Pytest configuration and global fixtures.

Why this file matters:
1. conftest.py is automatically loaded by pytest before executing any test.
2. It allows patching compatibility differences across environments without touching production code.
3. Provides shared fixtures for mock databases so tests can run offline and in CI in milliseconds.
"""

import os
import pytest
from unittest.mock import MagicMock

# 1. Compatibility patch for Starlette / FastAPI routing across environments
import starlette.routing
_orig_router_init = starlette.routing.Router.__init__

def _patched_router_init(self, *args, **kwargs):
    kwargs.pop("on_startup", None)
    kwargs.pop("on_shutdown", None)
    return _orig_router_init(self, *args, **kwargs)

starlette.routing.Router.__init__ = _patched_router_init

# 2. Disable LangSmith network reporting during test runs
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
if not os.environ.get("GROQ_API_KEY"):
    os.environ["GROQ_API_KEY"] = "gsk_test_mock_key"


@pytest.fixture(autouse=True)
def mock_db_globally(monkeypatch):
    """
    Globally mocks database pool and connection context manager
    so tests run lightning-fast without waiting on TCP network timeouts.
    """
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None
    mock_cursor.fetchall.return_value = []

    mock_conn = MagicMock()
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

    class MockContext:
        def __enter__(self):
            return mock_conn
        def __exit__(self, *args):
            pass

    monkeypatch.setattr("database.connect.get_db_connection", lambda: MockContext())
    monkeypatch.setattr("database.model.memory.init_db", lambda: None)
    monkeypatch.setattr("database.connect.close_db_pool", lambda: None)
