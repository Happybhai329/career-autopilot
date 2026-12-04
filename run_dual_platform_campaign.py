"""
Dual Platform Maximum-Yield Job Application Campaign (Naukri.com + LinkedIn)
Executes high-capacity automated applications on BOTH Naukri and LinkedIn across 4 career tracks.
"""

import asyncio
import sys
from browser_manager import BrowserManager
from easy_apply_bot import EasyApplyBot
from naukri_apply_bot import NaukriApplyBot
from config import CANDIDATE_PROFILE

sys.stdout.reconfigure(line_buffering=True)

NAUKRI_TRACKS = [
    {
        "name": "Track 1: Full Stack, React, Next.js & Web Engineering",
        "keywords": ["Software Engineer", "Full Stack Developer", "Next.js Developer", "React Developer", "Python Developer", "Node.js Developer", "Web Developer", "Frontend Developer"],
        "sample_role": "Full Stack Software Engineer",
        "target": 8,
    },
    {
        "name": "Track 2: Generative AI, Machine Learning & LLM Systems",
        "keywords": ["Machine Learning Engineer", "AI Engineer", "GenAI Engineer", "LLM Engineer", "AI Developer", "Prompt Engineer", "Python AI", "Data Scientist"],
        "sample_role": "AI ML Engineer",
        "target": 8,
    },
    {
        "name": "Track 3: Business Analyst & Systems Architecture (Non-Sales)",
        "keywords": ["Business Analyst", "Technical Business Analyst", "IT Business Analyst", "Systems Analyst", "Data Analyst", "Product Analyst"],
        "sample_role": "Business Analyst",
        "target": 8,
    },
    {
        "name": "Track 4: Product Management & Product Analysis",
        "keywords": ["Product Manager", "Associate Product Manager", "Technical Product Manager", "Product Owner"],
        "sample_role": "Associate Product Manager",
        "target": 8,
    },
]

LINKEDIN_TRACKS = [
    {
        "name": "Track 1: Full Stack, Next.js, React & Software Engineering",
        "keywords": ["Software Engineer", "Full Stack Developer", "React Developer", "Next.js Developer", "Frontend Developer", "Web Developer", "Python Developer"],
        "locations": ["India", "Remote"],
        "target": 8
    },
    {
        "name": "Track 2: Generative AI, Prompt Engineering & LLM Evaluation",
        "keywords": ["Machine Learning Engineer", "AI Engineer", "Generative AI", "LLM Engineer", "AI Prompt Engineer", "AI Specialist", "AI ML Engineer"],
        "locations": ["India", "Remote"],
        "target": 8
    },
    {
        "name": "Track 3: Business Analyst & Systems Architecture (Non-Sales)",
        "keywords": ["Business Analyst", "Technical Business Analyst", "IT Business Analyst", "Systems Analyst", "Data Analyst", "Product Analyst"],
        "locations": ["India", "Remote"],
        "target": 8
    },
    {
        "name": "Track 4: Product Management & Product Analysis",
        "keywords": ["Product Manager", "Associate Product Manager", "Technical Product Manager", "Product Owner"],
        "locations": ["India", "Remote"],
        "target": 8
    }
]

