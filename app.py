import random

import streamlit as st

from logic_utils import (
    check_guess,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)

st.set_page_config(
    page_title="Game Glitch Investigator + AI Bug Analyzer",
    page_icon="🎮",
    layout="wide",
)

tab_game, tab_ai = st.tabs(["🎮 Play Game", "🤖 AI Bug Analyzer"])

# ---------------------------------------------------------------------------
# Tab 1: Number Guessing Game (original Module 1 project, fully debugged)
# ---------------------------------------------------------------------------
with tab_game:
    st.title("🎮 Game Glitch Investigator")
    st.caption("A fully debugged number guessing game — all five original bugs resolved.")

    st.sidebar.header("Game Settings")
    difficulty = st.sidebar.selectbox("Difficulty", ["Easy", "Normal", "Hard"], index=1)

    attempt_limit_map = {"Easy": 6, "Normal": 8, "Hard": 5}
    attempt_limit = attempt_limit_map[difficulty]
    low, high = get_range_for_difficulty(difficulty)

    st.sidebar.caption(f"Range: {low} – {high}")
    st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

    # --- Session state init ---
    if "secret" not in st.session_state:
        st.session_state.secret = random.randint(low, high)
    if "attempts" not in st.session_state:
        st.session_state.attempts = 0
    if "score" not in st.session_state:
        st.session_state.score = 0
    if "status" not in st.session_state:
        st.session_state.status = "playing"
    if "history" not in st.session_state:
        st.session_state.history = []

    # Placeholder rendered before game logic so it updates in the right spot
    attempts_info = st.empty()

    with st.expander("Developer Debug Info"):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts used:", st.session_state.attempts)
        st.write("Score:", st.session_state.score)
        st.write("Status:", st.session_state.status)
        st.write("History:", st.session_state.history)

    col_hint, col_new = st.columns([3, 1])
    with col_hint:
        show_hint = st.checkbox("Show hint", value=True)
    with col_new:
        new_game = st.button("New Game 🔁")

    with st.form("guess_form", clear_on_submit=True):
        raw_guess = st.text_input("Enter your guess:")
        submit = st.form_submit_button("Submit Guess 🚀")

    # --- New game handler ---
    if new_game:
        st.session_state.attempts = 0
        st.session_state.secret = random.randint(low, high)
        st.session_state.score = 0
        st.session_state.status = "playing"
        st.session_state.history = []
        st.success("New game started!")
        st.rerun()

    # --- Guard: game already over ---
    if st.session_state.status != "playing":
        if st.session_state.status == "won":
            st.success("You already won! Start a new game to play again.")
        else:
            st.error("Game over. Start a new game to try again.")
        attempts_info.info(
            f"Guess a number between {low} and {high}. "
            f"Attempts left: {attempt_limit - st.session_state.attempts}"
        )
        st.stop()

    # --- Submit handler ---
    if submit:
        st.session_state.attempts += 1
        ok, guess_int, err = parse_guess(raw_guess)

        if not ok:
            st.session_state.history.append(raw_guess)
            st.error(err)
        else:
            st.session_state.history.append(guess_int)
            outcome = check_guess(guess_int, st.session_state.secret)

            hint_messages = {
                "Win": "🎉 Correct!",
                "Too High": "📉 Go LOWER!",
                "Too Low": "📈 Go HIGHER!",
            }
            if show_hint:
                st.warning(hint_messages.get(outcome, ""))

            st.session_state.score = update_score(
                current_score=st.session_state.score,
                outcome=outcome,
                attempt_number=st.session_state.attempts,
            )

            if outcome == "Win":
                st.balloons()
                st.session_state.status = "won"
                st.success(
                    f"You won! The secret was {st.session_state.secret}. "
                    f"Final score: {st.session_state.score}"
                )
            elif st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

    # Update the placeholder widget with current state
    attempts_info.info(
        f"Guess a number between {low} and {high}. "
        f"Attempts left: {attempt_limit - st.session_state.attempts}"
    )

    st.divider()
    st.caption("Originally built by an AI that claimed this code was production-ready.")


# ---------------------------------------------------------------------------
# Tab 2: AI Bug Analyzer (new applied AI feature — RAG + Ollama)
# ---------------------------------------------------------------------------
with tab_ai:
    st.title("🤖 AI Bug Analyzer")
    st.caption(
        "Paste Python or Streamlit code below. "
        "The system retrieves relevant bug patterns (RAG), "
        "then calls a local Ollama model to produce a structured analysis."
    )

    # Check if Ollama is reachable
    def _ollama_running() -> bool:
        try:
            import ollama as _ol
            _ol.list()
            return True
        except Exception:
            return False

    ollama_ok = _ollama_running()
    if not ollama_ok:
        st.warning(
            "**Ollama is not running.** "
            "Start it with `ollama serve` in a terminal, then refresh this page.",
            icon="⚠️",
        )

    # Session state for AI results
    if "ai_result" not in st.session_state:
        st.session_state.ai_result = None

    # Pre-loaded example: the original buggy check_guess from Module 1
    default_code = """\
def check_guess(guess, secret):
    if guess == secret:
        return "Win", "Correct!"
    # Bug: hints are inverted — go higher when you should go lower
    if guess > secret:
        return "Too Low", "Go HIGHER!"
    return "Too High", "Go LOWER!"
"""

    code_input = st.text_area(
        "Code to analyze:",
        value=default_code,
        height=220,
        key="ai_code_input",
    )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        analyze_btn = st.button(
            "Analyze Code 🔍",
            disabled=not ollama_ok,
            help="Requires Ollama running locally (ollama serve)",
        )
    with col_b:
        if st.button("Clear Results 🗑️"):
            st.session_state.ai_result = None
            st.rerun()

    if analyze_btn and code_input.strip():
        from ai_debugger import analyze_code  # deferred import keeps startup fast

        with st.spinner("Retrieving bug patterns and calling Claude…"):
            st.session_state.ai_result = analyze_code(code_input)

    # --- Display results ---
    result = st.session_state.ai_result
    if result:
        st.divider()

        confidence = float(result.get("confidence", 0))
        bugs = result.get("bugs", [])
        fixes = result.get("fixes", [])

        m1, m2, m3 = st.columns(3)
        m1.metric("Confidence", f"{int(confidence * 100)}%")
        m2.metric("Bugs Found", len(bugs))
        m3.metric("Fixes Suggested", len(fixes))

        st.subheader("Summary")
        st.write(result.get("summary", "No summary available."))

        if result.get("error"):
            st.error(f"Error: {result['error']}")

        if bugs:
            st.subheader("Identified Bugs")
            severity_icon = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢",
            }
            for bug in bugs:
                icon = severity_icon.get(bug.get("severity", "medium"), "⚪")
                with st.expander(f"{icon} [{bug.get('severity','?').upper()}] {bug.get('title','Unnamed Bug')}"):
                    st.write(bug.get("description", ""))
                    if bug.get("line_hint"):
                        st.code(bug["line_hint"], language="python")

        if fixes:
            st.subheader("Suggested Fixes")
            for fix in fixes:
                with st.expander(f"Fix → {fix.get('bug_id', 'unknown')}"):
                    st.write(fix.get("fix_description", ""))
                    if fix.get("code_example"):
                        st.code(fix["code_example"], language="python")

    st.divider()
    st.caption(
        "AI Bug Analyzer uses RAG (rag_context.py) + Claude (ai_debugger.py). "
        "Results are logged to logs/debug.log."
    )
