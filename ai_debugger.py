"""
AI Bug Analyzer — core analysis module.

Uses Retrieval-Augmented Generation (RAG) to find relevant bug patterns,
then calls a local Ollama model with that context to produce a structured
JSON analysis of the submitted code.

Requires Ollama running locally: https://ollama.com
Default model: gemma2:2b  (ollama pull gemma2:2b)

Usage:
    from ai_debugger import analyze_code
    result = analyze_code(my_code_string)
"""
import json
import re
from typing import Any, Dict, List

import ollama

from logger import get_logger
from rag_context import retrieve

logger = get_logger(__name__)

_STATIC_INSTRUCTIONS = """You are an expert Python and Streamlit debugger.

Analyze the provided code and respond with a JSON object using EXACTLY this schema:
{
  "summary": "Brief overall assessment of the code quality and bugs found",
  "confidence": 0.0,
  "bugs": [
    {
      "id": "bug_1",
      "title": "Short bug title",
      "description": "What is wrong and why it causes a problem",
      "line_hint": "Approximate line or code fragment where bug appears",
      "severity": "critical | high | medium | low"
    }
  ],
  "fixes": [
    {
      "bug_id": "bug_1",
      "fix_description": "How to fix this bug",
      "code_example": "Short corrected code snippet"
    }
  ]
}

Rules:
- confidence is a float 0.0 (very uncertain) to 1.0 (very confident).
- Return ONLY valid JSON. Do not add markdown fences or text outside the JSON object.
- If no bugs are found, return an empty bugs array and confidence ~0.9."""


def _format_rag_context(patterns: List[Dict]) -> str:
    """Convert retrieved patterns into a compact text block for the prompt."""
    if not patterns:
        return "No specific matching patterns found; use general Python/Streamlit knowledge."

    lines = []
    for p in patterns:
        lines.append(f"Pattern: {p['title']}")
        lines.append(f"  Issue: {p['description']}")
        lines.append(f"  Fix:   {p['fix_strategy']}")
        lines.append("")
    return "\n".join(lines)


def analyze_code(
    code_snippet: str,
    model: str = "gemma2:2b",
) -> Dict[str, Any]:
    """
    Analyze a Python / Streamlit code snippet for bugs.

    Steps:
      1. RAG retrieval — keyword-match the snippet against known bug patterns.
      2. Prompt construction — combine static instructions + RAG context.
      3. Ollama call — local LLM inference, no API key required.
      4. JSON parsing — extract structured result with safe fallbacks.
      5. Logging — record confidence and bug count.

    Args:
        code_snippet: Source code to analyze.
        model: Ollama model name (must be pulled locally, e.g. "mistral:latest").

    Returns:
        Dict with keys: summary, confidence (float), bugs (list), fixes (list).
        On any failure, returns a safe fallback dict containing an "error" key.
    """
    logger.info("Starting code analysis. code_length=%d chars", len(code_snippet))

    # Step 1: RAG — retrieve relevant bug patterns
    patterns = retrieve(code_snippet)
    logger.debug(
        "RAG retrieved %d pattern(s): %s",
        len(patterns),
        [p["id"] for p in patterns],
    )

    rag_context = _format_rag_context(patterns)

    # Step 2: Build prompt
    system_prompt = (
        f"{_STATIC_INSTRUCTIONS}\n\n"
        f"Bug pattern references for this analysis:\n{rag_context}"
    )

    try:
        # Step 3: Call local Ollama model
        response = ollama.chat(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"Please analyze this code for bugs:\n\n"
                        f"```python\n{code_snippet}\n```"
                    ),
                },
            ],
        )

        raw_text = response.message.content.strip()
        logger.debug("Raw model response: %d chars", len(raw_text))

        # Step 4: Parse JSON — strip accidental markdown fences
        json_text = re.sub(
            r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.MULTILINE
        ).strip()
        result: Dict[str, Any] = json.loads(json_text)

        # Ensure required keys exist
        result.setdefault("summary", "Analysis complete.")
        result.setdefault("confidence", 0.5)
        result.setdefault("bugs", [])
        result.setdefault("fixes", [])

        # Step 5: Log outcome
        logger.info(
            "Analysis complete. confidence=%.2f bugs=%d fixes=%d",
            result["confidence"],
            len(result["bugs"]),
            len(result["fixes"]),
        )
        return result

    except json.JSONDecodeError as exc:
        logger.error("JSON parse failed: %s", exc)
        return {
            "summary": "Analysis returned unparseable output. Please try again.",
            "confidence": 0.0,
            "bugs": [],
            "fixes": [],
            "error": str(exc),
        }
    except Exception as exc:
        logger.error("API call failed: %s", exc)
        return {
            "summary": f"Analysis failed: {exc}",
            "confidence": 0.0,
            "bugs": [],
            "fixes": [],
            "error": str(exc),
        }
