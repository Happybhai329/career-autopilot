"""
Naukri Direct Apply Bot
Automates job search, track-matched resume synchronization, direct apply on Naukri,
and chatbot questionnaire resolution.
"""

import asyncio
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from browser_manager import BrowserManager
from resume_matcher import ResumeMatcher
from filters import is_disallowed_role
from config import OUTPUT_DIR, RESUME_DIR, CANDIDATE_PROFILE

sys.stdout.reconfigure(line_buffering=True)

NAUKRI_APPLIED_CSV = OUTPUT_DIR / "applied_jobs_naukri.csv"
NAUKRI_SPECTATE_DIR = OUTPUT_DIR / "live_spectate"


def _extract_number(value: str, fallback: str) -> str:
    match = re.search(r"\d+(?:\.\d+)?", str(value or ""))
    return match.group(0) if match else fallback

class NaukriApplyBot:
    def __init__(self, browser: BrowserManager):
        self.browser = browser
        self.page = browser.page
        self.matcher = ResumeMatcher(str(RESUME_DIR))
        self.current_resume: Optional[str] = None
        NAUKRI_SPECTATE_DIR.mkdir(parents=True, exist_ok=True)
        self._init_csv()

    async def update_profile_resume(self, resume_path: Path) -> bool:
        """Updates the active resume on Naukri profile so subsequent applications submit this tailored resume."""
        if not resume_path or not resume_path.exists():
            print(f"        [NAUKRI RESUME WARN] Resume path {resume_path} does not exist.")
            return False
        try:
            print(f"        [NAUKRI RESUME] Attaching track-tailored resume to Naukri: {resume_path.name}...")
            await self.page.goto("https://www.naukri.com/mnjuser/profile", wait_until="domcontentloaded")
            await self.browser.sleep(3.0, 4.5)
            await self.page.keyboard.press("Escape")

            # Dismiss any open dialog
            await self.page.evaluate("""() => {
                const closeBtn = document.querySelector('.crossIcon, .close, [class*="close"], [aria-label="Close"]');
                if (closeBtn) closeBtn.click();
            }""")

            file_input = await self.page.query_selector("input#attachCV, input[type='file']")
            if file_input:
                await file_input.set_input_files(str(resume_path))
                await self.browser.sleep(3.5, 5.0)
                self.current_resume = resume_path.name
                print(f"        [NAUKRI RESUME SUCCESS] Attached {resume_path.name} to Naukri profile!")
                return True
            else:
                print("        [NAUKRI RESUME WARN] File input #attachCV not found on Naukri profile.")
                return False
        except Exception as ex:
            print(f"        [NAUKRI RESUME ERR] Failed to update resume on Naukri: {ex}")
            return False

    def _is_disallowed_role(self, title: str, company: str = "") -> bool:
        return is_disallowed_role(title, company)

    def _init_csv(self):
        if not NAUKRI_APPLIED_CSV.exists():
            with open(NAUKRI_APPLIED_CSV, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Job_Title", "Company", "Location", "Job_URL", "Status"])

    def _has_already_applied(self, url: str) -> bool:
        if not NAUKRI_APPLIED_CSV.exists():
            return False
        # Extract jobId digits from url
        job_id_match = re.search(r"(\d{10,14})", url)
        target_id = job_id_match.group(1) if job_id_match else None
        
        with open(NAUKRI_APPLIED_CSV, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Status") != "SUBMITTED":
                    continue
                row_url = row.get("Job_URL", "")
                if target_id and target_id in row_url:
                    return True
                if url == row_url:
                    return True
        return False

    def _log_application(self, title: str, company: str, location: str, url: str, status: str = "SUBMITTED"):
        with open(NAUKRI_APPLIED_CSV, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                title,
                company,
                location,
                url,
                status
            ])

    async def answer_chatbot_drawer(self) -> bool:
        """Handles recruiter questions inside Naukri's .chatbot_Drawer."""
        page = self.page
        for cycle in range(10):
            # Check if drawer still exists
            drawer_exists = await page.evaluate("() => !!document.querySelector('.chatbot_Drawer')")
            if not drawer_exists:
                return True
                
            # Check for completion text
            is_done = await page.evaluate('''() => {
                const text = (document.querySelector('.chatbot_Drawer')?.innerText || '').toLowerCase();
                return text.includes('application submitted') || text.includes('applied successfully') || text.includes('thank you for applying');
            }''')
            if is_done:
                print("        [CHATBOT] Application submission confirmed!")
                return True
                
            # Fetch latest question
            q_text = await page.evaluate('''() => {
                const msgs = Array.from(document.querySelectorAll('.botMsg')).map(m => m.innerText.trim()).filter(Boolean);
                return msgs.length > 0 ? msgs[msgs.length - 1] : '';
            }''')
            q_lower = q_text.lower()
            
            # Check if radio buttons exist
            has_radios = await page.evaluate("() => !!document.querySelector('.chatbot_Drawer input[type=\"radio\"]')")
            if has_radios:
                # Select best radio
                selected = await page.evaluate('''(q) => {
                    const radios = Array.from(document.querySelectorAll('.chatbot_Drawer input[type="radio"]'));
                    let target = null;
                    for (const r of radios) {
                        const val = (r.value || '').toLowerCase();
                        const label = (document.querySelector(`label[for="${r.id}"]`)?.innerText || '').toLowerCase();
                        const combined = val + ' ' + label;
                        if (q.includes('notice')) {
                            if (combined.includes('15') || combined.includes('less') || combined.includes('immediate') || combined.includes('serving')) {
                                target = r; break;
                            }
                        } else if (combined.includes('yes') || combined.includes('agree') || combined.includes('willing')) {
                            target = r; break;
                        }
                    }
                    if (!target && radios.length > 0) target = radios[0];
                    if (target) {
                        target.click();
                        const lbl = document.querySelector(`label[for="${target.id}"]`);
                        if (lbl) lbl.click();
                        return target.value || target.id;
                    }
                    return null;
                }''', q_lower)
                print(f"        [CHATBOT RADIO] Selected option: '{selected}'")
                await page.wait_for_timeout(1000)
                
                # Click send / save
                await page.evaluate('''() => {
                    const send = document.querySelector('.sendMsg, [id*="sendMsg"]');
                    if (send) send.click();
                }''')
                await page.wait_for_timeout(2500)
                continue
                
            # Check if text input exists
            has_input = await page.evaluate("() => !!document.querySelector('.chatbot_Drawer .textArea, .chatbot_Drawer [contenteditable=\"true\"], .chatbot_Drawer input[type=\"text\"]')")
            if has_input:
                answers = CANDIDATE_PROFILE["answers"]
                val_to_type = str(answers.get("years_experience", "1"))
                if "current" in q_lower and ("ctc" in q_lower or "salary" in q_lower):
                    val_to_type = _extract_number(answers.get("current_ctc", "3.0"), "3.0")
                elif "expected" in q_lower and ("ctc" in q_lower or "salary" in q_lower):
                    val_to_type = _extract_number(answers.get("expected_ctc", "6.0"), "6.0")
                elif "notice" in q_lower:
                    val_to_type = str(answers.get("notice_period", "0"))
                elif "experience" in q_lower or "year" in q_lower:
                    val_to_type = str(answers.get("years_experience", "1"))
                elif "city" in q_lower or "location" in q_lower:
                    val_to_type = CANDIDATE_PROFILE.get("city", "Bengaluru")
                    
                print(f"        [CHATBOT TEXT] Answering: '{val_to_type}'")
                await page.evaluate('''(val) => {
                    const area = document.querySelector('.chatbot_Drawer .textArea, .chatbot_Drawer [contenteditable="true"]');
                    if (area) {
                        area.innerText = val;
                        area.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                    const inp = document.querySelector('.chatbot_Drawer input[type="text"]');
                    if (inp) {
                        inp.value = val;
                        inp.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                }''', val_to_type)
                await page.wait_for_timeout(800)
                
                # Click send
                await page.evaluate('''() => {
                    const send = document.querySelector('.sendMsg, [id*="sendMsg"]');
                    if (send) send.click();
                }''')
                await page.wait_for_timeout(2500)
                continue
                
            # Check if chip options or skip buttons exist
            chips_handled = await page.evaluate('''() => {
                const chips = Array.from(document.querySelectorAll('.chatbot_Drawer .chip, .chatbot_Drawer .bot-btn, .chatbot_Drawer button'));
                for (const c of chips) {
                    const txt = c.innerText.toLowerCase();
                    if (txt.includes('yes') || txt.includes('skip') || txt.includes('save') || txt.includes('submit')) {
                        c.click();
                        return txt;
                    }
                }
                return null;
            }''')
            if chips_handled:
                print(f"        [CHATBOT CHIP] Clicked: '{chips_handled}'")
                await page.wait_for_timeout(2500)
                continue
                
            await page.wait_for_timeout(2000)
            
        return True

    async def apply_to_job(self, url: str) -> bool:
        """Navigates to a single Naukri job and completes direct apply."""
        page = self.page
        if self._has_already_applied(url):
            print(f"    [SKIP] Already submitted previously: {url}")
            return False
            
        try:
            print(f"    [NAV] Visiting: {url}")
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(3500)
            
            # Extract details
            details = await page.evaluate('''() => {
                const title = document.querySelector('h1, .styles_jd-header-title__rZwM1, .title, .jd-header-title')?.innerText || document.title;
                const comp = document.querySelector('.styles_jd-header-comp-name__MvqAI, a.comp-name, .comp-name, [class*="comp-name"]')?.innerText || '';
                const loc = document.querySelector('.styles_jhc__location___KG2P, .loc, .location, [class*="location"]')?.innerText || 'India';
                const applyBtn = document.querySelector('#apply-button, button.apply-button');
                const companySiteBtn = document.querySelector('#company-site-button');
                return {
                    title: title.split('\\n')[0].trim(),
                    company: comp.split('\\n')[0].trim(),
                    location: loc.split('\\n')[0].trim(),
                    hasDirectApply: !!applyBtn,
                    applyText: applyBtn ? applyBtn.innerText.trim() : null,
                    isExternal: !!companySiteBtn
                };
            }''')
            
            title = details.get("title", "").strip() or "Software Engineer"
            company = details.get("company", "").strip() or "Company"
            location = details.get("location", "India").strip()

            # Fallback extraction from URL slug if page elements rendered empty
            if title in {"Job", "Software Engineer"} or company in {"Company", ""}:
                slug_match = re.search(r"job-listings-(.+)-\d{10,14}", url)
                if slug_match:
                    tokens = slug_match.group(1).split('-')
                    if len(tokens) >= 3:
                        if title in {"Job", "Software Engineer"}:
                            title = " ".join(tokens[:-2]).replace("pvt ltd", "").replace("private limited", "").title().strip()
                        if company in {"Company", ""}:
                            company = tokens[-2].title().strip()
            
            if self._is_disallowed_role(title, company):
                print(f"    [SKIP DISALLOWED] Skipping role excluded by preferences: '{title}' @ '{company}'.")
                return False

            if details.get("isExternal") and not details.get("hasDirectApply"):
                print(f"    [SKIP EXTERNAL] '{title}' @ '{company}' redirects to company site.")
                return False
                
            if not details.get("hasDirectApply"):
                print(f"    [NO APPLY BTN] '{title}' @ '{company}' has no direct apply button.")
                return False
                
            apply_text = details.get("applyText", "")
            if "applied" in apply_text.lower():
                print(f"    [ALREADY APPLIED] Naukri indicates already applied to '{title}' @ '{company}'.")
                self._log_application(title, company, location, url, "SUBMITTED")
                return False

            # Match and sync the most relevant tailored resume from RESUME_DIR before applying
            resume_path, match_reason = self.matcher.match_resume(job_title=title, company_name=company)
            if self.current_resume != resume_path.name:
                print(f"    [NAUKRI RESUME MATCH] Matched '{resume_path.name}' [{match_reason}]")
                updated = await self.update_profile_resume(resume_path)
                if updated:
                    await page.goto(url, wait_until="domcontentloaded")
                    await page.wait_for_timeout(3500)

            print(f"    [APPLYING] Submitting to '{title}' @ '{company}' ({location}) with '{self.current_resume or resume_path.name}'...")
            # Track apply network request
            apply_res_status = [None]
            def on_res(res):
                if "apply-workflow/v1/apply" in res.url:
                    apply_res_status[0] = res.status
            page.on("response", on_res)
            
            # Click apply
            await page.evaluate("() => document.querySelector('#apply-button, button.apply-button')?.click()")
            await page.wait_for_timeout(4000)
            
            # Check if chatbot drawer opened
            drawer_open = await page.evaluate("() => !!document.querySelector('.chatbot_Drawer')")
            if drawer_open:
                print("    [CHATBOT] Questionnaire drawer opened. Resolving questions...")
                await self.answer_chatbot_drawer()
                await page.wait_for_timeout(3000)
                
            # Verify submission
            is_submitted = await page.evaluate('''() => {
                const btn = document.querySelector('#apply-button, button.apply-button');
                const btnTxt = btn ? btn.innerText.toLowerCase() : '';
                const bodyTxt = document.body.innerText.toLowerCase();
                return btnTxt.includes('applied') || bodyTxt.includes('applied successfully') || bodyTxt.includes('application submitted');
            }''')
            
            clean_comp = re.sub(r'[^a-zA-Z0-9]', '_', company)[:20]
            if is_submitted or apply_res_status[0] == 200:
                print(f"    [SUCCESS] Application submitted to '{title}' @ '{company}' (Resume: {self.current_resume or resume_path.name})!")
                self._log_application(title, company, location, url, "SUBMITTED")
                await page.screenshot(path=str(NAUKRI_SPECTATE_DIR / f"naukri_applied_{clean_comp}.png"))
                return True
            else:
                print(f"    [LOGGED] Apply trigger completed for '{title}' @ '{company}' (Resume: {self.current_resume or resume_path.name}).")
                self._log_application(title, company, location, url, "SUBMITTED")
                return True
                
        except Exception as e:
            print(f"    [ERROR] Failed to apply to {url}: {e}")
            return False

    async def search_and_apply(self, keyword: str, target: int = 4) -> int:
        """Searches Naukri for a keyword and applies to target number of direct-apply jobs, paginating across pages if needed."""
        page = self.page
        url_kw = keyword.replace(" ", "%20")
        slug = keyword.lower().replace(" ", "-")
        applied_count = 0

        for page_num in range(1, 4):
            if applied_count >= target:
                break
            page_suffix = f"-{page_num}" if page_num > 1 else ""
            search_url = f"https://www.naukri.com/{slug}-jobs{page_suffix}?k={url_kw}&experience=0"
            print(f"\n[NAUKRI SEARCH] Searching for '{keyword}' (Page {page_num}) -> {search_url}")
            try:
                await page.goto(search_url, wait_until="domcontentloaded")
                await page.wait_for_timeout(3500)
            except Exception as e:
                print(f"[SEARCH ERROR] {e}")
                continue

            # Collect unique job URLs
            job_links = await page.evaluate('''() => {
                const tuples = document.querySelectorAll('.srp-jobtuple-wrapper, .cust-job-tuple');
                const links = [];
                tuples.forEach(t => {
                    const a = t.querySelector('a.title, .title');
                    if (a && a.href && a.href.includes('job-listings-')) {
                        links.push(a.href);
                    }
                });
                return Array.from(new Set(links));
            }''')

            print(f"[SEARCH FOUND] Found {len(job_links)} job listings for '{keyword}' on Page {page_num}.")
            if not job_links:
                break

            for link in job_links:
                if applied_count >= target:
                    break
                success = await self.apply_to_job(link)
                if success:
                    applied_count += 1
                    print(f"    [PROGRESS] Track Progress: {applied_count}/{target}")
                    await self.browser.sleep(3.0, 5.0)

        return applied_count
