# AI Bug Analyzer: Applied AI System Project

## Link
https://www.loom.com/share/110573d175504385a002bc55ffb96560

## Reflection
This project says I think in systems, not just features. Rather than stopping at "call an LLM and display the result," I layered in RAG retrieval, prompt caching, structured JSON output, and an observability log, with each decision justified by a concrete trade-off I was willing to own. The testing suite (26 tests, all offline via mocks) shows I treat reliability as a first-class concern, not an afterthought. The ethics section reveals something I value more than most: I am honest about what the system cannot do, including an uncalibrated confidence score, a brittle keyword retriever, and a narrow bug-pattern corpus. The "Collaboration with AI" section is the most self-aware part: I accepted a useful suggestion and pushed back on a flawed one, which means I use AI as a thinking partner rather than an oracle. The lazy-initialization fix for the API client, discovered only when the app crashed without a key, shows I learn from real failure modes rather than hypothetical ones. Taken together, this project reflects an engineer who ships working software, understands its limits, and does not pretend the hard parts do not exist.

## Original Project

**Module 1 — Game Glitch Investigator**
The original project was a deliberately broken Streamlit number-guessing game. The goal was to diagnose five hidden bugs — including inverted hints, a type-mismatch that caused wrong comparisons, an off-by-one in the attempt counter, a New Game button that did not reset state, and a stale UI widget — and fix them by refactoring game logic into a testable `logic_utils.py` module. The project taught hands-on debugging, Streamlit session state, and the value of writing automated tests before patching code.

---

## What This Project Does

This applied AI system extends the Game Glitch Investigator into an **AI-powered code debugger**. Users can paste any Python or Streamlit code snippet into the "AI Bug Analyzer" tab and receive a structured analysis: every bug identified, its severity, and a concrete fix suggestion — along with a confidence score indicating how certain the model is.

The system is built around two ideas:

1. **Retrieval-Augmented Generation (RAG):** Before calling the LLM, the system keyword-searches a curated knowledge base of six common Streamlit/Python bug patterns. The most relevant patterns are injected into the system prompt, giving the model targeted context it would not otherwise have.
2. **Prompt caching:** The static instruction block is marked `cache_control: ephemeral` on the Anthropic API, so repeated calls within a five-minute window re-use the cached prompt and respond faster.

The original guessing game remains fully playable in Tab 1, so both the "subject of debugging" (the game) and the "AI debugger" live in the same application.

---

## Architecture Overview

