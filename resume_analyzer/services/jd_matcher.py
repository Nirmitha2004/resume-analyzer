"""
services/jd_matcher.py
-------------------------
Compares a resume's text against a pasted job description and computes
a match percentage using TF-IDF vectorization + cosine similarity
(scikit-learn). Also extracts important JD keywords that are missing
from the resume to give the user actionable feedback.
"""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from services.skill_extractor import get_all_known_skills, extract_skills

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "in", "on", "at", "to",
    "for", "of", "with", "by", "is", "are", "was", "were", "be", "been",
    "this", "that", "these", "those", "as", "from", "we", "you", "our",
    "your", "will", "have", "has", "had", "it", "its", "their", "they",
    "who", "which", "must", "should", "can", "able", "etc", "into",
    "such", "also", "any", "all", "more", "other", "than", "then",
}

_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z+#.]{1,}")


GENERIC_FILLER_WORDS = {
    "looking", "required", "plus", "strong", "skills", "experience",
    "years", "year", "ability", "work", "working", "team", "role",
    "candidate", "candidates", "knowledge", "understanding", "responsibilities",
    "requirements", "preferred", "minimum", "including", "etc", "using",
    "use", "new", "join", "join", "company", "client", "clients",
}


def calculate_match(resume_text, job_description):
    """
    Returns a dict with:
      - match_percentage: 0-100 cosine-similarity-based score
      - matched_keywords: important JD keywords found in the resume
      - missing_keywords: important JD keywords NOT found in the resume
    """
    if not resume_text or not job_description:
        return {
            "match_percentage": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
        }

    similarity_score = _tfidf_similarity(resume_text, job_description)

    jd_keywords = _extract_important_keywords(job_description)
    resume_lower = resume_text.lower()

    matched, missing = [], []
    seen_lower = set()
    for keyword in jd_keywords:
        key_lower = keyword.lower()
        if key_lower in seen_lower:
            continue
        seen_lower.add(key_lower)

        pattern = re.compile(rf"(?<![\w+#]){re.escape(keyword)}(?!\w)", re.IGNORECASE)
        if pattern.search(resume_lower):
            matched.append(keyword)
        else:
            missing.append(keyword)

    # Blend pure TF-IDF similarity with keyword coverage for a more
    # intuitive score that reacts clearly to missing/matched skills.
    keyword_coverage = (len(matched) / len(jd_keywords) * 100) if jd_keywords else similarity_score
    final_score = round((similarity_score * 0.5) + (keyword_coverage * 0.5), 2)
    final_score = max(0, min(100, final_score))

    return {
        "match_percentage": final_score,
        "matched_keywords": matched,
        "missing_keywords": missing,
    }


def _tfidf_similarity(resume_text, job_description):
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        tfidf_matrix = vectorizer.fit_transform([resume_text, job_description])
        score = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return round(float(score) * 100, 2)
    except ValueError:
        # Happens if vocabulary is empty after stopword removal
        return 0.0


def _extract_important_keywords(job_description, max_keywords=25):
    """
    Build a prioritized keyword list from the JD:
      1. Known technical/soft skills mentioned in the JD (highest priority,
         using their canonical dictionary spelling/casing).
      2. Frequent meaningful nouns/terms not in the skill dictionary.
    Generic filler words (e.g. "experience", "required") are excluded
    since they don't represent an actionable, addable keyword.
    """
    jd_skills = extract_skills(job_description)["all_skills"]
    jd_skills_lower = {s.lower() for s in jd_skills}

    # Frequency-based extraction for additional domain terms
    words = _WORD_RE.findall(job_description.lower())
    freq = {}
    for w in words:
        w = w.strip(".,;:()")
        if (
            not w
            or w in STOPWORDS
            or w in GENERIC_FILLER_WORDS
            or len(w) < 3
            or w in jd_skills_lower
        ):
            continue
        freq[w] = freq.get(w, 0) + 1

    sorted_terms = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    extra_terms = [term for term, _count in sorted_terms[:30]]

    keywords = list(dict.fromkeys(jd_skills + extra_terms))  # de-dupe, preserve order
    return keywords[:max_keywords]
