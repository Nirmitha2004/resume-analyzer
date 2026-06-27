"""
services/ats_scorer.py
-------------------------
Calculates an ATS (Applicant Tracking System) compatibility score for a
resume on a 0-100 scale, along with structured strengths, weaknesses,
and section-detection feedback.

The score is a weighted composite of four sub-scores:
  - Skills score        (35%): breadth of recognized technical/soft skills
  - Content score        (25%): resume length, action verbs, quantified results
  - Formatting score      (25%): presence of standard ATS-friendly sections
  - Contact/Structure     (15%): contact info, email, phone, links present
"""

import re

from services.skill_extractor import extract_skills

STANDARD_SECTIONS = {
    "summary": [r"summary", r"objective", r"profile"],
    "experience": [r"experience", r"employment history", r"work history"],
    "education": [r"education", r"academic background"],
    "skills": [r"skills", r"technical skills", r"core competencies"],
    "projects": [r"projects"],
    "certifications": [r"certifications", r"certificates", r"licenses"],
}

ACTION_VERBS = [
    "led", "built", "designed", "developed", "implemented", "managed",
    "created", "improved", "increased", "reduced", "optimized", "launched",
    "achieved", "delivered", "architected", "automated", "streamlined",
    "collaborated", "spearheaded", "mentored", "analyzed", "engineered",
]

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")
LINKEDIN_PATTERN = re.compile(r"linkedin\.com/\S+", re.IGNORECASE)
GITHUB_PATTERN = re.compile(r"github\.com/\S+", re.IGNORECASE)


def analyze_resume(resume_text):
    """
    Run full ATS analysis on extracted resume text.
    Returns a dict with: ats_score, formatting_score, skills_score,
    content_score, strengths, weaknesses, missing_skills,
    detected_skills, word_count, section_summary.
    """
    word_count = len(resume_text.split())

    skills_result = extract_skills(resume_text)
    detected_skills = skills_result["all_skills"]

    section_summary = _detect_sections(resume_text)
    contact_info = _detect_contact_info(resume_text)

    skills_score = _score_skills(detected_skills)
    formatting_score = _score_formatting(section_summary, contact_info)
    content_score = _score_content(resume_text, word_count)

    # Weighted composite -> 0-100
    ats_score = round(
        (skills_score * 0.35) +
        (content_score * 0.25) +
        (formatting_score * 0.25) +
        (contact_info["score"] * 0.15),
        2,
    )
    ats_score = max(0, min(100, ats_score))

    strengths, weaknesses = _build_feedback(
        detected_skills, section_summary, contact_info,
        word_count, resume_text, skills_score, content_score, formatting_score,
    )

    missing_skills = _suggest_missing_skills(detected_skills, skills_result["by_category"])

    return {
        "ats_score": ats_score,
        "formatting_score": round(formatting_score, 2),
        "skills_score": round(skills_score, 2),
        "content_score": round(content_score, 2),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_skills": missing_skills,
        "detected_skills": detected_skills,
        "detected_skills_by_category": skills_result["by_category"],
        "word_count": word_count,
        "section_summary": section_summary,
        "contact_info": contact_info,
    }


def _detect_sections(text):
    lower_text = text.lower()
    detected = {}
    for section, patterns in STANDARD_SECTIONS.items():
        found = any(re.search(p, lower_text) for p in patterns)
        detected[section] = found
    return detected


def _detect_contact_info(text):
    has_email = bool(EMAIL_PATTERN.search(text))
    has_phone = bool(PHONE_PATTERN.search(text))
    has_linkedin = bool(LINKEDIN_PATTERN.search(text))
    has_github = bool(GITHUB_PATTERN.search(text))

    points = sum([has_email * 40, has_phone * 30, has_linkedin * 20, has_github * 10])
    return {
        "has_email": has_email,
        "has_phone": has_phone,
        "has_linkedin": has_linkedin,
        "has_github": has_github,
        "score": points,
    }


def _score_skills(detected_skills):
    """Score scales up to 100 at ~18 recognized skills (diminishing returns)."""
    count = len(detected_skills)
    score = min(100, (count / 18) * 100)
    return score


def _score_formatting(section_summary, contact_info):
    total_sections = len(STANDARD_SECTIONS)
    found_sections = sum(1 for v in section_summary.values() if v)
    section_score = (found_sections / total_sections) * 100
    return section_score


