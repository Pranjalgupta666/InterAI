"""
Free, local, template-based interview question generation and answer scoring.

No external API calls, no paid services. Questions are picked from a curated bank
based on the target role and how far into the interview the candidate is; answers
are scored with simple, explainable heuristics (length, keyword coverage, filler
words). If OLLAMA_ENABLED=true in .env and a local Ollama server is running, the
llm_client module is used instead for richer, generated questions/feedback -
Ollama is free and open-source and runs entirely on your own machine.
"""
import random
import re
from typing import List, Dict, Any, Optional

from ..config import settings
from . import llm_client

GENERIC_QUESTIONS = [
    "Tell me about yourself and your background.",
    "Walk me through a project you're most proud of.",
    "Describe a time you faced a difficult bug or problem. How did you solve it?",
    "How do you prioritize tasks when working under a deadline?",
    "Tell me about a time you disagreed with a teammate. How did you handle it?",
    "Where do you see yourself in the next few years?",
    "What's a weakness you're actively working on?",
    "Why do you want to work in this role?",
]

ROLE_QUESTION_BANK: Dict[str, List[str]] = {
    "backend developer": [
        "Explain the difference between SQL and NoSQL databases, and when you'd choose each.",
        "How would you design a rate limiter for a public API?",
        "What's the difference between authentication and authorization?",
        "Explain how a JWT-based auth flow works end to end.",
        "How do you handle database migrations in a production system?",
        "What's an N+1 query problem and how do you avoid it?",
    ],
    "frontend developer": [
        "Explain the virtual DOM and why it helps performance.",
        "How do you manage state in a large React application?",
        "What's the difference between server-side rendering and client-side rendering?",
        "How would you improve the load time of a slow web page?",
        "Explain how CSS specificity works.",
    ],
    "full stack developer": [
        "Walk me through how a request flows from browser to database and back.",
        "How do you decide what logic belongs on the client vs the server?",
        "Explain how you'd design a REST API for a to-do app.",
        "How do you handle authentication across frontend and backend?",
    ],
    "data scientist": [
        "Explain the bias-variance tradeoff.",
        "How would you handle a dataset with a lot of missing values?",
        "What's the difference between precision and recall, and when does each matter more?",
        "Walk me through how you'd validate a machine learning model.",
    ],
    "ai/ml engineer": [
        "Explain how gradient descent works.",
        "What's overfitting, and what are some ways to prevent it?",
        "How would you deploy a trained model into production?",
        "Explain the difference between supervised and unsupervised learning.",
    ],
}


def _normalize_role(role_target: str) -> str:
    return (role_target or "").strip().lower()


def get_question_bank_for_role(role_target: str) -> List[str]:
    role = _normalize_role(role_target)
    for key, questions in ROLE_QUESTION_BANK.items():
        if key in role or role in key:
            return questions
    return []


def generate_next_question(
    role_target: str, asked_questions: List[str], turn_index: int
) -> str:
    """Pick the next interview question, avoiding repeats."""
    if settings.OLLAMA_ENABLED:
        q = llm_client.generate_question(role_target, asked_questions, turn_index)
        if q:
            return q

    if turn_index == 0:
        return "Tell me about yourself and your background."

    pool = get_question_bank_for_role(role_target) + GENERIC_QUESTIONS
    remaining = [q for q in pool if q not in asked_questions]
    if not remaining:
        remaining = pool
    return random.choice(remaining)


FILLER_WORDS = {"um", "uh", "like", "you know", "basically", "actually", "sort of", "kind of"}


def score_answer(question: str, answer: str) -> Dict[str, Any]:
    """Free, local heuristic scoring of an interview answer.

    Uses simple, explainable signals rather than any paid LLM call:
      - length / substance
      - filler word usage
      - keyword overlap with the question
      - use of concrete examples ("for example", numbers, etc.)
    """
    if settings.OLLAMA_ENABLED:
        result = llm_client.score_answer(question, answer)
        if result:
            return result

    text = answer.strip()
    word_count = len(text.split())

    score = 5.0  # out of 10, baseline

    # Length / substance
    if word_count < 15:
        score -= 2
        length_note = "Answer is quite short - try adding more detail and a concrete example."
    elif word_count > 250:
        score -= 0.5
        length_note = "Answer is long - consider being more concise and structured."
    else:
        score += 1
        length_note = "Good level of detail."

    # Filler words
    lower = text.lower()
    filler_hits = sum(lower.count(f) for f in FILLER_WORDS)
    if filler_hits > 3:
        score -= 1
        filler_note = f"Contains {filler_hits} filler words/phrases - try to reduce these."
    else:
        filler_note = "Minimal filler words - good clarity."

    # Keyword overlap with the question (very rough relevance check)
    q_keywords = set(re.findall(r"[a-zA-Z]{4,}", question.lower()))
    a_keywords = set(re.findall(r"[a-zA-Z]{4,}", lower))
    overlap = q_keywords & a_keywords
    if len(overlap) >= 2:
        score += 1
        relevance_note = "Answer stays on-topic and addresses the question directly."
    else:
        relevance_note = "Answer could tie back to the question more directly."

    # Concrete examples
    has_example = any(
        phrase in lower for phrase in ["for example", "for instance", "e.g.", "specifically", "in one project"]
    )
    if has_example:
        score += 1
        example_note = "Nice use of a concrete example."
    else:
        example_note = "Consider adding a specific example to strengthen the answer."

    score = max(0.0, min(10.0, round(score, 1)))

    return {
        "score": score,
        "word_count": word_count,
        "notes": [length_note, filler_note, relevance_note, example_note],
    }


def summarize_interview(transcript: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate per-turn scores into a final interview score + summary."""
    scores = [t["feedback"]["score"] for t in transcript if t.get("feedback")]
    final_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    strengths, improvements = [], []
    for t in transcript:
        fb = t.get("feedback") or {}
        for note in fb.get("notes", []):
            if any(w in note.lower() for w in ["good", "nice", "minimal", "on-topic"]):
                strengths.append(note)
            elif any(w in note.lower() for w in ["short", "consider", "try", "could"]):
                improvements.append(note)

    return {
        "final_score": final_score,
        "questions_answered": len(transcript),
        "strengths": list(dict.fromkeys(strengths))[:5],
        "areas_to_improve": list(dict.fromkeys(improvements))[:5],
    }
