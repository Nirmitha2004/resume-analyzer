"""
services/skill_extractor.py
------------------------------
Identifies technical and soft skills present in resume text using a
curated skills dictionary with word-boundary-safe regex matching
(handles multi-word skills like "Machine Learning" and symbol-bearing
skills like "C++" / "C#" correctly).
"""

import re

# Master skill dictionary, grouped by category. This doubles as the
# fallback/offline source of truth if the `skills` DB table is empty,
# and is also used directly for fast in-memory matching.
SKILLS_DB = {
    "Programming Language": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go",
        "Rust", "PHP", "Ruby", "Swift", "Kotlin", "R", "SQL", "Scala", "C",
    ],
    "Framework": [
        "Flask", "Django", "FastAPI", "React", "Angular", "Vue.js",
        "Node.js", "Express.js", "Spring Boot", "Laravel", "Next.js",
        "Bootstrap", "Tailwind CSS", "jQuery", ".NET",
    ],
    "Database": [
        "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Redis", "Oracle",
        "Cassandra", "DynamoDB", "MariaDB", "Firebase",
    ],
    "Cloud/DevOps": [
        "AWS", "Azure", "Google Cloud Platform", "GCP", "Docker",
        "Kubernetes", "Jenkins", "CI/CD", "Terraform", "Ansible", "Git",
        "GitHub", "GitLab", "Linux", "Nginx", "Apache",
    ],
    "Data Science/AI": [
        "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
        "NLP", "Natural Language Processing", "Pandas", "NumPy",
        "Scikit-learn", "Data Analysis", "Data Visualization", "Tableau",
        "Power BI", "Keras", "OpenCV", "Computer Vision",
    ],
    "Tool": [
        "Jira", "Postman", "VS Code", "Figma", "Excel", "Confluence",
        "Slack", "Trello",
    ],
    "Soft Skill": [
        "Communication", "Leadership", "Teamwork", "Problem Solving",
        "Time Management", "Project Management", "Agile", "Scrum",
        "Critical Thinking", "Adaptability", "Collaboration",
    ],
}

# Flatten into a single lookup list: (skill_name, category)
_ALL_SKILLS = [
    (skill, category)
    for category, skills in SKILLS_DB.items()
    for skill in skills
]


def _build_pattern(skill_name):
    """
    Build a case-insensitive regex pattern for a skill name that:
    - Matches whole words/phrases only (no partial matches like
      'Java' inside 'JavaScript').
    - Handles special regex characters in skill names like C++, C#.

    Standard \\b word boundaries don't work for skills ending in symbols
    (e.g. "C++", "C#") since \\b requires a \\w character on one side.
    Instead we use a custom boundary: the character immediately before
    must not be alphanumeric/+/#, and the character immediately after
    must not be a word character. Trailing sentence punctuation like
    '.', ',' is always allowed to follow a match.
    """
    escaped = re.escape(skill_name)
    leading_char = skill_name[0]
    trailing_char = skill_name[-1]

    left_boundary = r"(?<![\w+#])" if leading_char.isalnum() else r"(?<!\w)"

    if trailing_char.isalnum():
        right_boundary = r"(?![\w+#])"
    else:
        right_boundary = r"(?!\w)"

    return re.compile(rf"{left_boundary}{escaped}{right_boundary}", re.IGNORECASE)


_COMPILED_PATTERNS = [
    (skill, category, _build_pattern(skill)) for skill, category in _ALL_SKILLS
]


def extract_skills(resume_text):
    """
    Scan resume text for known skills.
    Returns a dict: {category: [skill_names...]} and a flat list of all
    detected skill names, deduplicated and case-normalized to the
    dictionary's canonical spelling.
    """
    if not resume_text:
        return {"by_category": {}, "all_skills": []}

    detected_by_category = {}
    all_detected = set()

    for skill_name, category, pattern in _COMPILED_PATTERNS:
        if pattern.search(resume_text):
            all_detected.add(skill_name)
            detected_by_category.setdefault(category, [])
            if skill_name not in detected_by_category[category]:
                detected_by_category[category].append(skill_name)

    return {
        "by_category": detected_by_category,
        "all_skills": sorted(all_detected),
    }


def get_all_known_skills():
    """Return the flat list of every skill name in the dictionary."""
    return [skill for skill, _category in _ALL_SKILLS]


def recommend_missing_skills(detected_skills, target_category=None, limit=10):
    """
    Suggest high-value skills the resume is missing, optionally scoped
    to a specific category (useful for role-targeted recommendations).
    Skills are returned in dictionary order, which roughly reflects
    market relevance/popularity within each category.
    """
    detected_set = {s.lower() for s in detected_skills}
    suggestions = []

    categories = [target_category] if target_category else SKILLS_DB.keys()
    for category in categories:
        for skill in SKILLS_DB.get(category, []):
            if skill.lower() not in detected_set:
                suggestions.append(skill)
            if len(suggestions) >= limit:
                return suggestions
    return suggestions
