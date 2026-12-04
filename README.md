# Career Autopilot

Multi-portal job application, resume routing, outreach, and profile synchronization automation suite for **LinkedIn** and **Naukri.com**, built with Python and Playwright.

---

## Architecture Overview

```mermaid
flowchart TD
    ENV[".env Configuration & RESUME_DIR PDFs"] --> CFG["config.py (CANDIDATE_PROFILE & SAFETY_SETTINGS)"]
    CFG --> CLI["main.py (Unified CLI & Interactive Menu)"]
    CFG --> CAMP["run_dual_platform_campaign.py (Dual-Portal Tracks)"]

    CLI --> AUTH["auth_manager.py / BrowserManager"]
    CLI --> OPT["profile_optimizer.py (Blueprint & Headline Sync)"]
    CLI --> OUT["outreach_bot.py (Recruiter Connections)"]
    CLI --> SCRAPE["lead_scraper.py (Leads & Job Exports)"]

    CLI --> EA["easy_apply_bot.py (LinkedIn Easy Apply)"]
    CAMP --> EA
    CAMP --> NAUKRI["naukri_apply_bot.py (Naukri Direct Apply & Chatbot)"]

    EA --> FILT["filters.py (Role-Aware Inclusion & Exclusion)"]
    NAUKRI --> FILT
    EA --> RM["resume_matcher.py (3-Tier Resume Router)"]
    NAUKRI --> RM
```

---

## Key Capabilities

- **Dual-Portal Campaign Engine (`run_dual_platform_campaign.py`)**: Orchestrates multi-track campaigns across Full Stack Engineering, Generative AI / LLM Systems, Business / Systems Analysis, and Product Management on both **Naukri.com** and **LinkedIn**.
- **3-Tier Dynamic Resume Matcher (`resume_matcher.py`)**:
  1. **Exclusive Curated Mode**: Always selects `CURATED_MASTER_RESUME` when `USE_CURATED_RESUME_ONLY=true`.
  2. **Company + Role Track Resolution**: Matches company-named PDFs (with role sanity checks to prevent track mismatches) or token-matched track resumes (e.g., `Full_Stack`, `AI_ML`, `Business_Analyst`, `Product_Manager`).
  3. **Weighted Domain Scoring Fallback**: Scores normalized filename tokens against domain keyword groups (`ai_ml`, `full_stack`, `backend_java`, `frontend`, `business_analyst`, `product_management`) before falling back cleanly.
- **Role-Aware Filtering (`filters.py`)**: Filters out non-technical sales, telecalling, operations, and trainer roles using word-boundary and industry heuristics, while **preserving genuine engineering, AI, data, and product roles** even inside consumer, fitness/wellness, fashion, or hospitality organizations.
- **Playwright Multi-Step Form & Chatbot Engines (`easy_apply_bot.py`, `naukri_apply_bot.py`)**:
  - Handles LinkedIn Easy Apply screening questions (radio buttons, text/numeric validation, integer auto-correction, dropdowns, textareas, and dynamic resume upload) with daily-limit detection.
  - Resolves Naukri.com `.chatbot_Drawer` screening questions (radios, text prompts, chip options), syncs track resumes via `#attachCV`, skips external redirects, and logs verified submissions to CSV (`outputs/`).
- **Outreach, Scraping & Profile Optimization (`outreach_bot.py`, `lead_scraper.py`, `profile_optimizer.py`)**: Automates recruiter connection notes, exports job/lead datasets to CSV/JSON, and generates LinkedIn profile update blueprints (`outputs/linkedin_profile_updates.md` & `.json`).
- **Environment-Driven Privacy (`config.py`, `.gitignore`)**: Loads all personal profile fields, compensation expectations, and rate limits from `.env`; `.gitignore` strictly excludes `.env`, `.browser_session/`, `resumes/`, `outputs/`, `logs/`, CSVs, screenshots, and documents.

---

## Project Structure

| Module | Purpose |
| :--- | :--- |
| `main.py` | Interactive menu and CLI entrypoint (`--action` subcommands) |
| `run_dual_platform_campaign.py` | 4-track Naukri.com + LinkedIn campaign runner |
| `easy_apply_bot.py` | LinkedIn Easy Apply form & submission engine |
| `naukri_apply_bot.py` | Naukri.com resume sync, direct apply & chatbot resolver |
| `resume_matcher.py` | Company, track, and domain keyword resume router |
| `filters.py` | Shared role-aware inclusion/exclusion rules (`is_disallowed_role`) |
| `outreach_bot.py` | Targeted recruiter connection & message automation |
| `lead_scraper.py` | Recruiter & job posting scraper |
| `profile_optimizer.py` | Profile blueprint exporter & headline sync |
| `browser_manager.py` | Persistent Playwright context, pacing & human-like interactions |
| `auth_manager.py` | Interactive login verification helper |
| `config.py` | Zero-dependency `.env` loader & runtime settings |

---

## Setup & Quickstart

### 1. Prerequisites
- Python **3.10+**
- Google Chrome / Chromium (managed by Playwright)

### 2. Installation
```bash
git clone https://github.com/Happybhai329/career-autopilot.git
cd career-autopilot
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure Environment & Resumes
```bash
cp .env.example .env
mkdir resumes
```
1. Edit `.env` with your name, email, phone, GitHub/LinkedIn links, expected CTC, notice period, and rate limits.
2. Add your PDF resume(s) into `./resumes/` (including `Master_Resume.pdf`, or configure `RESUME_DIR` / `CURATED_MASTER_RESUME_NAME` in `.env`).

### 4. Authenticate & Test
Verify your browser session once (cookies persist locally inside the gitignored `.browser_session/` directory):
```bash
python main.py --action auth
```

Test dynamic resume matching without opening a browser:
```bash
python main.py --action test-resume
```

Run LinkedIn Easy Apply in safe dry-run mode (fills forms and stops before final submission):
```bash
python main.py --action apply --dry-run --keyword "Full Stack Developer" --count 5
```

Export LinkedIn profile headline/about/skills blueprints:
```bash
python main.py --action profile
```

Launch the interactive CLI menu or full dual-platform campaign:
```bash
python main.py
python main.py --action campaign
```

---

## Safety & Responsible Automation

- **Dry-Run Support**: LinkedIn Easy Apply and outreach commands support `--dry-run` to preview matched resumes, form answers, and targets without submitting.
- **Rate Limits & Pacing**: Randomized think-time delays (`MIN_DELAY_SEC`, `MAX_DELAY_SEC`) and daily quotas (`MAX_APPLICATIONS_PER_DAY`, `MAX_CONNECTIONS_PER_DAY`) help keep activity controlled, with automatic stopping on platform daily-limit banners.
- **Local Secret Hygiene**: Never commit `.env`, `.browser_session/`, or personal resumes/application logs. Review `.gitignore` before pushing any fork.

---

## Author

**Happy Bhasin**  
GitHub: [@Happybhai329](https://github.com/Happybhai329)
