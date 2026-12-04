"""
LinkedIn Profile Optimizer & Auto-Updater Module
Audits, generates, and synchronizes profile sections (Headline, About, Experience,
and Skills) from CANDIDATE_PROFILE configuration to JSON/Markdown blueprints and live UI.
"""

import json
from browser_manager import BrowserManager
from config import OUTPUT_DIR, CANDIDATE_PROFILE, CURATED_MASTER_RESUME

PROFILE_EXPORT_FILE = OUTPUT_DIR / "linkedin_profile_updates.json"
PROFILE_EXPORT_MD = OUTPUT_DIR / "linkedin_profile_updates.md"


def build_profile_data() -> dict:
    """Builds a structured profile blueprint dynamically from CANDIDATE_PROFILE."""
    answers = CANDIDATE_PROFILE["answers"]
    notice_days = answers.get("notice_period", "0")
    notice_label = "Immediate Joiner (0 days)" if str(notice_days) == "0" else f"{notice_days} days notice"

    return {
        "headline": CANDIDATE_PROFILE["headline"],
        "about": (
            f"{CANDIDATE_PROFILE['degree']} candidate ({CANDIDATE_PROFILE['university']}) specializing in "
            "full-stack software engineering, applied Generative AI / LLM systems, and technical business analysis.\n\n"
            "Core Technical Stack:\n"
            "• Languages & Frameworks: TypeScript, JavaScript, Python, React.js, Next.js, Node.js, NestJS, Express.js, FastAPI\n"
            "• Databases, AI & Cloud: PostgreSQL, Prisma ORM, MongoDB, Supabase, SQLite3, Gemini API, Docker, WebSockets, Vitest\n"
            "• Product & Analysis: Agile/Scrum, Technical Business Analysis, Systems Architecture, API Design\n\n"
            f"Availability: {notice_label} | Location: {CANDIDATE_PROFILE['city']}, {CANDIDATE_PROFILE['country']}\n"
            f"Contact: {CANDIDATE_PROFILE['email']} | GitHub: {CANDIDATE_PROFILE['github']}"
        ),
        "featured_links": {
            "github": CANDIDATE_PROFILE["github"],
            "portfolio": CANDIDATE_PROFILE["portfolio"],
            "linkedin": CANDIDATE_PROFILE["linkedin"],
        },
        "skills_to_feature": [
            "Full-Stack Development", "React.js", "Next.js", "TypeScript", "Node.js",
            "NestJS", "JavaScript", "Python", "Artificial Intelligence (AI)",
            "Large Language Models (LLM)", "Prompt Engineering", "REST APIs",
            "PostgreSQL", "MongoDB", "Prisma ORM", "Tailwind CSS",
            "Git", "Docker", "WebSockets", "Business Analysis",
        ],
    }


class ProfileOptimizer:
    def __init__(self, browser: BrowserManager = None):
        self.browser = browser
        self.profile_data = build_profile_data()

    def export_profile_assets(self):
        """Exports profile update data to JSON and Markdown for review or copy-pasting."""
        self.profile_data = build_profile_data()
        with open(PROFILE_EXPORT_FILE, mode="w", encoding="utf-8") as f:
            json.dump(self.profile_data, f, indent=2)

        md_content = f"""# LinkedIn Profile Optimization & Update Blueprint
Generated for: **{CANDIDATE_PROFILE['full_name']}**  
LinkedIn: [{CANDIDATE_PROFILE['linkedin']}]({CANDIDATE_PROFILE['linkedin']})  
GitHub / Portfolio: [{CANDIDATE_PROFILE['github']}]({CANDIDATE_PROFILE['github']})  
Curated Resume: `{CURATED_MASTER_RESUME}`

---

## 1. Optimized Headline (Max 220 chars)
```text
{self.profile_data['headline']}
```

---

## 2. Optimized About / Summary Section
```text
{self.profile_data['about']}
```

---

## 3. Top Skills to Feature (First 20)
{", ".join([f"`{s}`" for s in self.profile_data['skills_to_feature']])}
"""
        with open(PROFILE_EXPORT_MD, mode="w", encoding="utf-8") as f:
            f.write(md_content)

        print("[EXPORT] Profile optimization blueprint saved to:")
        print(f"         - {PROFILE_EXPORT_FILE}")
        print(f"         - {PROFILE_EXPORT_MD}")

    async def sync_profile_headline_and_about(self, apply_online: bool = False):
        self.export_profile_assets()
        if not apply_online:
            return

        if not self.browser:
            print("[ERROR] BrowserManager instance required.")
            return

        page = self.browser.page
        print("\n[PROFILE SYNC] Opening LinkedIn Profile...")
        await page.goto("https://www.linkedin.com/in/me/", wait_until="domcontentloaded")
        await self.browser.sleep(3.0, 5.0)

        edit_intro_btn = await page.query_selector("button[aria-label='Edit intro'], a[href*='edit/intro']")
        if edit_intro_btn:
            await edit_intro_btn.click()
            await self.browser.sleep(2.0, 3.5)

            headline_input = await page.query_selector("input[id*='headline'], textarea[id*='headline']")
            if headline_input:
                await headline_input.fill(self.profile_data["headline"])
                await self.browser.sleep(1.0, 2.0)
                save_btn = await page.query_selector("button:has-text('Save'), button[aria-label='Save']")
                if save_btn:
                    await save_btn.click()
                    print("[PROFILE SYNC] Headline updated successfully!")
                    await self.browser.sleep(2.0, 3.5)


if __name__ == "__main__":
    opt = ProfileOptimizer()
    opt.export_profile_assets()
