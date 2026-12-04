"""
LinkedIn Easy Apply Bot (Option 3)
Battle-tested automation with dynamic resume attachment, smart numeric form validation,
multi-step screening navigation, and live application submission.
"""

import asyncio
import csv
import re
import sys
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

sys.stdout.reconfigure(line_buffering=True)

from browser_manager import BrowserManager
from resume_matcher import ResumeMatcher
from filters import is_disallowed_role
from config import (
    CANDIDATE_PROFILE,
    JOB_SEARCH_SETTINGS,
    SAFETY_SETTINGS,
    OUTPUT_DIR,
    RESUME_DIR,
    CURATED_MASTER_RESUME,
)

APPLIED_JOBS_LOG = OUTPUT_DIR / "applied_jobs.csv"
SPECTATE_DIR = OUTPUT_DIR / "live_spectate"


def _extract_number(value: str, fallback: str) -> str:
    match = re.search(r"\d+(?:\.\d+)?", str(value or ""))
    return match.group(0) if match else fallback


class EasyApplyBot:
    def __init__(self, browser: BrowserManager):
        self.browser = browser
        self.page = browser.page
        self.matcher = ResumeMatcher(str(RESUME_DIR))
        self.daily_limit_reached = False
        SPECTATE_DIR.mkdir(parents=True, exist_ok=True)
        self._init_csv()

    def _is_disallowed_role(self, title: str, company: str = "") -> bool:
        return is_disallowed_role(title, company)

    def _init_csv(self):
        if not APPLIED_JOBS_LOG.exists():
            with open(APPLIED_JOBS_LOG, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Job_Title", "Company", "Location", "Resume_Used", "Match_Reason", "Job_URL", "Status"])

    def _has_already_applied(self, job_url: str, job_title: str, company: str) -> bool:
        if not APPLIED_JOBS_LOG.exists():
            return False
        
        # Extract job ID if available
        job_id_match = re.search(r"currentJobId=(\d+)", job_url)
        current_id = job_id_match.group(1) if job_id_match else None

        with open(APPLIED_JOBS_LOG, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Status") != "SUBMITTED":
                    continue
                row_url = row.get("Job_URL", "")
                if current_id and f"currentJobId={current_id}" in row_url:
                    return True
                if row.get("Job_Title") == job_title and row.get("Company") == company:
                    return True
        return False

    def _log_application(self, title: str, company: str, location: str, resume: str, reason: str, url: str, status: str):
        with open(APPLIED_JOBS_LOG, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                title,
                company,
                location,
                resume,
                reason,
                url,
                status
            ])

    async def _force_close_modals(self):
        """Guarantees all Easy Apply and Discard dialogs are closed cleanly."""
        for _ in range(3):
            dialog = await self.page.query_selector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']")
            if not dialog:
                break
            discard_btn = await self.page.query_selector("button[data-control-name='discard_application_confirm_btn'], button:has-text('Discard')")
            if discard_btn:
                try:
                    await discard_btn.click(timeout=2500)
                    await self.browser.sleep(0.5, 1.0)
                    continue
                except Exception:
                    pass
            dismiss_btn = await dialog.query_selector("button[aria-label='Dismiss'], button[data-test-modal-close-btn]")
            if dismiss_btn:
                try:
                    await dismiss_btn.click(timeout=2500)
                    await self.browser.sleep(0.5, 1.0)
                    continue
                except Exception:
                    pass
            await self.page.keyboard.press("Escape")
            await self.browser.sleep(0.5, 1.0)

    async def _handle_screening_questions(self):
        """Answers screening questions with precision for text, numeric, and radio fields."""
        answers = CANDIDATE_PROFILE["answers"]
        dialog = await self.page.query_selector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']")
        if not dialog:
            return

        # 1. Radio groups (Yes / No) - supports modern LinkedIn container structure
        await self.page.evaluate("""() => {
            const dlg = document.querySelector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']");
            if (!dlg) return;
            const fieldsets = dlg.querySelectorAll('fieldset[role="radiogroup"], fieldset');
            fieldsets.forEach(fs => {
                let qText = '';
                const legend = fs.querySelector('legend');
                if (legend) qText = legend.innerText.toLowerCase();
                const prevEl = fs.previousElementSibling;
                if (prevEl) qText += ' ' + prevEl.innerText.toLowerCase();
                
                const isPositive = !(qText.includes('sponsorship') || qText.includes('felony') || qText.includes('criminal'));
                const targetWord = isPositive ? 'yes' : 'no';

                const radios = Array.from(fs.querySelectorAll('input[type="radio"]'));
                for (let r of radios) {
                    const container = r.closest('.d7imex') || r.closest('.d7iivr') || r.parentElement.parentElement;
                    const cText = container ? container.innerText.trim().toLowerCase() : '';
                    if (cText === targetWord || cText.startsWith(targetWord)) {
                        r.click();
                        r.checked = true;
                        r.dispatchEvent(new Event('change', { bubbles: true }));
                        break;
                    }
                }
            });
        }""")

        # 2. Text / Number / Email / Phone Inputs
        form_elements = await dialog.query_selector_all("input[type='text'], input[type='number'], input[type='email'], input[type='tel'], input[id*='numeric'], input[id*='email'], input[id*='phone'], input:not([type])")
        for inp in form_elements:
            try:
                elem_id = await inp.get_attribute("id") or ""
                inp_type = await inp.get_attribute("type") or ""
                label_elem = await dialog.query_selector(f"label[for='{elem_id}']")
                label_text = (await label_elem.inner_text()).lower() if label_elem else ""
                aria_label = (await inp.get_attribute("aria-label") or "").lower()
                combined_label = f"{label_text} {aria_label} {elem_id}".lower()

                current_val = await inp.input_value()

                # Email verification and auto-fill
                if "email" in combined_label or inp_type == "email":
                    if current_val != CANDIDATE_PROFILE["email"]:
                        await inp.fill(CANDIDATE_PROFILE["email"])
                        print(f"        [FORM] Set candidate email to {CANDIDATE_PROFILE['email']}")
                        await self.browser.sleep(0.2, 0.4)
                    continue

                # Phone number verification and auto-fill
                if "phone" in combined_label or "mobile" in combined_label or inp_type == "tel":
                    if not current_val or not current_val.strip():
                        await inp.fill(CANDIDATE_PROFILE["phone"])
                        print(f"        [FORM] Set candidate phone to {CANDIDATE_PROFILE['phone']}")
                        await self.browser.sleep(0.2, 0.4)
                    continue

                if current_val and current_val.strip():
                    continue

                val_to_fill = str(answers.get("years_experience", "1"))

                # Check specific question types
                if "rate" in combined_label or "scale" in combined_label or "1 to 10" in combined_label or "algorithm" in combined_label:
                    val_to_fill = "8"
                elif "notice" in combined_label or "immediate" in combined_label:
                    val_to_fill = str(answers.get("notice_period", "0"))
                elif "current" in combined_label and ("ctc" in combined_label or "salary" in combined_label or "compensation" in combined_label):
                    val_to_fill = _extract_number(answers.get("current_ctc", "3.0"), "3.0")
                elif "expected" in combined_label and ("ctc" in combined_label or "salary" in combined_label):
                    val_to_fill = _extract_number(answers.get("expected_ctc", "6.0"), "6.0")
                elif "gpa" in combined_label or "percentage" in combined_label:
                    val_to_fill = str(answers.get("gpa", CANDIDATE_PROFILE.get("cgpa", "8.0")))
                elif "year" in combined_label or "experience" in combined_label:
                    val_to_fill = str(answers.get("years_experience", "1"))
                elif "linkedin" in combined_label:
                    val_to_fill = CANDIDATE_PROFILE["linkedin"]
                elif "github" in combined_label or "portfolio" in combined_label or "website" in combined_label:
                    val_to_fill = CANDIDATE_PROFILE["github"]
                elif "city" in combined_label or "location" in combined_label:
                    val_to_fill = CANDIDATE_PROFILE.get("city", "Bengaluru")

                await inp.fill(str(val_to_fill))
                await self.browser.sleep(0.2, 0.4)
            except Exception:
                continue

        # 3. Select Dropdowns
        selects = await dialog.query_selector_all("select")
        for sel in selects:
            try:
                sel_id = await sel.get_attribute("id") or ""
                label_elem = await dialog.query_selector(f"label[for='{sel_id}']")
                label_text = (await label_elem.inner_text()).lower() if label_elem else ""

                if "email" in label_text or "email" in sel_id.lower():
                    target_email = CANDIDATE_PROFILE.get("email", "").strip().lower()
                    options = await sel.query_selector_all("option")
                    for opt in options:
                        opt_txt = (await opt.inner_text()).lower()
                        if target_email and target_email in opt_txt:
                            val = await opt.get_attribute("value")
                            if val:
                                await sel.select_option(value=val)
                                print(f"        [FORM] Selected email option: {opt_txt.strip()}")
                            break
                    continue
                elif "sponsorship" in label_text:
                    await sel.select_option(label="No")
                elif "authorized" in label_text or "eligible" in label_text:
                    await sel.select_option(label="Yes")
                elif "education" in label_text or "degree" in label_text:
                    options = await sel.query_selector_all("option")
                    for opt in options:
                        opt_txt = (await opt.inner_text()).lower()
                        if "bachelor" in opt_txt or "graduate" in opt_txt:
                            val = await opt.get_attribute("value")
                            if val:
                                await sel.select_option(value=val)
                            break
                elif "notice" in label_text:
                    options = await sel.query_selector_all("option")
                    for opt in options:
                        opt_txt = (await opt.inner_text()).lower()
                        if any(k in opt_txt for k in ["immediate", "0", "15 days", "1 month"]):
                            val = await opt.get_attribute("value")
                            if val:
                                await sel.select_option(value=val)
                            break
                else:
                    options = await sel.query_selector_all("option")
                    option_texts = [(await o.inner_text()).strip() for o in options]
                    if any(t.lower() == "yes" for t in option_texts):
                        await sel.select_option(label="Yes")
            except Exception:
                continue

        # 4. Textarea Inputs
        textareas = await dialog.query_selector_all("textarea")
        for ta in textareas:
            try:
                ta_id = await ta.get_attribute("id") or ""
                label_elem = await dialog.query_selector(f"label[for='{ta_id}']")
                label_text = (await label_elem.inner_text()).lower() if label_elem else ""
                aria_label = (await ta.get_attribute("aria-label") or "").lower()
                combined = f"{label_text} {aria_label}"

                curr = await ta.input_value()
                if curr and curr.strip():
                    continue

                notice_days = answers.get("notice_period", "0")
                notice_txt = "immediately (0 days notice period)" if str(notice_days) == "0" else f"within {notice_days} days"
                if "notice" in combined:
                    fill_txt = f"Available to join {notice_txt}."
                elif "ctc" in combined or "salary" in combined or "compensation" in combined:
                    fill_txt = (
                        f"Current CTC: {answers.get('current_ctc', '3.0 LPA')}. "
                        f"Expected CTC: {answers.get('expected_ctc', '6.0 LPA')} "
                        "(Negotiable based on role and responsibilities)."
                    )
                elif any(k in combined for k in ["cover", "letter", "why", "hire", "about"]):
                    fill_txt = (
                        f"I am a {CANDIDATE_PROFILE['degree']} graduate ({CANDIDATE_PROFILE['university']}) "
                        "experienced in building full-stack applications and applied AI/LLM workflows. "
                        f"I am available to join {notice_txt}."
                    )
                else:
                    fill_txt = (
                        f"{CANDIDATE_PROFILE['headline']}. "
                        f"Portfolio & GitHub: {CANDIDATE_PROFILE['github']}. Available to join {notice_txt}."
                    )

                await ta.fill(fill_txt)
                await self.browser.sleep(0.2, 0.4)
            except Exception:
                continue

    async def apply_to_current_job(
        self, 
        job_title: str, 
        company_name: str, 
        location: str, 
        job_url: str,
        dry_run: bool = False
    ) -> bool:
        """Executes multi-step Easy Apply modal submission for the currently viewed job."""
        resume_path, match_reason = self.matcher.match_resume(
            job_title=job_title,
            company_name=company_name
        )
        print(f"\n[APPLY] Applying for: '{job_title}' @ '{company_name}'")
        print(f"        Matched Resume: {resume_path.name} [{match_reason}]")

        # Check for LinkedIn daily Easy Apply limit banner
        limit_banner = await self.page.query_selector("span:has-text('We limit daily submissions'), p:has-text('We limit daily submissions'), .artdeco-inline-feedback__message")
        if limit_banner:
            banner_text = (await limit_banner.inner_text()).strip()
            print(f"\n        [DAILY LIMIT HIT] {banner_text}")
            self.daily_limit_reached = True
            return False

        # Click the primary Easy Apply button in the details view
        apply_btn = await self.page.query_selector(
            "button[aria-label*='Easy Apply'], button:has-text('Easy Apply'), #jobs-apply-button-id, .jobs-apply-button--top-card button, .jobs-apply-button, .jobs-s-apply button"
        )
        if not apply_btn:
            print("        [SKIP] Easy Apply button not found or already applied.")
            return False

        if await apply_btn.is_disabled():
            print("        [DAILY LIMIT HIT] Easy Apply button is disabled (account reached daily limit).")
            self.daily_limit_reached = True
            return False

        await apply_btn.scroll_into_view_if_needed()
        try:
            await apply_btn.click(force=True, timeout=4000)
        except Exception:
            await apply_btn.evaluate("b => b.click()")
        await self.browser.sleep(2.5, 4.0)

        # Multi-step loop (max 7 steps)
        for step in range(1, 8):
            dialog = await self.page.query_selector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']")
            if not dialog:
                break

            # 1. Handle screening questions (radios, inputs, dropdowns)
            await self._handle_screening_questions()

            # 2. Select or upload exact role-matched Resume from RESUME_DIR
            has_exact_radio = await self.page.evaluate("""(targetResume) => {
                const dlg = document.querySelector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']");
                if (!dlg) return false;
                const matchedRadio = dlg.querySelector(`input[type="radio"][aria-label*="${targetResume}"]`);
                if (matchedRadio) {
                    if (!matchedRadio.checked) {
                        matchedRadio.click();
                        matchedRadio.checked = true;
                        matchedRadio.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                    return true;
                }
                return false;
            }""", resume_path.name)

            if not has_exact_radio:
                file_input = await dialog.query_selector("input[type='file']")
                if file_input:
                    try:
                        await file_input.set_input_files(str(resume_path))
                        await self.browser.sleep(2.5, 3.5)
                        print(f"        [RESUME UPLOAD] Uploaded tailored resume: {resume_path.name}")
                    except Exception:
                        pass

                # Ensure a compatible radio is checked if still unselected
                fallback_resumes = list(dict.fromkeys(
                    [resume_path.name, CURATED_MASTER_RESUME.name] + [p.name for p in self.matcher.resumes[:6]]
                ))
                await self.page.evaluate("""({ targetResume, fallbacks }) => {
                    const dlg = document.querySelector("dialog, [role='dialog'], .jobs-easy-apply-modal, [data-testid='dialog']");
                    if (!dlg) return;
                    let matchedRadio = dlg.querySelector(`input[type="radio"][aria-label*="${targetResume}"]`);
                    if (!matchedRadio) {
                        const checked = dlg.querySelector('input[type="radio"][aria-label*=".pdf"]:checked');
                        if (checked) return;
                        for (let c of fallbacks) {
                            const r = dlg.querySelector(`input[type="radio"][aria-label*="${c}"]`);
                            if (r) {
                                matchedRadio = r;
                                break;
                            }
                        }
                    }
                    if (matchedRadio && !matchedRadio.checked) {
                        matchedRadio.click();
                        matchedRadio.checked = true;
                        matchedRadio.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                }""", {"targetResume": resume_path.name, "fallbacks": fallback_resumes})

            # 3. Check for Submit Application button
            submit_btn = await dialog.query_selector("button:has-text('Submit application'), button[aria-label*='Submit application'], button[aria-label*='Submit']")
            if submit_btn:
                # Uncheck "Follow company"
                follow = await dialog.query_selector("label[for*='follow-company']")
                if follow:
                    try:
                        await follow.click()
                    except Exception:
                        pass

                clean_name = re.sub(r'[^a-zA-Z0-9]', '_', company_name)[:20]
                shot_path = OUTPUT_DIR / f"live_spectate/review_{clean_name}.png"
                try:
                    await self.page.screenshot(path=str(shot_path))
                except Exception:
                    pass

                if dry_run:
                    print("        [DRY RUN] Ready for submission! (Skipped submit click)")
                    await self._force_close_modals()
                    self._log_application(job_title, company_name, location, resume_path.name, match_reason, job_url, "DRY_RUN_READY")
                    return True

                print("        [SUBMIT] Submitting application...")
                await submit_btn.click()
                await self.browser.sleep(3.5, 5.5)

                # Verify real LinkedIn confirmation before logging SUBMITTED
                confirmed = await self.page.evaluate("""() => {
                    const txt = (document.body.innerText || '').toLowerCase();
                    const err = document.querySelector('.artdeco-inline-feedback--error');
                    if (err && err.innerText.trim().length > 0) return false;
                    return txt.includes('your application was sent') ||
                           txt.includes('application submitted') ||
                           txt.includes('application sent') ||
                           !document.querySelector("button[aria-label*='Submit application']");
                }""")

                # Screenshot confirmation
                confirm_shot = OUTPUT_DIR / f"live_spectate/submitted_{clean_name}.png"
                try:
                    await self.page.screenshot(path=str(confirm_shot))
                except Exception:
                    pass

                # Dismiss confirmation
                done = await self.page.query_selector("button:has-text('Done'), button:has-text('Not now'), button[aria-label='Dismiss']")
                if done:
                    try:
                        await done.click()
                    except Exception:
                        pass

                if not confirmed:
                    print(f"[SKIP UNCONFIRMED] Submit clicked for {company_name} but confirmation was not detected.")
                    await self._force_close_modals()
                    self._log_application(job_title, company_name, location, resume_path.name, match_reason, job_url, "UNCONFIRMED")
                    return False

                print(f"[SUCCESS] Applied successfully to {company_name}!")
                self._log_application(job_title, company_name, location, resume_path.name, match_reason, job_url, "SUBMITTED")
                return True

            # 4. Check for Review button
            review_btn = await dialog.query_selector("button:has-text('Review'), button[aria-label*='Review']")
            if review_btn:
                try:
                    await review_btn.scroll_into_view_if_needed()
                except Exception:
                    pass
                await review_btn.click()
                await self.browser.sleep(1.5, 2.5)
                continue

            # 5. Check for Next button
            next_btn = await dialog.query_selector("button[data-easy-apply-next-button], button:has-text('Next'), button[aria-label*='Continue to next step']")
            if next_btn:
                try:
                    await next_btn.scroll_into_view_if_needed()
                except Exception:
                    pass
                await next_btn.click()
                await self.browser.sleep(1.5, 2.5)
                continue

            # If validation error blocks progress
            error_el = await dialog.query_selector(".artdeco-inline-feedback--error")
            if error_el:
                err_text = (await error_el.inner_text()).strip()
                # Attempt auto-correction if error relates to whole number / integers
                if any(w in err_text.lower() for w in ["whole number", "integer", "valid number", "enter a decimal"]):
                    for inp in await dialog.query_selector_all("input[type='text'], input[type='number']"):
                        val = await inp.input_value()
                        if "." in val:
                            try:
                                whole_val = str(int(float(val)))
                                await inp.fill(whole_val)
                                print(f"        [AUTO-FIX] Converted '{val}' to whole number '{whole_val}'")
                            except Exception:
                                pass
                    retry_btn = await dialog.query_selector("button:has-text('Review'), button:has-text('Next')")
                    if retry_btn:
                        await retry_btn.click()
                        await self.browser.sleep(1.5, 2.5)
                        error_el = await dialog.query_selector(".artdeco-inline-feedback--error")

                if error_el:
                    err_text = (await error_el.inner_text()).strip()
                    print(f"        [NOTICE] Blocked by custom field: '{err_text}'. Safely skipping.")
                    await self._force_close_modals()
                    self._log_application(job_title, company_name, location, resume_path.name, match_reason, job_url, "SKIPPED_FIELD")
                    return False

        # If modal is still open when loop finishes, dismiss it cleanly
        await self._force_close_modals()
        return False

    async def search_and_apply(
        self, 
        keyword: str = None, 
        location: str = "India", 
        max_apply: int = None,
        dry_run: bool = False
    ):
        max_apply = max_apply or SAFETY_SETTINGS["max_applications_per_day"]
        target_kw = keyword or JOB_SEARCH_SETTINGS["keywords"][0]
        
        print("\n" + "=" * 65)
        print(f" [EASY APPLY BOT] Target: '{target_kw}' in '{location}'")
        print(f" [EASY APPLY BOT] Max Quota: {max_apply} | Dry Run: {dry_run}")
        print("=" * 65)

        params = {
            "keywords": target_kw,
            "location": location,
            "f_AL": "true",
            "f_TPR": JOB_SEARCH_SETTINGS.get("date_posted", "r604800"),
            "sortBy": "DD"
        }
        if location.lower() == "remote":
            params["f_WT"] = "2"
        encoded_query = urllib.parse.urlencode(params)
        search_url = f"https://www.linkedin.com/jobs/search-results/?{encoded_query}"
        for attempt in range(1, 4):
            try:
                await self.page.goto(search_url, wait_until="domcontentloaded")
                break
            except Exception as e:
                print(f"[RETRY] Navigation attempt {attempt} failed: {e}. Retrying in 4s...")
                await self.browser.sleep(3.0, 5.0)
                if attempt == 3:
                    print(f"[ERROR] Failed to load search URL after 3 attempts: {search_url}")
                    return 0
        await self.browser.sleep(4.0, 5.5)

        applied_count = 0
        card_index = 0

        # Query cards via evaluate for robust support of LazyColumn & dynamic styling
        card_items = await self.page.evaluate("""() => {
            const lazyCol = document.querySelector('[data-testid="lazy-column"]');
            if (lazyCol) {
                const res = [];
                Array.from(lazyCol.children).forEach((child, idx) => {
                    const txt = child.innerText || '';
                    if (child.tagName === 'DIV' && txt.length > 20) {
                        if (!txt.includes('Are these results helpful') && !txt.includes('Get job alerts') && !txt.includes('Reactivate Premium') && !txt.includes('Restart Premium') && !txt.includes('How promoted jobs') && !txt.includes('top applicant') && !txt.includes('Help Center') && !txt.includes('Accessibility')) {
                            const lines = txt.split('\\n').map(l => l.trim()).filter(Boolean);
                            let title = lines[0] || 'Software Engineer';
                            let compIdx = 1;
                            if (lines[1] && (lines[1].toLowerCase() === title.toLowerCase() || title.toLowerCase().includes(lines[1].toLowerCase()))) {
                                compIdx = 2;
                            }
                            let comp = lines[compIdx] || 'Company';
                            let loc = lines[compIdx + 1] || 'India';
                            res.push({
                                type: 'lazy',
                                childIndex: idx,
                                rawTitle: title,
                                rawCompany: comp,
                                rawLocation: loc
                            });
                        }
                    }
                });
                if (res.length > 0) return res;
            }
            // Fallback for classic structure
            const classic = Array.from(document.querySelectorAll('li[data-occludable-job-id], .jobs-search-results__list-item, .job-card-container'));
            return classic.map((c, idx) => {
                const lines = (c.innerText || '').split('\\n').map(l => l.trim()).filter(Boolean);
                return {
                    type: 'classic',
                    childIndex: idx,
                    rawTitle: lines[0] || 'Software Engineer',
                    rawCompany: lines[1] || 'Company',
                    rawLocation: lines[2] || 'India'
                };
            });
        }""")

        print(f"[INFO] Discovered {len(card_items)} job cards on search page.")
        if not card_items:
            print("[INFO] Reached end of current search results.")
            return 0

        for item in card_items:
            if applied_count >= max_apply or self.daily_limit_reached:
                break

            idx = item["childIndex"]
            raw_title = item.get("rawTitle", "Software Engineer")
            title = re.sub(r"\(Verified job\)|Verified job|\s+", " ", raw_title).strip()
            company = re.sub(r"\s+", " ", item.get("rawCompany", "Target Company")).strip()
            loc_text = re.sub(r"\s+", " ", item.get("rawLocation", location)).strip()

            if self._is_disallowed_role(title, company):
                print(f"    [SKIP DISALLOWED] Skipping non-target role: '{title}' @ '{company}'")
                continue

            try:
                await self._force_close_modals()
                if item.get("type") == "lazy":
                    clicked = await self.page.evaluate("""(childIdx) => {
                        const lazyCol = document.querySelector('[data-testid="lazy-column"]');
                        if (!lazyCol) return false;
                        const el = lazyCol.children[childIdx];
                        if (el) {
                            el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            const clickable = el.querySelector('a[href*="/jobs/view/"], a, strong') || el;
                            clickable.click();
                            return true;
                        }
                        return false;
                    }""", idx)
                else:
                    classic_cards = await self.page.query_selector_all("li[data-occludable-job-id], .jobs-search-results__list-item, .job-card-container")
                    if idx < len(classic_cards):
                        await classic_cards[idx].scroll_into_view_if_needed()
                        await classic_cards[idx].click(timeout=4000)
                await self.browser.sleep(2.5, 4.0)

                # Re-verify actual loaded right-pane job title and company
                right_pane = await self.page.evaluate("""() => {
                    const h1 = document.querySelector('.job-details-jobs-unified-top-card__job-title h1, .job-details-jobs-unified-top-card__job-title, .jobs-unified-top-card__job-title, main h1, h1');
                    const comp = document.querySelector('.job-details-jobs-unified-top-card__company-name a, .job-details-jobs-unified-top-card__company-name, .jobs-unified-top-card__company-name a, .jobs-unified-top-card__company-name');
                    return {
                        title: h1 ? h1.innerText.trim() : '',
                        company: comp ? comp.innerText.trim() : ''
                    };
                }""")
                if right_pane.get("title"):
                    title = re.sub(r"\(Verified job\)|Verified job|\s+", " ", right_pane["title"]).strip()
                if right_pane.get("company"):
                    company = re.sub(r"\s+", " ", right_pane["company"]).strip()

                if self._is_disallowed_role(title, company):
                    print(f"    [SKIP DISALLOWED] Right-pane role excluded: '{title}' @ '{company}'")
                    continue

                print(f"    [CARD #{idx}] '{title}' @ '{company}' ({loc_text})")
                current_url = self.page.url

                if self._has_already_applied(current_url, title, company):
                    print(f"        [SKIP] Already submitted previously: '{title}' @ '{company}'")
                    continue

                # Check Easy Apply button
                easy_btn = await self.page.query_selector(
                    "button[aria-label*='Easy Apply'], button:has-text('Easy Apply'), #jobs-apply-button-id, .jobs-apply-button--top-card button, .jobs-apply-button, .jobs-s-apply button"
                )
                if not easy_btn:
                    print(f"        [SKIP NO EASY APPLY] Job does not offer Easy Apply.")
                    continue

                print(f"        [INITIATING APPLY] Found Easy Apply button. Launching submission...")
                success = await self.apply_to_current_job(
                    job_title=title,
                    company_name=company,
                    location=loc_text,
                    job_url=current_url,
                    dry_run=dry_run
                )

                if self.daily_limit_reached:
                    print("\n[STOP] LinkedIn daily Easy Apply submission limit detected. Halting search.")
                    return applied_count

                if success:
                    applied_count += 1
                    print(f"[PROGRESS] Completed: {applied_count}/{max_apply}")
                    await self.browser.sleep(SAFETY_SETTINGS["min_delay"], SAFETY_SETTINGS["max_delay"])

            except Exception as ex:
                continue

        print(f"\n[DONE] Job application session completed. Total jobs processed: {applied_count}")
        return applied_count