def _score_content(text, word_count):
    # Ideal resume length: 300-800 words
    if word_count < 150:
        length_score = (word_count / 150) * 60
    elif word_count <= 800:
        length_score = 100
    else:
        # Penalize overly long resumes mildly
        excess = word_count - 800
        length_score = max(60, 100 - (excess / 50))

    lower_text = text.lower()
    verbs_found = sum(1 for v in ACTION_VERBS if re.search(rf"\b{v}\b", lower_text))
    verb_score = min(100, (verbs_found / 8) * 100)

    has_numbers = bool(re.search(r"\b\d+%|\$\d+|\b\d{2,}\b", text))
    quant_score = 100 if has_numbers else 40

    return (length_score * 0.4) + (verb_score * 0.35) + (quant_score * 0.25)


def _build_feedback(detected_skills, section_summary, contact_info,
                     word_count, text, skills_score, content_score, formatting_score):
    strengths = []
    weaknesses = []

    # Skills feedback
    if len(detected_skills) >= 10:
        strengths.append(f"Strong technical skill coverage — {len(detected_skills)} relevant skills detected.")
    elif len(detected_skills) >= 5:
        strengths.append(f"Decent skill coverage — {len(detected_skills)} relevant skills detected.")
    else:
        weaknesses.append("Very few recognizable skills found. Add a dedicated Skills section with specific technologies.")

    # Section feedback
    missing_sections = [s for s, found in section_summary.items() if not found]
    if not missing_sections:
        strengths.append("All standard resume sections are present (Summary, Experience, Education, Skills).")
    else:
        readable = ", ".join(s.replace("_", " ").title() for s in missing_sections)
        weaknesses.append(f"Missing standard section(s): {readable}. ATS systems look for these explicit headers.")

    # Contact info feedback
    if contact_info["has_email"] and contact_info["has_phone"]:
        strengths.append("Contact information (email and phone) is clearly present.")
    else:
        missing_contact = []
        if not contact_info["has_email"]:
            missing_contact.append("email address")
        if not contact_info["has_phone"]:
            missing_contact.append("phone number")
        weaknesses.append(f"Missing {', '.join(missing_contact)} — ATS and recruiters need this to contact you.")

    if contact_info["has_linkedin"]:
        strengths.append("LinkedIn profile link found — good for recruiter outreach.")
    else:
        weaknesses.append("No LinkedIn profile link detected. Consider adding one.")

    # Content feedback
    if word_count < 150:
        weaknesses.append("Resume content is too short. Add more detail about your experience and achievements.")
    elif word_count > 1000:
        weaknesses.append("Resume is quite long. Consider trimming to focus on the most relevant achievements.")
    else:
        strengths.append("Resume length is within the ideal range for ATS parsing.")

    has_numbers = bool(re.search(r"\b\d+%|\$\d+|\b\d{2,}\b", text))
    if has_numbers:
        strengths.append("Achievements include quantifiable metrics (numbers/percentages), which strengthens impact.")
    else:
        weaknesses.append("No quantified achievements found. Try adding metrics, e.g. 'increased efficiency by 30%'.")

    return strengths, weaknesses


def _suggest_missing_skills(detected_skills, by_category=None, limit=8):
    """
    Suggest missing skills, prioritizing categories where the resume
    already shows some presence (so suggestions stay relevant to the
    candidate's apparent track, e.g. don't suggest soft skills to a
    resume that's purely technical and already light on those) while
    still ensuring variety across categories with zero coverage.
    """
    from services.skill_extractor import SKILLS_DB

    detected_set = {s.lower() for s in detected_skills}
    by_category = by_category or {}

    # Rank categories by how many skills were already detected there —
    # weakest-but-present categories get priority for recommendations,
    # since that's where a few more additions move the needle most.
    category_counts = {
        cat: len(by_category.get(cat, [])) for cat in SKILLS_DB.keys()
    }
    # Categories with at least 1 detected skill, sorted ascending (weakest first)
    active_categories = sorted(
        [c for c, count in category_counts.items() if count > 0],
        key=lambda c: category_counts[c],
    )
    # Then categories with zero presence, in dictionary order
    inactive_categories = [c for c in SKILLS_DB.keys() if category_counts[c] == 0]

    ordered_categories = active_categories + inactive_categories

    suggestions = []
    for category in ordered_categories:
        for skill in SKILLS_DB.get(category, []):
            if skill.lower() not in detected_set and skill not in suggestions:
                suggestions.append(skill)
            if len(suggestions) >= limit:
                return suggestions
    return suggestions
