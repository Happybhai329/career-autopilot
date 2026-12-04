"""
Role-Boundary & Industry-Aware Filtering Engine
Enforces strict exclusion of non-target domains (Sales, Business Development, BPO,
non-tech operations, non-tech trades) while preserving software, AI, data, product,
and business analysis roles across all industries including HealthTech & FitnessTech.
"""

import re

NON_TECH_INDUSTRIES = (
    "clothing", "apparel", "fashion", "garment", "textile", "bakery",
    "restaurant", "salon", "jewellery", "jewellers", "housekeeping",
)

CLEAR_TECH_TOKENS = (
    "software", "developer", "engineer", "full stack", "fullstack", "frontend",
    "backend", "react", "next.js", "nextjs", "python", "node", "java", "devops",
    "data scientist", "data analyst", "machine learning", "ai ", " ai", "genai",
    "llm", "qa ", "sdet", "ui/ux", "technical",
)

DISALLOWED_ROLE_KEYWORDS = (
    "business development", "business develop", "inside sales", "field sales", "sales executive",
    "pre-sales", "presales", "sales", "operation", "operations", "telecaller", "customer support",
    "customer care", "customer service", "customer success", "lead generation", "cold call",
    "marketing", "project coordinator", "management trainee", "business process", "call center",
    "account manager", "account executive", "relationship manager", "retail", "branch head",
    "loan", "credit", "treasury", "chartered accountant", "ca fresher", "mis executive",
    "back office", "data entry", "estimation engineer", "process engineer", "in process",
    "quality control", "rtl design", "vlsi", "phd", "professor", "faculty", "tutor",
    "mechanical", "civil", "electrical", "recruiter", "talent acquisition", "human resource",
    "audit", "tax", "accounting", "finance and accounting", "finance analyst", "finance intern",
    "finance trainee", "market research", "chemical engineer", "fashion", "tender",
    "chef", "cook", "food", "culinary", "kitchen", "hotel", "restaurant", "hospitality",
    "housekeeping", "housekeeper", "cleaner", "janitor", "security guard", "driver", "peon",
    "receptionist", "front desk", "front office", "crop protection", "agriculture", "agronomy",
    "pharmacist", "nurse", "medical officer", "lab technician", "physiotherapist",
    "store keeper", "warehouse", "merchandiser", "textile", "garment", "jewellery",
    "salon", "beautician", "campaign", "general trainer", "gym trainer", "personal trainer",
    "fitness trainer", "yoga instructor", "zumba", "pilates",
)

DISALLOWED_ABBREVIATIONS_RE = re.compile(r"\b(bde|bdm|bpo|hr|ca|seo|mis|ops)\b")


def is_disallowed_role(title: str, company: str = "") -> bool:
    """Return True when a posting falls outside target engineering/AI/analyst/product tracks."""
    t_lower = (title or "").lower()
    c_lower = (company or "").lower()

    if any(ind in c_lower for ind in NON_TECH_INDUSTRIES) and not any(
        tok in t_lower for tok in CLEAR_TECH_TOKENS
    ):
        return True

    if any(kw in t_lower for kw in DISALLOWED_ROLE_KEYWORDS):
        return True

    if DISALLOWED_ABBREVIATIONS_RE.search(t_lower):
        return True

    return False
