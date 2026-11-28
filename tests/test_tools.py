"""
Unit tests for ReAct Agent arithmetic tools.

Why this matters for GenAI roles:
Even though the LLM decides *which* tool to call, the tools themselves are
deterministic Python functions. A bug in a tool breaks the entire agent workflow.
Always unit-test tools independently from the LLM.
"""

import pytest
from tools.base_tools import add, subtract, multiply, TOOLS


class TestArithmeticTools:
    """Tests for core math tools used by the ReAct agent."""

    def test_add_positive_numbers(self):
        """Verifies addition of standard positive integers."""
        # When LangChain invokes a tool, it uses .invoke(dict)
        result = add.invoke({"x": 10, "y": 25})
        assert result == 35

    def test_add_negative_numbers(self):
        """Verifies addition with negative numbers."""
        result = add.invoke({"x": -10, "y": 5})
        assert result == -5

    def test_subtract_positive_numbers(self):
        """Verifies standard subtraction."""
        result = subtract.invoke({"x": 50, "y": 20})
        assert result == 30

    def test_subtract_negative_result(self):
        """Verifies subtraction producing a negative result."""
        result = subtract.invoke({"x": 5, "y": 15})
        assert result == -10

    def test_multiply_numbers(self):
        """Verifies multiplication."""
        result = multiply.invoke({"x": 6, "y": 7})
        assert result == 42

    def test_multiply_by_zero(self):
        """Verifies edge case: multiplying by zero."""
        result = multiply.invoke({"x": 100, "y": 0})
        assert result == 0

    def test_tools_list_registration(self):
        """
        Verifies that all required tools are registered in the TOOLS list.
        If a tool is missing from this list, the LLM will not be able to bind or call it.
        """
        assert len(TOOLS) == 3
        tool_names = [t.name for t in TOOLS]
        assert "add" in tool_names
        assert "subtract" in tool_names
        assert "multiply" in tool_names

    def test_tool_docstrings_exist(self):
        """
        Why this test is critical in GenAI:
        LLMs rely on tool descriptions (docstrings) to decide WHEN and HOW to call tools.
        If a developer removes a docstring, the LLM loses context.
        """
        for t in TOOLS:
            assert t.description is not None
            assert len(t.description.strip()) > 0
