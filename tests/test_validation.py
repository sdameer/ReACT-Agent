"""
Unit tests for data validation and UUID parsing helpers.

Why this matters for backend roles:
A classic security and stability vulnerability in web backends is failing to validate
user-provided identifiers (like thread_id) before querying the database.
Invalid UUIDs can cause raw database driver exceptions (e.g., PostgreSQL error 22P02).
"""

import uuid
from unittest.mock import patch, MagicMock
from database.helper import conversation_exists


class TestConversationValidation:
    """Verifies that conversation_exists gracefully rejects invalid UUID formats without crashing."""

    def test_invalid_string_format(self):
        """Passing non-UUID strings must safely return False, not raise an unhandled Exception."""
        assert conversation_exists("not-a-valid-uuid") is False
        assert conversation_exists("12345") is False
        assert conversation_exists("random-text-here") is False

    def test_empty_string(self):
        """Empty string must return False."""
        assert conversation_exists("") is False

    def test_none_value(self):
        """Passing None must return False safely without TypeError."""
        assert conversation_exists(None) is False

    def test_special_characters_sql_injection(self):
        """Malicious inputs or SQL injection attempts in UUID field must safely return False."""
        assert conversation_exists("'; DROP TABLE users; --") is False
        assert conversation_exists("<script>alert(1)</script>") is False

    def test_valid_uuid_format_queries_db(self):
        """
        Verifies that a syntactically valid UUID passes validation and proceeds
        to query the database safely.
        """
        random_uuid = str(uuid.uuid4())
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None  # simulate conversation not in DB
        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        with patch("database.helper.get_db_connection") as mock_get_db:
            mock_get_db.return_value.__enter__.return_value = mock_conn
            result = conversation_exists(random_uuid)
            assert result is False
            mock_cursor.execute.assert_called_once()
