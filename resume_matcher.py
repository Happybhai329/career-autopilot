"""
Resume Matcher Module
Dynamically matches and selects role- or company-tailored resumes from RESUME_DIR.
When USE_CURATED_RESUME_ONLY is True, selects CURATED_MASTER_RESUME exclusively.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from config import CURATED_MASTER_RESUME, USE_CURATED_RESUME_ONLY, RESUME_DIR

DEFAULT_FALLBACKS = [
    "Master_Resume.pdf",
    "Curated_Master_Resume.pdf",
    "Resume.pdf",
    "ATS_One_Page_Resume.pdf",
]

DOMAIN_KEYWORDS = {
    "ai_ml": [
        "ai", "ml", "machine learning", "deep learning", "nlp", "llm", "genai",
        "generative ai", "artificial intelligence", "data science", "prompt", "evaluator"
    ],
    "full_stack": [
        "full stack", "fullstack", "full-stack", "mern", "sde", "software engineer",
        "software developer", "web developer", "node", "express", "nestjs"
    ],
    "backend_java": [
        "java", "spring", "springboot", "backend", "microservices"
    ],
    "frontend": [
        "frontend", "front end", "react", "next.js", "nextjs", "typescript", "javascript", "tailwind"
    ],
    "business_analyst": [
        "business analyst", "systems analyst", "technical business analyst", "data analyst", "pmo"
    ],
    "product_management": [
        "product manager", "associate product manager", "apm", "product owner", "product analyst"
    ],
    "operations_management": [
        "project coordinator", "management trainee", "operations", "delivery coordinator"
    ],
}


class ResumeMatcher:
    def __init__(self, resume_dir: Optional[str] = None):
        self.resume_dir = Path(resume_dir) if resume_dir else RESUME_DIR
        self.resumes: List[Path] = []
        self.refresh_resumes()

    def refresh_resumes(self):
        """Scan and index all valid role PDF resumes in the target directory."""
        if not self.resume_dir.exists():
            print(f"[WARN] Resume directory '{self.resume_dir}' not found!")
            self.resumes = []
            return

        all_pdfs = sorted(self.resume_dir.glob("*.pdf"))
        excluded_doc_markers = [
            "cover_letter", "cover letter", " cover.", "-jd", "case-study", "case study",
            "sales_manager", "business_development", "operations_associate",
            "customer_success", "it_recruiter", "lead_sourcing", "management_trainee",
            "techinical support", "technical_support",
        ]
        self.resumes = [
            f for f in all_pdfs
            if not any(m in f.name.lower() for m in excluded_doc_markers)
        ]

    def _find_by_tokens(self, *token_groups: Tuple[str, ...]) -> Optional[Path]:
        """Return the first indexed resume whose stem contains all tokens in any token group."""
        for tokens in token_groups:
            for resume in self.resumes:
                stem_norm = re.sub(r"[^a-z0-9]+", " ", resume.stem.lower())
                if all(re.search(rf"\b{re.escape(tok)}\b", stem_norm) for tok in tokens):
                    return resume
        return None

    def match_resume(
        self,
        job_title: str,
        company_name: str = "",
        job_description: str = "",
    ) -> Tuple[Path, str]:
        """
        Determines the optimal resume path for a given job from RESUME_DIR.
        If USE_CURATED_RESUME_ONLY is True, returns CURATED_MASTER_RESUME.
        Otherwise matches company-specific (when role-compatible), track-tailored,
        or domain-scored resumes.
        """
        if USE_CURATED_RESUME_ONLY and CURATED_MASTER_RESUME.exists():
            return CURATED_MASTER_RESUME, "Curated Master Resume (Exclusive Mode)"

        if not self.resumes:
            self.refresh_resumes()
            if not self.resumes:
                if CURATED_MASTER_RESUME.exists():
                    return CURATED_MASTER_RESUME, "Curated Master Resume"
                raise FileNotFoundError(f"No PDF resumes found in {self.resume_dir}")

        job_title_clean = (job_title or "").lower()
        company_raw = (company_name or "").lower()
        company_tokens = [
            t for t in re.findall(r"[a-z0-9]+", company_raw)
            if t not in {
                "pvt", "ltd", "private", "limited", "inc", "corp",
                "technologies", "technology", "solutions", "services",
                "india", "systems", "software", "labs", "global", "group", "ai",
            } and len(t) >= 3
        ]
        company_clean = re.sub(r"[^a-zA-Z0-9]", "", company_raw)
        desc_clean = (job_description or "").lower()
        combined_text = f"{job_title_clean} {desc_clean}"

        # Role track detection to ensure any company-specific match aligns with the role
        is_ba = any(kw in job_title_clean for kw in [
            "business analyst", "systems analyst", "system analyst", "product analyst",
            "solution analyst", "solutions analyst", "functional analyst", "techno-functional", "ba ",
        ])
        is_data = any(kw in job_title_clean for kw in [
            "data analyst", "data analytics", "business analytics", "reporting analyst",
            "bi analyst", "research analyst", "data engineer",
        ])
        is_pm = any(kw in job_title_clean for kw in [
            "product manager", "associate product manager", "apm",
            "technical product manager", "technical project manager", "product owner", "head of product",
        ])
        is_llm_eval = any(kw in job_title_clean for kw in [
            "llm", "evaluator", "annotator", "annotation", "ai trainer",
            "prompt engineer", "ai quality", "localization",
        ])
        is_ai_ml = any(kw in job_title_clean for kw in [
            "ai engineer", "ai/ml", "machine learning", "deep learning", "nlp",
            "natural language processing", "genai", "generative ai", "artificial intelligence",
            "data scientist", "ai developer", "product engineer", "ai automation",
        ])
        is_nextjs = any(kw in job_title_clean for kw in ["next.js", "nextjs"])
        is_frontend = any(kw in job_title_clean for kw in ["react", "frontend", "front-end", "ui developer", "ui/ux", "web developer"])
        is_node = any(kw in job_title_clean for kw in ["node.js", "nodejs", "node js", "nestjs", "nest.js", "mern"])
        is_java = any(kw in job_title_clean for kw in ["java ", "java/", "spring"])
        is_backend = any(kw in job_title_clean for kw in ["backend", "back-end", "api engineer"])
        is_fullstack = any(kw in job_title_clean for kw in [
            "full stack", "fullstack", "full-stack", "software engineer", "sde",
            "software developer", "programmer", "developer", "computer science engineer",
        ])

        # Level 1: Direct Company Specific Match (exact word tokens & role sanity check)
        if company_tokens or (company_clean and len(company_clean) >= 5):
            for resume in self.resumes:
                r_lower = resume.stem.lower()
                r_tokens = set(re.findall(r"[a-z0-9]+", r_lower))
                token_hit = company_tokens and all(t in r_tokens for t in company_tokens[:2])
                exact_multi = len(company_tokens) >= 2 and " ".join(company_tokens[:2]) in r_lower.replace("_", " ")
                if token_hit or exact_multi:
                    r_is_ba = "analyst" in r_lower or "business" in r_lower
                    r_is_eng = any(k in r_lower for k in ["engineer", "developer", "sde", "full_stack", "frontend", "ai", "ml"])
                    if (is_frontend or is_fullstack or is_ai_ml) and r_is_ba and not r_is_eng and not (is_ba or is_data):
                        continue
                    if is_ba and r_is_eng and not r_is_ba:
                        continue
                    return resume, f"Direct company match for '{company_name}'"

        # Level 2: Dynamic Career Track Resolution
        if is_pm:
            if "intern" in job_title_clean:
                res = self._find_by_tokens(("product", "intern"), ("product", "management", "intern"))
                if res:
                    return res, "Track Resume: Product Management Intern"
            res = self._find_by_tokens(("associate", "product", "manager"), ("product", "manager"), ("apm",))
            if res:
                return res, "Track Resume: Product Management"

        if is_data and not is_ba:
            res = self._find_by_tokens(("data", "analyst"), ("data", "analytics"), ("data", "engineer"))
            if res:
                return res, "Track Resume: Data Analytics"

        if is_ba:
            if "ai" in job_title_clean or "solution" in job_title_clean:
                res = self._find_by_tokens(("ai", "business", "analyst"), ("solutions", "analyst"))
                if res:
                    return res, "Track Resume: AI / Solutions Business Analyst"
            if "technical" in job_title_clean or "it " in job_title_clean or "system" in job_title_clean:
                res = self._find_by_tokens(("technical", "business", "analyst"), ("system", "analyst"), ("systems", "analyst"))
                if res:
                    return res, "Track Resume: Technical / Systems Business Analyst"
            if "intern" in job_title_clean:
                res = self._find_by_tokens(("business", "analyst", "intern"))
                if res:
                    return res, "Track Resume: Business Analyst Intern"
            res = self._find_by_tokens(("business", "analyst"))
            if res:
                return res, "Track Resume: Business Analyst"

        if is_llm_eval or "prompt" in job_title_clean or "genai" in job_title_clean or "generative ai" in job_title_clean:
            if "prompt" in job_title_clean or "genai" in job_title_clean or "generative ai" in job_title_clean:
                res = self._find_by_tokens(("prompt", "engineer"), ("genai",), ("llm",))
                if res:
                    return res, "Track Resume: GenAI & Prompt Engineering"
            if "evaluat" in job_title_clean or "annotat" in job_title_clean or "trainer" in job_title_clean:
                res = self._find_by_tokens(("llm", "evaluation"), ("ai", "evaluation"), ("evaluator",))
                if res:
                    return res, "Track Resume: AI & LLM Evaluation"
            res = self._find_by_tokens(("llm",), ("genai",), ("ai", "ml"))
            if res:
                return res, "Track Resume: LLM / GenAI Systems"

        if is_ai_ml:
            if "product engineer" in job_title_clean:
                res = self._find_by_tokens(("ai", "product", "engineer"))
                if res:
                    return res, "Track Resume: AI Product Engineer"
            if "agent" in job_title_clean or "full stack" in job_title_clean or "fullstack" in job_title_clean:
                res = self._find_by_tokens(("agentic",), ("ai", "full", "stack"))
                if res:
                    return res, "Track Resume: Full Stack Agentic AI"
            res = self._find_by_tokens(("applied", "ai"), ("ai", "ml"), ("machine", "learning"), ("ai", "engineer"))
            if res:
                return res, "Track Resume: Applied AI / ML Engineering"

        if is_nextjs:
            res = self._find_by_tokens(("nextjs",), ("next", "js"), ("front", "end"), ("frontend",))
            if res:
                return res, "Track Resume: Next.js & React Development"

        if is_frontend and not is_fullstack:
            if "web developer" in job_title_clean:
                res = self._find_by_tokens(("web", "developer"), ("frontend",))
                if res:
                    return res, "Track Resume: Web Development"
            res = self._find_by_tokens(("frontend",), ("front", "end"), ("react",))
            if res:
                return res, "Track Resume: Frontend & React Development"

        if is_node and not is_frontend:
            res = self._find_by_tokens(("node",), ("nestjs",), ("backend",))
            if res:
                return res, "Track Resume: Node.js Backend Engineering"
        if is_java:
            res = self._find_by_tokens(("java", "backend"), ("java",))
            if res:
                return res, "Track Resume: Java Software Engineering"
        if is_backend and not is_fullstack:
            res = self._find_by_tokens(("backend",), ("back", "end"), ("sde", "backend"))
            if res:
                return res, "Track Resume: Backend Engineering"

        if is_fullstack:
            if "intern" in job_title_clean:
                res = self._find_by_tokens(("full", "stack", "intern"), ("fullstack", "intern"))
                if res:
                    return res, "Track Resume: Full Stack Intern"
            if "junior" in job_title_clean or "fresher" in job_title_clean:
                res = self._find_by_tokens(("junior", "full", "stack"), ("junior", "software", "engineer"))
                if res:
                    return res, "Track Resume: Junior Full Stack / SDE"
            if CURATED_MASTER_RESUME.exists():
                return CURATED_MASTER_RESUME, "Curated Master Resume: Full Stack / SDE"
            res = self._find_by_tokens(("full", "stack"), ("fullstack",), ("software", "engineer"))
            if res:
                return res, "Track Resume: Full Stack / Software Engineer"

        # Level 3: Scored Keyword Matching Fallback (strict word boundaries)
        scores: Dict[Path, float] = {}
        title_token_set = set(w for w in re.findall(r"\b\w+\b", job_title_clean) if len(w) > 2)
        for resume in self.resumes:
            score = 0.0
            stem = resume.stem.lower().replace("_", " ").replace("-", " ")
            stem_tokens = set(re.findall(r"\b\w+\b", stem))
            for token in title_token_set:
                if token in stem_tokens:
                    score += 5.0
            for _, kws in DOMAIN_KEYWORDS.items():
                domain_in_job = sum(1 for kw in kws if re.search(rf"\b{re.escape(kw)}\b", combined_text))
                if domain_in_job > 0:
                    domain_in_resume = sum(1 for kw in kws if re.search(rf"\b{re.escape(kw)}\b", stem))
                    if domain_in_resume > 0:
                        score += (domain_in_job * 2.0) + (domain_in_resume * 3.5)
            scores[resume] = score

        if scores:
            best_resume, best_score = max(scores.items(), key=lambda x: x[1])
            if best_score > 3.0:
                return best_resume, f"Keyword match score ({best_score:.1f})"

        if CURATED_MASTER_RESUME.exists():
            return CURATED_MASTER_RESUME, "Curated Master Resume (Default)"

        for fallback_name in DEFAULT_FALLBACKS:
            fallback_path = self.resume_dir / fallback_name
            if fallback_path.exists():
                return fallback_path, f"Fallback ({fallback_name})"

        return self.resumes[0], f"Default available ({self.resumes[0].name})"


if __name__ == "__main__":
    matcher = ResumeMatcher()
    if not matcher.resumes and not CURATED_MASTER_RESUME.exists():
        print(f"No PDF resumes found in {matcher.resume_dir}. Add tailored PDF resumes to test matching.")
    else:
        sample_jobs = [
            ("Full Stack Developer", "TechCorp", "React, Node, NestJS"),
            ("AI Evaluator", "Outlier", "LLM evaluation and prompt tuning"),
            ("Business Analyst", "Fintech India", "Requirements, agile workflows"),
        ]
        print("\n--- RESUME MATCHER VERIFICATION ---")
        for title, comp, desc in sample_jobs:
            path, reason = matcher.match_resume(title, comp, desc)
            print(f"Role: {title} @ {comp} -> {path.name} [{reason}]")
