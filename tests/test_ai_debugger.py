"""
Tests for the AI Bug Analyzer system.

API calls are mocked so these tests run offline and fast.
The tests verify RAG retrieval, prompt formatting, JSON parsing,
and error-handling behaviour.
"""
import json
import pytest
from unittest.mock import MagicMock, patch

from rag_context import BUG_PATTERNS, retrieve
from ai_debugger import _format_rag_context, analyze_code


# ---------------------------------------------------------------------------
# RAG retrieval (rag_context.retrieve)
# ---------------------------------------------------------------------------

def test_retrieve_identifies_hint_inversion():
    code = "if guess > secret: return 'Too Low', 'Go HIGHER!'"
    patterns = retrieve(code)
    ids = [p["id"] for p in patterns]
    assert "hint_inversion" in ids


def test_retrieve_identifies_session_state_issue():
    code = "st.session_state button rerun reset"
    patterns = retrieve(code)
    ids = [p["id"] for p in patterns]
    assert "streamlit_session_state" in ids


def test_retrieve_identifies_type_mismatch():
    code = "secret = str(st.session_state.secret)"
    patterns = retrieve(code)
    ids = [p["id"] for p in patterns]
    assert "type_mismatch" in ids


def test_retrieve_returns_at_most_top_k():
    # A code snippet with many keywords should not exceed top_k
    code = " ".join(kw for p in BUG_PATTERNS for kw in p["keywords"])
    patterns = retrieve(code, top_k=2)
    assert len(patterns) <= 2


def test_retrieve_empty_for_unrelated_code():
    code = "import numpy as np\nx = np.zeros((10, 10))"
    patterns = retrieve(code)
    assert isinstance(patterns, list)  # may be empty but should not raise


# ---------------------------------------------------------------------------
# RAG context formatting (_format_rag_context)
# ---------------------------------------------------------------------------

def test_format_rag_context_with_patterns():
    patterns = BUG_PATTERNS[:1]
    text = _format_rag_context(patterns)
    assert "Pattern:" in text
    assert "Issue:" in text
    assert "Fix:" in text


def test_format_rag_context_empty_returns_fallback():
    text = _format_rag_context([])
    assert "No specific" in text


# ---------------------------------------------------------------------------
# analyze_code (with mocked Anthropic client)
# ---------------------------------------------------------------------------

def _make_mock_response(payload: dict) -> MagicMock:
    """Build a mock Ollama response object."""
    mock_resp = MagicMock()
    mock_resp.message.content = json.dumps(payload)
    return mock_resp


@patch("ai_debugger.ollama.chat")
def test_analyze_code_returns_structured_result(mock_chat):
    expected = {
        "summary": "Found 1 bug.",
        "confidence": 0.92,
        "bugs": [
            {
                "id": "bug_1",
                "title": "Inverted hints",
                "description": "Hints are backwards.",
                "line_hint": "if guess > secret: return 'Too Low'",
                "severity": "high",
            }
        ],
        "fixes": [
            {
                "bug_id": "bug_1",
                "fix_description": "Swap the return values.",
                "code_example": "if guess > secret: return 'Too High'",
            }
        ],
    }
    mock_chat.return_value = _make_mock_response(expected)

    result = analyze_code("if guess > secret: return 'Too Low'")

    assert result["confidence"] == 0.92
    assert len(result["bugs"]) == 1
    assert result["bugs"][0]["severity"] == "high"
    assert len(result["fixes"]) == 1


@patch("ai_debugger.ollama.chat")
def test_analyze_code_handles_api_exception(mock_chat):
    mock_chat.side_effect = Exception("Ollama not running")

    result = analyze_code("some code")

    assert result["confidence"] == 0.0
    assert result["bugs"] == []
    assert "error" in result


@patch("ai_debugger.ollama.chat")
def test_analyze_code_handles_json_parse_error(mock_chat):
    mock_resp = MagicMock()
    mock_resp.message.content = "This is not JSON at all."
    mock_chat.return_value = mock_resp

    result = analyze_code("some code")

    assert result["confidence"] == 0.0
    assert "error" in result


@patch("ai_debugger.ollama.chat")
def test_analyze_code_applies_safe_defaults(mock_chat):
    # Response missing optional keys — defaults should be applied
    partial = {"confidence": 0.7}
    mock_chat.return_value = _make_mock_response(partial)

    result = analyze_code("x = 1")

    assert "summary" in result
    assert "bugs" in result
    assert "fixes" in result
    assert result["confidence"] == 0.7
