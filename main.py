"""
Career Autopilot Master CLI
Unifies:
  - Option 2: Networking & Outreach Bot
  - Option 3: LinkedIn Easy Apply Automation (with dynamic ResumeMatcher)
  - Option 4: Lead & Job Scraper (CSV/JSON)
  - Option 5: LinkedIn Profile Optimizer & Blueprint Exporter
  - Option 6: Dynamic Resume Matcher Verifier
  - Option 7: Dual-Platform Auto-Pilot Campaign (Naukri.com + LinkedIn)
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Ensure local imports work cleanly
sys.path.insert(0, str(Path(__file__).resolve().parent))

from auth_manager import run_auth_check
from browser_manager import BrowserManager
from easy_apply_bot import EasyApplyBot
from lead_scraper import LeadScraper
from outreach_bot import OutreachBot
from profile_optimizer import ProfileOptimizer
from resume_matcher import ResumeMatcher
from config import (
    CANDIDATE_PROFILE,
    JOB_SEARCH_SETTINGS,
    RECRUITER_SEARCH_SETTINGS,
    RESUME_DIR,
)


def print_banner():
    banner = rf"""
========================================================================
   ____                             _         _              _ _       _
  / ___|__ _ _ __ ___  ___ _ __    / \  _   _| |_ ___  _ __ (_) | ___ | |_
 | |   / _` | '__/ _ \/ _ \ '__|  / _ \| | | | __/ _ \| '_ \| | |/ _ \| __|
 | |__| (_| | | |  __/  __/ |    / ___ \ |_| | || (_) | |_) | | | (_) | |_
  \____\__,_|_|  \___|\___|_|   /_/   \_\__,_|\__\___/| .__/|_|_|\___/ \__|
                                                      |_|
========================================================================
  Candidate    : {CANDIDATE_PROFILE['full_name']}
  Resume Source: {RESUME_DIR} (Dynamic Matcher Active)
========================================================================
"""
    print(banner)


async def handle_option_2(dry_run: bool = False):
    print("\n--- OPTION 2: NETWORKING & OUTREACH BOT ---")
    print("Default target roles:", ", ".join(RECRUITER_SEARCH_SETTINGS["target_titles"][:3]))
    kw = input("Enter target search keyword (press Enter for default 'Technical Recruiter'): ").strip()
    if not kw:
        kw = "Technical Recruiter"
    
    count_in = input("How many connection requests to send today? (default 10, max 25): ").strip()
    count = int(count_in) if count_in.isdigit() else 10
    count = min(count, 25)

    mode_in = input(f"Run in Dry-Run mode without sending? (y/n, default {'y' if dry_run else 'n'}): ").strip().lower()
    is_dry = True if mode_in == "y" else (False if mode_in == "n" else dry_run)

    browser = BrowserManager(headless=False)
    await browser.start()
    try:
        if not await browser.ensure_login():
            return
        bot = OutreachBot(browser)
        await bot.search_and_connect(keyword=kw, max_connects=count, dry_run=is_dry)
    finally:
        await browser.sleep(2.0, 3.0)
        await browser.stop()


async def handle_option_3(dry_run: bool = True):
    print("\n--- OPTION 3: JOB APPLICATION AUTOMATION (EASY APPLY) ---")
    print(f"Resumes will be automatically matched from: {RESUME_DIR}")
    print("Default target keywords:", ", ".join(JOB_SEARCH_SETTINGS["keywords"][:4]))
    
    kw = input("Enter target job title (press Enter for 'Full Stack Developer'): ").strip()
    if not kw:
        kw = "Full Stack Developer"

    loc = input("Enter location (press Enter for 'India'): ").strip()
    if not loc:
        loc = "India"

    count_in = input("How many applications to submit? (default 5, max 30): ").strip()
    count = int(count_in) if count_in.isdigit() else 5
    count = min(count, 30)

    mode_in = input("Run in Dry-Run mode first (simulates & shows matched resume)? (Y/n): ").strip().lower()
    is_dry = False if mode_in == "n" else True

    browser = BrowserManager(headless=False)
    await browser.start()
    try:
        if not await browser.ensure_login():
            return
        bot = EasyApplyBot(browser)
        await bot.search_and_apply(keyword=kw, location=loc, max_apply=count, dry_run=is_dry)
    finally:
        await browser.sleep(2.0, 3.0)
        await browser.stop()


async def handle_option_4():
    print("\n--- OPTION 4: LEAD & PROFILE SCRAPER ---")
    print("[1] Scrape Recruiter / Hiring Manager Leads")
    print("[2] Scrape Job Postings & Openings")
    sub_choice = input("Select sub-option (1 or 2): ").strip()

    browser = BrowserManager(headless=False)
    await browser.start()
    try:
        if not await browser.ensure_login():
            return
        scraper = LeadScraper(browser)

        if sub_choice == "2":
            kw = input("Job keyword (default 'Full Stack Developer'): ").strip() or "Full Stack Developer"
            loc = input("Location (default 'India'): ").strip() or "India"
            count_in = input("Max jobs to scrape (default 20): ").strip()
            count = int(count_in) if count_in.isdigit() else 20
            await scraper.scrape_job_postings(keyword=kw, location=loc, max_jobs=count)
        else:
            query = input("Search query (default 'Technical Recruiter Bengaluru'): ").strip() or "Technical Recruiter Bengaluru"
            count_in = input("Max profiles to scrape (default 20): ").strip()
            count = int(count_in) if count_in.isdigit() else 20
            await scraper.scrape_leads(query=query, max_leads=count)
    finally:
        await browser.sleep(2.0, 3.0)
        await browser.stop()


async def handle_profile_optimizer():
    print("\n--- LINKEDIN PROFILE OPTIMIZER & UP-TO-DATE SYNC ---")
    print("[1] Generate & Export Profile Blueprint (Headline, About, Projects, Skills) to Markdown & JSON")
    print("[2] Apply Headline & About directly to LinkedIn profile via browser automation")
    sub_choice = input("Select option (1 or 2): ").strip()

    if sub_choice == "2":
        browser = BrowserManager(headless=False)
        await browser.start()
        try:
            if not await browser.ensure_login():
                return
            opt = ProfileOptimizer(browser)
            await opt.sync_profile_headline_and_about(apply_online=True)
        finally:
            await browser.sleep(2.0, 3.0)
            await browser.stop()
    else:
        opt = ProfileOptimizer()
        opt.export_profile_assets()
        print("\n[SUCCESS] Profile update guide created in outputs/!")


def handle_test_resume_matcher():
    print("\n--- TEST DYNAMIC RESUME MATCHER ---")
    matcher = ResumeMatcher(str(RESUME_DIR))
    while True:
        title = input("\nEnter Job Title to test (or 'q' to quit): ").strip()
        if not title or title.lower() == 'q':
            break
        company = input("Enter Company Name (optional): ").strip()
        desc = input("Enter brief keywords / description (optional): ").strip()
        
        path, reason = matcher.match_resume(title, company, desc)
        print(f"\n>> BEST MATCH: {path.name}")
        print(f">> STRATEGY  : {reason}")
        print(f">> FULL PATH : {path}")


async def interactive_menu():
    print_banner()
    while True:
        print("\nMAIN MENU:")
        print(" [1] Verify LinkedIn Session / 1-Time Login")
        print(" [2] Option 2: Networking & Outreach (Auto-Connect + Personalized Notes)")
        print(" [3] Option 3: Job Application Automation (Easy Apply with ResumeMatcher)")
        print(" [4] Option 4: Lead & Job Scraper (Export to CSV / JSON)")
        print(" [5] Profile Optimizer (Export Blueprint / Sync Headline)")
        print(" [6] Test Resume Matcher on Custom Titles/Companies")
        print(" [7] Dual-Platform Auto-Pilot Campaign (Naukri.com + LinkedIn)")
        print(" [0] Exit")

        choice = input("\nEnter choice [0-7]: ").strip()

        if choice == "1":
            await run_auth_check(interactive=True)
        elif choice == "2":
            await handle_option_2()
        elif choice == "3":
            await handle_option_3()
        elif choice == "4":
            await handle_option_4()
        elif choice == "5":
            await handle_profile_optimizer()
        elif choice == "6":
            handle_test_resume_matcher()
        elif choice == "7":
            import run_dual_platform_campaign
            await run_dual_platform_campaign.run_campaign()
        elif choice == "0":
            print("\nExiting. Happy job hunting!")
            break
        else:
            print("Invalid choice, please select 0 to 7.")


def parse_args():
    parser = argparse.ArgumentParser(description="Career Autopilot Multi-Portal Suite")
    parser.add_argument(
        "--action",
        choices=["auth", "outreach", "apply", "scrape", "profile", "test-resume", "campaign", "pipeline", "menu"],
        default="menu",
    )
    parser.add_argument("--dry-run", action="store_true", help="Run without sending actions")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless background mode")
    parser.add_argument("--keyword", type=str, default=None, help="Target search keyword")
    parser.add_argument("--location", type=str, default="India", help="Target job/lead location")
    parser.add_argument("--count", type=int, default=10, help="Number of items to process")
    return parser.parse_args()


async def main():
    args = parse_args()
    if args.action == "menu":
        await interactive_menu()
    elif args.action == "auth":
        await run_auth_check(interactive=True)
    elif args.action == "outreach":
        browser = BrowserManager(headless=args.headless)
        await browser.start()
        try:
            if await browser.ensure_login():
                bot = OutreachBot(browser)
                await bot.search_and_connect(keyword=args.keyword, max_connects=args.count, dry_run=args.dry_run)
        finally:
            await browser.stop()
    elif args.action == "apply":
        browser = BrowserManager(headless=args.headless)
        await browser.start()
        try:
            if await browser.ensure_login():
                bot = EasyApplyBot(browser)
                await bot.search_and_apply(keyword=args.keyword, location=args.location, max_apply=args.count, dry_run=args.dry_run)
        finally:
            await browser.stop()
    elif args.action == "scrape":
        browser = BrowserManager(headless=args.headless)
        await browser.start()
        try:
            if await browser.ensure_login():
                scraper = LeadScraper(browser)
                await scraper.scrape_leads(query=args.keyword or "Technical Recruiter India", max_leads=args.count)
        finally:
            await browser.stop()
    elif args.action == "profile":
        opt = ProfileOptimizer()
        opt.export_profile_assets()
    elif args.action == "test-resume":
        handle_test_resume_matcher()
    elif args.action in ("campaign", "pipeline"):
        import run_dual_platform_campaign
        await run_dual_platform_campaign.run_campaign()


if __name__ == "__main__":
    asyncio.run(main())
