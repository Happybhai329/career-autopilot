"""
Lead & Profile Scraper Module (Option 4)
Extracts recruiter leads, hiring manager profiles, and job listings with
structured exports to CSV and JSON formats.
"""

import asyncio
import csv
import json
import re
import urllib.parse
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict

sys.stdout.reconfigure(line_buffering=True)

from browser_manager import BrowserManager
from config import OUTPUT_DIR, RECRUITER_SEARCH_SETTINGS, JOB_SEARCH_SETTINGS

LEADS_CSV = OUTPUT_DIR / "scraped_leads.csv"
LEADS_JSON = OUTPUT_DIR / "scraped_leads.json"
JOBS_CSV = OUTPUT_DIR / "scraped_jobs.csv"


class LeadScraper:
    def __init__(self, browser: BrowserManager):
        self.browser = browser
        self.page = browser.page
        self._init_files()

    def _init_files(self):
        if not LEADS_CSV.exists():
            with open(LEADS_CSV, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Name", "Headline", "Location", "Profile_URL", "Current_Company"])
        
        if not JOBS_CSV.exists():
            with open(JOBS_CSV, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Title", "Company", "Location", "Easy_Apply", "Job_URL", "Snippet"])

    async def scrape_leads(self, query: str = "Technical Recruiter India", max_leads: int = 30) -> List[Dict]:
        """Scrapes recruiter or hiring manager profiles from LinkedIn People Search."""
        print("\n" + "=" * 65)
        print(f" [SCRAPER] Searching Profiles for: '{query}'")
        print(f" [SCRAPER] Max leads to extract: {max_leads}")
        print("=" * 65)

        encoded_q = urllib.parse.quote(query)
        url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_q}&origin=GLOBAL_SEARCH_HEADER"

        await self.page.goto(url, wait_until="domcontentloaded")
        await self.browser.sleep(3.0, 5.0)

        results = []
        page_num = 1
        seen_urls = set()

        while len(results) < max_leads and page_num <= 5:
            await self.browser.human_scroll(600)
            await self.browser.sleep(2.0, 3.5)

            # Query profile links
            profile_links = await self.page.query_selector_all("a[href*='/in/']")
            print(f"[PAGE {page_num}] Scanning {len(profile_links)} profile links...")

            found_on_page = 0
            for link in profile_links:
                if len(results) >= max_leads:
                    break

                try:
                    href = (await link.get_attribute("href") or "").split("?")[0]
                    if not href or href in seen_urls or "/in/me" in href:
                        continue

                    raw_text = await link.inner_text()
                    lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
                    if len(lines) < 2:
                        continue

                    # Clean name from degree indicators
                    raw_name = lines[0]
                    name = re.sub(r'[\s•·]+(?:1st|2nd|3rd\+?).*$', '', raw_name).strip()
                    if not name or "LinkedIn Member" in name or len(name) < 2:
                        continue

                    seen_urls.add(href)

                    # Determine which line is headline vs location
                    if len(lines) > 2 and any(deg in lines[1] for deg in ["1st", "2nd", "3rd", "•", "·"]):
                        headline = lines[2]
                        location = lines[3] if len(lines) > 3 else ""
                    else:
                        headline = lines[1] if len(lines) > 1 else ""
                        location = lines[2] if len(lines) > 2 else ""

                    # Current company detection from headline
                    current_comp = ""
                    comp_match = re.search(r"(?:at|@)\s+([A-Za-z0-9&.\- ]+)", headline, re.IGNORECASE)
                    if comp_match:
                        current_comp = comp_match.group(1).strip().split("|")[0].split("-")[0].strip()

                    lead_data = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "name": name,
                        "headline": headline,
                        "location": location,
                        "profile_url": href,
                        "company": current_comp
                    }

                    results.append(lead_data)
                    found_on_page += 1
                    try:
                        print(f"  + Lead [{len(results)}/{max_leads}]: {name} | {headline[:45]} | {location}")
                    except Exception:
                        print(f"  + Lead [{len(results)}/{max_leads}]: {name}")

                    # Write to CSV immediately
                    with open(LEADS_CSV, mode="a", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow([
                            lead_data["timestamp"],
                            lead_data["name"],
                            lead_data["headline"],
                            lead_data["location"],
                            lead_data["profile_url"],
                            lead_data["company"]
                        ])

                except Exception as ex:
                    print(f"       [EXCEPTION EXTRACTING LEAD]: {ex}")
                    continue

            print(f"[PAGE {page_num}] Extracted {found_on_page} leads.")
            page_num += 1
            next_btn = await self.page.query_selector(f"button[aria-label='Page {page_num}'], button[aria-label='Next'], a[aria-label='Next']")
            if next_btn and len(results) < max_leads:
                print(f"[NAV] Scraping next page {page_num}...")
                await next_btn.click()
                await self.browser.sleep(4.0, 6.0)
            else:
                break

        # Save JSON copy
        with open(LEADS_JSON, mode="w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        print(f"\n[DONE] Scraped {len(results)} leads saved to {LEADS_CSV} and {LEADS_JSON}")
        return results

    async def scrape_job_postings(self, keyword: str = "Full Stack Developer", location: str = "India", max_jobs: int = 25) -> List[Dict]:
        """Scrapes job openings, applicant counts, and listing URLs."""
        print("\n" + "=" * 65)
        print(f" [SCRAPER] Searching Jobs for: '{keyword}' in '{location}'")
        print("=" * 65)

        params = {"keywords": keyword, "location": location}
        url = f"https://www.linkedin.com/jobs/search/?{urllib.parse.urlencode(params)}"

        await self.page.goto(url, wait_until="domcontentloaded")
        await self.browser.sleep(3.5, 5.0)

        job_results = []
        await self.browser.human_scroll(600)
        await self.browser.sleep(2.0, 3.0)

        cards = await self.page.query_selector_all(".job-card-container, .jobs-search-results__list-item")
        print(f"[FOUND] {len(cards)} job listings.")

        for card in cards[:max_jobs]:
            try:
                title_elem = await card.query_selector(".job-card-list__title--link, a.job-card-container__link")
                title = (await title_elem.inner_text()).strip() if title_elem else "Role"
                job_url = (await title_elem.get_attribute("href") or "").split("?")[0] if title_elem else ""

                company_elem = await card.query_selector(".artdeco-entity-lockup__subtitle, .job-card-container__primary-description")
                company = (await company_elem.inner_text()).strip() if company_elem else "Company"

                loc_elem = await card.query_selector(".artdeco-entity-lockup__caption, .job-card-container__metadata-item")
                loc = (await loc_elem.inner_text()).strip() if loc_elem else location

                # Check Easy Apply tag
                easy_apply = "Yes" if await card.query_selector(".job-card-container__apply-method") else "No"

                job_data = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "title": title,
                    "company": company,
                    "location": loc,
                    "easy_apply": easy_apply,
                    "url": job_url
                }
                job_results.append(job_data)
                print(f"  + Job: {title} @ {company} [{loc}] (Easy Apply: {easy_apply})")

                with open(JOBS_CSV, mode="a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow([
                        job_data["timestamp"],
                        job_data["title"],
                        job_data["company"],
                        job_data["location"],
                        job_data["easy_apply"],
                        job_data["url"],
                        ""
                    ])

            except Exception:
                continue

        print(f"\n[DONE] Scraped {len(job_results)} job listings saved to {JOBS_CSV}")
        return job_results


async def run_scraper_cli(query: str = "Technical Recruiter India", count: int = 20, mode: str = "people"):
    browser = BrowserManager(headless=False)
    await browser.start()
    try:
        logged_in = await browser.ensure_login()
        if not logged_in:
            print("[ABORT] Cannot proceed without login.")
            return

        scraper = LeadScraper(browser)
        if mode == "people":
            await scraper.scrape_leads(query=query, max_leads=count)
        else:
            await scraper.scrape_job_postings(keyword=query, max_jobs=count)
    finally:
        await browser.sleep(3.0, 5.0)
        await browser.stop()


if __name__ == "__main__":
    asyncio.run(run_scraper_cli())
