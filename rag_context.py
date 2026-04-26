"""
RAG knowledge base for common Python / Streamlit bugs.

retrieve() scores each pattern against a code snippet using keyword frequency
and returns the top-k most relevant patterns. These are injected into the
Claude system prompt so the model has targeted context before it generates
its analysis.
"""
from typing import List, Dict

BUG_PATTERNS: List[Dict] = [
    {
        "id": "streamlit_session_state",
        "title": "Streamlit Session State Not Persisted",
        "keywords": ["session_state", "st.session_state", "rerun", "button", "reset", "disappear"],
        "description": (
            "In Streamlit, the entire script re-runs on every user interaction. "
            "Variables defined outside of st.session_state are re-initialized each run. "
            "This causes counters, game secrets, and scores to reset unexpectedly."
        ),
        "fix_strategy": (
            "Wrap persistent values with: "
            "if 'key' not in st.session_state: st.session_state.key = initial_value"
        ),
    },
    {
        "id": "hint_inversion",
        "title": "Inverted Comparison Hints (Too High / Too Low Swapped)",
        "keywords": ["higher", "lower", "too high", "too low", "go higher", "go lower", "hint"],
        "description": (
            "A classic logic bug where 'too high' and 'too low' messages are swapped. "
            "Occurs when the comparison direction in the conditional is reversed, "
            "telling players to go higher when they should go lower."
        ),
        "fix_strategy": (
            "Remember: if guess > secret → player went TOO HIGH → tell them to go LOWER. "
            "if guess < secret → player went TOO LOW → tell them to go HIGHER."
        ),
    },
    {
        "id": "type_mismatch",
        "title": "Integer / String Type Mismatch in Comparison",
        "keywords": ["str(", "int(", "type", "TypeError", "string", "integer", "cast"],
        "description": (
            "When the secret is cast to string, Python uses lexicographic ordering. "
            "'9' > '10' is True as strings, but 9 < 10 is True as integers. "
            "This produces completely wrong hints."
        ),
        "fix_strategy": (
            "Keep the secret number as an integer throughout. "
            "Parse user input to int before any comparison."
        ),
    },
    {
        "id": "attempt_counter_init",
        "title": "Off-by-One in Attempt Counter Initialization",
        "keywords": ["attempts", "attempt_limit", "attempt_number", "counter", "off by one", "= 1"],
        "description": (
            "Initializing the attempt counter at 1 instead of 0 means the game "
            "starts with one attempt already consumed, ending one round early."
        ),
        "fix_strategy": (
            "Initialize attempt counters at 0 and increment at the start of each "
            "guess-processing block."
        ),
    },
    {
        "id": "game_status_reset",
        "title": "Game Status Not Reset on New Game",
        "keywords": ["status", "won", "lost", "playing", "new game", "restart", "reset", "new_game"],
        "description": (
            "When starting a new game, all session state must be reset including "
            "the game status flag. If 'won' or 'lost' is not cleared, the game "
            "stays in an end state even after the New Game button is clicked."
        ),
        "fix_strategy": (
            "In the new-game handler reset every key: "
            "secret, attempts, score, status, and history."
        ),
    },
    {
        "id": "ui_render_order",
        "title": "Stale UI Display Due to Render Order",
        "keywords": ["st.empty", "empty", "render", "display", "stale", "order", "placeholder"],
        "description": (
            "Streamlit renders elements top-to-bottom. A status widget created before "
            "the game logic runs will always show the previous state. "
            "st.empty() lets you place a placeholder and fill it after logic completes."
        ),
        "fix_strategy": (
            "Create a placeholder before game logic: placeholder = st.empty(). "
            "After processing, call placeholder.info(...) with the updated value."
        ),
    },
]


def retrieve(code_snippet: str, top_k: int = 3) -> List[Dict]:
    """
    Return up to top_k bug patterns most relevant to code_snippet.

    Relevance is measured by the number of pattern keywords found in the
    lowercased code snippet. Patterns with a score of 0 are excluded.

    Args:
        code_snippet: Source code string to match against.
        top_k: Maximum number of patterns to return.

    Returns:
        List of pattern dicts sorted by descending relevance score.
    """
    code_lower = code_snippet.lower()
    scored: List[tuple] = []

    for pattern in BUG_PATTERNS:
        score = sum(1 for kw in pattern["keywords"] if kw.lower() in code_lower)
        if score > 0:
            scored.append((score, pattern))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in scored[:top_k]]