> See [`assets/architecture_diagram.md`](assets/architecture_diagram.md) for the Mermaid source.
> Open it in [Mermaid Live Editor](https://mermaid.live), export as PNG, and save to `assets/architecture.png`.

```
┌─────────────────────────────────────────────────────────────┐
│                      Streamlit App (app.py)                  │
│  ┌──────────────────┐        ┌──────────────────────────┐   │
│  │  Tab 1: Play Game│        │  Tab 2: AI Bug Analyzer  │   │
│  │  (logic_utils.py)│        │                          │   │
│  └──────────────────┘        │  ┌────────────────────┐  │   │
│                               │  │  ai_debugger.py    │  │   │
│                               │  │  analyze_code()    │  │   │
│                               │  └──────┬─────┬───────┘  │   │
│                               │         │     │           │   │
│                               │  ┌──────▼──┐ ┌▼────────┐ │   │
│                               │  │rag_ctx  │ │Anthropic│ │   │
│                               │  │retrieve │ │ Claude  │ │   │
│                               │  │(RAG)    │ │  API    │ │   │
│                               │  └─────────┘ └─────────┘ │   │
│                               │         │                  │   │
│                               │  ┌──────▼──────────────┐  │   │
│                               │  │    logger.py         │  │   │
│                               │  │    logs/debug.log    │  │   │
│                               │  └──────────────────────┘  │   │
│                               └──────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Data flow:**
1. User pastes code → `analyze_code(code_snippet)` is called.
2. `rag_context.retrieve()` keyword-scores the snippet against 6 bug patterns and returns the top-3 matches.
3. `ai_debugger.py` builds a two-block system prompt: static instructions (cached) + RAG context (uncached).
4. Claude returns a JSON object: `summary`, `confidence`, `bugs[]`, `fixes[]`.
5. Results are displayed in the Streamlit UI and logged to `logs/debug.log`.
6. Human reviews confidence score and accepts or overrides suggestions.

---

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- An [Anthropic API key](https://console.anthropic.com/)

### Step-by-step

```bash
# 1. Clone or open the project folder
cd applied-ai-system-project

# 2. Create and activate a virtual environment
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env
# Open .env and replace "your_api_key_here" with your real key

# 5. Run the app
python -m streamlit run app.py
```

The app opens at `http://localhost:8501`.

- **Tab 1 — Play Game:** No API key required. Play the fully debugged number guessing game.
- **Tab 2 — AI Bug Analyzer:** Requires `ANTHROPIC_API_KEY`. Paste code and click "Analyze Code".

### Running Tests

```bash
pytest
```

All 26 tests run offline (no API key needed) thanks to mocked Anthropic responses.

---

## Sample Interactions

### Example 1 — Inverted Hints Bug

**Input:**
```python
def check_guess(guess, secret):
    if guess == secret:
        return "Win", "Correct!"
    if guess > secret:
        return "Too Low", "Go HIGHER!"   # hints are backwards
    return "Too High", "Go LOWER!"
```

**AI Output (abbreviated):**
```json
{
  "summary": "The function contains an inverted comparison: when the guess exceeds the secret the code returns 'Too Low', which is the wrong hint.",
  "confidence": 0.97,
  "bugs": [
    {
      "id": "bug_1",
      "title": "Inverted Hints (Too High / Too Low Swapped)",
      "description": "When guess > secret the player guessed too HIGH, but the code returns 'Too Low' telling them to go higher — the opposite of what they should do.",
      "line_hint": "if guess > secret: return 'Too Low', 'Go HIGHER!'",
      "severity": "critical"
    }
  ],
  "fixes": [
    {
      "bug_id": "bug_1",
      "fix_description": "Swap the return values so 'Too High' is returned when guess > secret.",
      "code_example": "if guess > secret:\n    return 'Too High', 'Go LOWER!'\nreturn 'Too Low', 'Go HIGHER!'"
    }
  ]
}
```

---

### Example 2 — Session State Not Persisted

**Input:**
```python
import streamlit as st
import random

secret = random.randint(1, 100)   # resets every rerun
attempts = 0

if st.button("Submit"):
    attempts += 1
    st.write(f"Attempt {attempts}")
```

**AI Output (abbreviated):**
```json
{
  "summary": "Two variables (secret and attempts) are defined outside st.session_state and will reset to their initial values on every Streamlit rerun.",
  "confidence": 0.95,
  "bugs": [
    {
      "id": "bug_1",
      "title": "Secret Number Resets Every Rerun",
      "description": "random.randint() is called at module level. Every time the user clicks a button Streamlit reruns the script and a new secret is generated, making the game unwinnable.",
      "severity": "critical"
    },
    {
      "id": "bug_2",
      "title": "Attempt Counter Resets Every Rerun",
      "description": "attempts = 0 runs on every rerun, so the counter never increases past 1.",
      "severity": "high"
    }
  ],
  "fixes": [
    {
      "bug_id": "bug_1",
      "fix_description": "Store the secret in st.session_state so it persists across reruns.",
      "code_example": "if 'secret' not in st.session_state:\n    st.session_state.secret = random.randint(1, 100)"
    }
  ]
}
```

---

### Example 3 — Clean Code (No Bugs)

**Input:**
```python
def add(a: int, b: int) -> int:
    return a + b
```

**AI Output (abbreviated):**
```json
{
  "summary": "The function is straightforward and correct. No bugs detected.",
  "confidence": 0.95,
  "bugs": [],
  "fixes": []
}
```

---

## Design Decisions

| Decision | Rationale | Trade-off |
|---|---|---|
| **RAG via keyword matching** | No vector database or embeddings needed — works offline and is instant. | Less semantically flexible than cosine similarity; misses bugs whose code doesn't contain the exact keywords. |
| **Claude Haiku as default model** | Fast response time and low cost; appropriate for a code analysis task that doesn't require deep reasoning. | May miss subtle or multi-step bugs that Sonnet or Opus would catch. |
| **Prompt caching on static instructions** | The instruction block is large and reused on every call. Caching it reduces latency and cost on repeat requests within 5 minutes. | Cache misses on the first call and after 5 min TTL expire; minimal impact in practice. |
| **Structured JSON output** | Forces the model to produce machine-readable results that the UI can parse into metrics and expandable sections. | The model occasionally wraps JSON in markdown fences; the parser strips these with a regex fallback. |
| **Two-tab Streamlit layout** | Keeps the original game and the AI system in one app so the connection between the two is obvious. | The sidebar settings (difficulty) visually bleed into the AI tab; acceptable for a portfolio project. |
| **Deferred import of ai_debugger** | `from ai_debugger import analyze_code` is inside the button handler, so `anthropic` is only imported when the AI tab is used. This keeps startup fast even without a key. | Slightly unusual pattern; documented in a comment. |

---

## Testing Summary

| Suite | Tests | Status | Notes |
|---|---|---|---|
| `test_game_logic.py` | 17 | All pass | Pure unit tests — no Streamlit, no API |
| `test_ai_debugger.py` | 9 | All pass | Anthropic client fully mocked |
| **Total** | **26** | **26 / 26** | |

**What worked well:** Mocking the Anthropic client with `unittest.mock.patch` made it easy to test JSON parsing, safe defaults, and error-handling paths without a real API key or network.

**What was tricky:** The model occasionally wraps its JSON in markdown code fences (` ```json ... ``` `). A regex strip in `analyze_code()` handles this, but it required discovering the failure mode first by testing with a real API call.

**Confidence score observations:** Across informal live tests, confidence averaged ~0.90 for clearly buggy code and ~0.93 for clean code. The model was least confident (0.7–0.75) on ambiguous snippets where bugs were present but the code pattern didn't match any RAG patterns.

---

## Reflection and Ethics

### Limitations and Biases

The RAG knowledge base contains only six hand-authored bug patterns drawn entirely from Streamlit/game-logic scenarios. The system will miss bugs outside this domain (SQL injection, async race conditions, memory leaks) unless the patterns are expanded. The keyword-matching retrieval is brittle: if a developer uses different variable names the relevant pattern may not be retrieved, and the model loses the targeted context that improves its accuracy.

The confidence score is self-reported by the LLM and is not calibrated against ground-truth labels. A high confidence does not guarantee correctness — the model can be confidently wrong, especially on code patterns it rarely sees in training.

### Misuse Potential

A code analysis tool could be misused to identify security vulnerabilities for exploitation rather than defense, or to analyze proprietary code without authorization. Mitigations already in place: the system requires the user to manually paste code (no file-system access), all analysis is local to the user's machine, and no code is stored or logged beyond `logs/debug.log` which is gitignored.

### Surprises During Testing

The most surprising finding was how frequently the model stripped its own JSON in markdown fences even when the system prompt explicitly said "return only valid JSON." The regex fallback was added after discovering this failure in a live test run. A second surprise was that confidence scores were actually useful as a signal: the model's self-reported uncertainty correlated roughly with cases where the RAG retrieval returned zero patterns.

### Collaboration with AI

**Helpful suggestion:** When designing the RAG retrieval strategy, Claude suggested using keyword frequency scoring as a lightweight alternative to embedding-based cosine similarity. This was the right call for a project that needs to run without external dependencies — it's fast, transparent, and easy to debug.

**Flawed suggestion:** Claude initially suggested storing the Anthropic client as a module-level global initialized at import time. This caused the app to crash on startup when no API key was present, because the `Anthropic()` constructor raised immediately. The fix was lazy initialization: the client is only created when `_get_client()` is first called inside `analyze_code()`, which only runs when the user actively clicks "Analyze Code."
