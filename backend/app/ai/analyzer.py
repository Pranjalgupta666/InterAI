"""
Free resume analyzer: compares resume text against a job description using
TF-IDF + cosine similarity (scikit-learn, runs 100% locally, no API calls),
plus simple keyword-gap detection. No paid services involved.
"""
import re
from typing import Dict, Any, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

STOPWORDS = {
    "the", "and", "for", "with", "you", "your", "our", "are", "will", "have",
    "this", "that", "from", "who", "who's", "a", "an", "of", "to", "in", "on",
    "as", "is", "be", "or", "we", "at", "by", "it", "their", "they", "job",
    "role", "team", "work", "experience", "years", "year", "including",
}


def _extract_keywords(text: str, top_n: int = 25) -> List[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z+.#-]{1,}", text.lower())
    freq: Dict[str, int] = {}
    for w in words:
        if w in STOPWORDS or len(w) < 3:
            continue
        freq[w] = freq.get(w, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)
    return [w for w, _ in ranked[:top_n]]


def analyze_resume(resume_text: str, job_description: str) -> Dict[str, Any]:
    resume_text = resume_text or ""
    job_description = job_description or ""

    # --- Similarity score via TF-IDF + cosine similarity (free, local) ---
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix = vectorizer.fit_transform([resume_text, job_description])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    except ValueError:
        similarity = 0.0

    ats_score = round(float(similarity) * 100, 1)  # 0-100 scale

    # --- Keyword gap analysis ---
    jd_keywords = set(_extract_keywords(job_description))
    resume_keywords = set(_extract_keywords(resume_text, top_n=100))

    missing_keywords = sorted(jd_keywords - resume_keywords)
    matched_keywords = sorted(jd_keywords & resume_keywords)

    # --- Basic resume hygiene checks ---
    warnings = []
    word_count = len(resume_text.split())
    if word_count < 150:
        warnings.append("Resume looks short - consider adding more detail on projects and impact.")
    if word_count > 1200:
        warnings.append("Resume looks long - consider trimming to 1-2 pages worth of content.")
    if not re.search(r"\b\d+%|\b\d+x\b|\$\d+", resume_text):
        warnings.append("Consider adding quantifiable results (%, numbers, metrics) to your bullet points.")
    if "@" not in resume_text:
        warnings.append("No email address detected in the resume text.")

    return {
        "ats_score": ats_score,
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords[:20],
        "warnings": warnings,
        "word_count": word_count,
    }