async def run_campaign():
    print(f"""
========================================================================
   MAXIMUM-CAPACITY APPLICATION CAMPAIGN (NAUKRI.COM + LINKEDIN)
 Candidate : {CANDIDATE_PROFILE['full_name']}
 Email     : {CANDIDATE_PROFILE['email']}
 Phone     : {CANDIDATE_PROFILE['phone_code']} {CANDIDATE_PROFILE['phone']}
 Platforms : Naukri.com & LinkedIn
 Tracks    : Full Stack | GenAI / LLM | Business Analyst | Product Manager
 Targets   : Up to 32 on Naukri + Up to 32 on LinkedIn (Max Yield)
 Mode      : Live 100% Autonomous Execution
========================================================================
""")
    bm = BrowserManager(headless=True)
    await bm.start()
    try:
        # =====================================================================
        # PHASE 1: NAUKRI.COM JOB APPLICATIONS
        # =====================================================================
        print("\n" + "#" * 75)
        print(" ### PHASE 1: NAUKRI.COM HIGH-CAPACITY APPLICATIONS")
        print("#" * 75)
        
        naukri_bot = NaukriApplyBot(bm)
        naukri_total = 0
        
        for track in NAUKRI_TRACKS:
            t_name = track["name"]
            keywords = track["keywords"]
            track_target = track["target"]
            track_applied = 0
            
            print("\n" + "=" * 75)
            print(f" >>> [NAUKRI TRACK] {t_name} | Target: {track_target} | Keywords: {', '.join(keywords)}")
            print("=" * 75)
            
            try:
                track_resume, match_reason = naukri_bot.matcher.match_resume(
                    job_title=track.get("sample_role", keywords[0])
                )
                print(f" >>> [TRACK RESUME] {track_resume.name} [{match_reason}]")
                await naukri_bot.update_profile_resume(track_resume)
                await bm.sleep(2.0, 3.5)
            except FileNotFoundError as exc:
                print(f" [WARN] Skipping pre-track resume sync: {exc}")

            for kw in keywords:
                if track_applied >= track_target:
                    print(f" [NAUKRI TRACK GOAL REACHED] Completed target {track_target} for '{t_name}'.")
                    break
                remaining = track_target - track_applied
                print(f"\n --- Searching Naukri: '{kw}' (Quota needed: {remaining}) ---")
                applied = await naukri_bot.search_and_apply(keyword=kw, target=remaining)
                track_applied += applied
                naukri_total += applied
                print(f" --- Result for '{kw}': {applied} applied. Track Total: {track_applied}/{track_target}")
                await bm.sleep(3.0, 5.0)
                
            print(f" >>> [NAUKRI FINISHED] {t_name}: {track_applied} submitted. Total Naukri: {naukri_total}")
            await bm.sleep(3.5, 6.0)
            
        print(f"\n[PHASE 1 COMPLETE] Total Naukri Applications Submitted: {naukri_total}")
        
        # =====================================================================
        # PHASE 2: LINKEDIN JOB APPLICATIONS
        # =====================================================================
        print("\n" + "#" * 75)
        print(" ### PHASE 2: LINKEDIN EASY APPLY HIGH-CAPACITY APPLICATIONS")
        print("#" * 75)
        
        logged_in = await bm.ensure_login()
        if not logged_in:
            print("[FATAL] LinkedIn session not authenticated. Skipping LinkedIn phase.")
            return
            
        linkedin_bot = EasyApplyBot(bm)
        linkedin_total = 0
        
        for track_info in LINKEDIN_TRACKS:
            track_name = track_info["name"]
            keywords = track_info["keywords"]
            locations = track_info.get("locations", ["India"])
            track_target = track_info["target"]
            track_applied = 0

            print("\n" + "=" * 75)
            print(f" >>> COMMENCING: {track_name}")
            print(f"     Target: {track_target} submissions | Keywords: {', '.join(keywords)}")
            print("=" * 75)

            for kw in keywords:
                if track_applied >= track_target:
                    print(f" [TRACK GOAL REACHED] Completed target {track_target} for '{track_name}'.")
                    break

                for loc in locations:
                    if track_applied >= track_target:
                        break

                    remaining_for_kw = track_target - track_applied
                    print(f"\n --- Searching LinkedIn: '{kw}' in '{loc}' (Quota needed: {remaining_for_kw}) ---")
                    applied = await linkedin_bot.search_and_apply(
                        keyword=kw,
                        location=loc,
                        max_apply=remaining_for_kw,
                        dry_run=False
                    )
                    track_applied += applied
                    linkedin_total += applied
                    print(f" --- Result for '{kw}' in '{loc}': {applied} applied. Track Total: {track_applied}/{track_target}")
                    if linkedin_bot.daily_limit_reached:
                        print("\n[ALERT] Halting LinkedIn campaign: daily submission limit reached.")
                        break
                    await bm.sleep(3.0, 5.0)

                if linkedin_bot.daily_limit_reached:
                    break

            print(f"\n >>> FINISHED {track_name}: {track_applied} submitted. Cumulative LinkedIn: {linkedin_total}")
            if linkedin_bot.daily_limit_reached:
                break
            await bm.sleep(3.5, 6.0)
            
        print("\n" + "=" * 75)
        print(" [ALL CAMPAIGNS COMPLETE]")
        print(f" Total Naukri Applications Submitted  : {naukri_total}")
        print(f" Total LinkedIn Applications Submitted: {linkedin_total}")
        print(f" Combined Total New Submissions Today: {naukri_total + linkedin_total}")
        print("=" * 75)
        
    finally:
        await bm.stop()

if __name__ == "__main__":
    asyncio.run(run_campaign())
