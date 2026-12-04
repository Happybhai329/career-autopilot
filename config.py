"""
Career Autopilot Configuration
Loads settings from environment variables (.env) with clean fallback defaults.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv(env_path: Path) -> None:
    """Minimal zero-dependency .env file loader."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_dotenv(BASE_DIR / ".env")


def _env_bool(key: str, default: bool = False) -> bool:
    val = os.getenv(key)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


# Paths
RESUME_DIR = Path(os.getenv("RESUME_DIR", str(BASE_DIR / "resumes")))
CURATED_MASTER_RESUME = RESUME_DIR / os.getenv("CURATED_MASTER_RESUME_NAME", "Master_Resume.pdf")
SESSION_DIR = BASE_DIR / ".browser_session"
OUTPUT_DIR = BASE_DIR / "outputs"
LOGS_DIR = BASE_DIR / "logs"

for folder in (SESSION_DIR, OUTPUT_DIR, LOGS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# Resume Mode:
# When False, ResumeMatcher dynamically picks company-matched or domain-tailored PDFs.
USE_CURATED_RESUME_ONLY = _env_bool("USE_CURATED_RESUME_ONLY", False)

_FIRST_NAME = os.getenv("CANDIDATE_FIRST_NAME", "Candidate")
_LAST_NAME = os.getenv("CANDIDATE_LAST_NAME", "User")

CANDIDATE_PROFILE = {
    "first_name": _FIRST_NAME,
    "last_name": _LAST_NAME,
    "full_name": f"{_FIRST_NAME} {_LAST_NAME}".strip(),
    "headline": os.getenv(
        "CANDIDATE_HEADLINE",
        "Full Stack & AI Engineer | React • Next.js • Node.js • Python | Generative AI & Document AI",
    ),
    "email": os.getenv("CANDIDATE_EMAIL", "candidate@example.com"),
    "phone": os.getenv("CANDIDATE_PHONE", "0000000000"),
    "phone_code": os.getenv("CANDIDATE_PHONE_CODE", "+91"),
    "city": os.getenv("CANDIDATE_CITY", "Bengaluru"),
    "state": os.getenv("CANDIDATE_STATE", "Karnataka"),
    "country": os.getenv("CANDIDATE_COUNTRY", "India"),
    "willing_to_relocate": True,
    "github": os.getenv("CANDIDATE_GITHUB", "https://github.com/yourusername"),
    "linkedin": os.getenv("CANDIDATE_LINKEDIN", "https://www.linkedin.com/in/your-profile"),
    "portfolio": os.getenv("CANDIDATE_PORTFOLIO", "https://github.com/yourusername"),
    "university": os.getenv("CANDIDATE_UNIVERSITY", "Your University"),
    "degree": os.getenv("CANDIDATE_DEGREE", "B.Tech Computer Science & Engineering"),
    "graduation_year": os.getenv("CANDIDATE_GRADUATION_YEAR", "2025"),
    "cgpa": os.getenv("CANDIDATE_CGPA", "7.0"),
    "answers": {
        "years_experience": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_fullstack": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_python": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_react": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_javascript": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_node": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_java": os.getenv("YEARS_EXPERIENCE", "1"),
        "years_ai": os.getenv("YEARS_EXPERIENCE", "1"),
        "current_ctc": os.getenv("CURRENT_CTC", "3.0 LPA"),
        "current_ctc_numeric": os.getenv("CURRENT_CTC_NUMERIC", "300000"),
        "expected_ctc": os.getenv("EXPECTED_CTC", "6.0 LPA"),
        "expected_ctc_numeric": os.getenv("EXPECTED_CTC_NUMERIC", "600000"),
        "notice_period": os.getenv("NOTICE_PERIOD_DAYS", "0"),
        "immediate_joiner": "Yes",
        "authorized_to_work": "Yes",
        "require_sponsorship": "No",
        "willing_to_relocate": "Yes",
        "highest_education": "Bachelor's Degree",
        "gpa": os.getenv("CANDIDATE_CGPA", "7.0"),
        "degree": os.getenv("CANDIDATE_DEGREE", "B.Tech Computer Science & Engineering"),
    },
}

OUTREACH_TEMPLATES = [
    (
        "Hi {first_name},\n"
        "I noticed your work at {company} and would love to connect. I am a Full Stack & AI Engineer "
        "building scalable production web systems and GenAI applications. Looking forward to staying in touch!"
    ),
    (
        "Hi {first_name},\n"
        "I came across your profile while exploring engineering initiatives at {company}. "
        "Passionate about full-stack architecture (React, Next.js, Node.js, Python) and applied AI, "
        "I would value connecting with you."
    ),
    (
        "Hello {first_name},\n"
        "Hope you are having a great week! I follow {company}'s work closely and would love to connect "
        "and keep up with opportunities in your engineering organization."
    ),
]

SAFETY_SETTINGS = {
    "headless": _env_bool("HEADLESS", False),
    "max_connections_per_day": int(os.getenv("MAX_CONNECTIONS_PER_DAY", "25")),
    "max_applications_per_day": int(os.getenv("MAX_APPLICATIONS_PER_DAY", "30")),
    "max_profiles_scraped_per_run": 50,
    "min_delay": float(os.getenv("MIN_DELAY_SEC", "3.5")),
    "max_delay": float(os.getenv("MAX_DELAY_SEC", "7.5")),
    "page_load_wait": 5.0,
    "typing_delay_range": (0.05, 0.12),
}

JOB_SEARCH_SETTINGS = {
    "keywords": [
        "Full Stack Developer", "Software Engineer", "SDE-1", "Web Developer",
        "React Developer", "Frontend Developer", "Next.js Developer",
        "Backend Developer", "Node.js Developer", "NestJS Developer",
        "AI Engineer", "AI/ML Engineer", "GenAI Engineer", "LLM Engineer",
        "Prompt Engineer", "Machine Learning Engineer", "Python AI Developer",
        "Business Analyst", "Technical Business Analyst", "IT Business Analyst",
        "Systems Analyst", "Data Analyst",
        "Product Manager", "Associate Product Manager", "Technical Product Manager", "Product Analyst",
    ],
    "locations": ["India", "Remote", "Bengaluru", "Gurugram", "Noida", "Delhi", "Hyderabad", "Pune"],
    "experience_levels": ["Entry level", "Associate", "Internship"],
    "easy_apply_only": True,
    "date_posted": "r604800",
}

RECRUITER_SEARCH_SETTINGS = {
    "target_titles": [
        "Technical Recruiter", "Talent Acquisition Specialist",
        "IT Recruiter", "Engineering Manager", "Tech Hiring",
    ],
    "target_locations": ["India", "Bengaluru", "Delhi NCR", "Hyderabad", "Pune"],
    "target_industries": ["Software Development", "Information Technology", "Internet"],
}
