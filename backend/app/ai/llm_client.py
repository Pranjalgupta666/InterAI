"""
Optional integration with a locally-running Ollama server (https://ollama.com).

Ollama is free, open-source, and runs entirely on your own machine - there is no
API key and no per-request cost. This module is only used when OLLAMA_ENABLED=true
in your .env file AND an Ollama server is actually running locally. If either
condition isn't met, every function here safely returns None and the caller
(question_bank.py) falls back to the built-in template/heuristic AI, so the app
works fully offline with zero setup by default.

To use this optional mode:
  1. Install Ollama from https://ollama.com (free)
  2. Run: ollama pull llama3.2   (or any other free local model)
  3. Run: ollama serve
  4. Set OLLAMA_ENABLED=true in backend/.env
"""
import json
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional

from ..config import settings


def _call_ollama(prompt: str) -> Optional[str]:
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    payload = json.dumps({
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }).encode("utf-8")

    try:
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "").strip()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        # Ollama not running / not reachable - caller falls back to free heuristics
        return None


def generate_question(role_target: str, asked_questions: List[str], turn_index: int) -> Optional[str]:
    asked = "\n".join(f"- {q}" for q in asked_questions) or "(none yet)"
    prompt = (
        f"You are a technical interviewer for a {role_target} role. "
        f"Questions already asked:\n{asked}\n\n"
        "Ask exactly one new, relevant interview question. Reply with only the question, "
        "no preamble."
    )
    result = _call_ollama(prompt)
    if result:
        return result.strip().strip('"')
    return None


def score_answer(question: str, answer: str) -> Optional[Dict[str, Any]]:
    prompt = (
        f"Interview question: {question}\n"
        f"Candidate answer: {answer}\n\n"
        "Score this answer from 0-10 and give 2-3 short bullet-point notes on strengths "
        "and improvements. Reply ONLY as JSON in this exact shape: "
        '{"score": <number>, "notes": ["...", "..."]}'
    )
    result = _call_ollama(prompt)
    if not result:
        return None
    try:
        cleaned = result.strip().strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        parsed = json.loads(cleaned)
        parsed["word_count"] = len(answer.split())
        return parsed
    except (json.JSONDecodeError, KeyError):
        return None
