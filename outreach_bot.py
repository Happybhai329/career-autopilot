"""
Outreach & Networking Bot (Option 2)
Automates finding technical recruiters, engineering managers, and tech leads,
and sends personalized connection requests with custom notes and daily safety throttles.
"""

import asyncio
import csv
import random
import re
import urllib.parse
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict

sys.stdout.reconfigure(line_buffering=True)

from browser_manager import BrowserManager
from config import (
    RECRUITER_SEARCH_SETTINGS, 
    OUTREACH_TEMPLATES, 
    SAFETY_SETTINGS, 
    OUTPUT_DIR
)

OUTREACH_LOG_FILE = OUTPUT_DIR / "sent_connections.csv"


class OutreachBot:
    def __init__(self, browser: BrowserManager):
        self.browser = browser
        self.page = browser.page
        self._init_csv()

    def _init_csv(self):
        if not OUTREACH_LOG_FILE.exists():
            with open(OUTREACH_LOG_FILE, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Name", "Headline", "Profile_URL", "Note_Sent", "Status"])

    def _has_already_connected(self, profile_url: str) -> bool:
        if not OUTREACH_LOG_FILE.exists():
            return False
        with open(OUTREACH_LOG_FILE, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("Profile_URL") and profile_url in row.get("Profile_URL"):
                    return True
        return False

    def _log_connection(self, name: str, headline: str, profile_url: str, note: str, status: str):
        with open(OUTREACH_LOG_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                name,
                headline,
                profile_url,
                note.replace("\n", " "),
                status
            ])

    def generate_personalized_note(self, full_name: str, headline: str) -> str:
        # Extract first name
        first_name = full_name.split()[0].capitalize() if full_name else "there"
        
        # Try to infer company name from headline (e.g. "Recruiter at Google", "Talent Acquisition @ Amazon")
        company = "your company"
        match = re.search(r"(?:at|@)\s+([A-Za-z0-9&.\- ]+)", headline, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip().split("|")[0].split("-")[0].strip()
            if extracted and len(extracted) < 30:
                company = extracted

        template = random.choice(OUTREACH_TEMPLATES)
        note = template.format(first_name=first_name, company=company, role=headline)
        # LinkedIn limit is 300 characters for connection note
        if len(note) > 300:
            note = note[:295] + "..."
        return note

    async def search_and_connect(self, keyword: str = None, max_connects: int = None, dry_run: bool = False):
        max_connects = max_connects or SAFETY_SETTINGS["max_connections_per_day"]
        target_keyword = keyword or random.choice(RECRUITER_SEARCH_SETTINGS["target_titles"])
        
        print("\n" + "=" * 60)
        print(f" [OUTREACH] Searching leads for: '{target_keyword}'")
        print(f" [OUTREACH] Daily quota cap: {max_connects} | Dry run: {dry_run}")
        print("=" * 60)

        encoded_kw = urllib.parse.quote(target_keyword)
        search_url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_kw}&origin=SWITCH_SEARCH_VERTICAL"
        
        await self.page.goto(search_url, wait_until="domcontentloaded")
        await self.browser.sleep(3.0, 5.0)

        connected_count = 0
        page_num = 1

        while connected_count < max_connects and page_num <= 5:
            print(f"\n[PAGE {page_num}] Scanning connectable leads...")
            await self.browser.human_scroll(600)
            await self.browser.sleep(2.0, 3.5)

            # Look for connect invitation elements
            connect_elements = await self.page.query_selector_all("a[aria-label*='to connect'], button[aria-label*='to connect']")
            print(f"[FOUND] {len(connect_elements)} connectable recruiters on page {page_num}")

            if not connect_elements:
                print(f"[PAGE {page_num}] No direct connect buttons found on this page.")
            else:
                for idx in range(len(connect_elements)):
                    if connected_count >= max_connects:
                        break

                    # Re-query to prevent stale reference
                    fresh_elements = await self.page.query_selector_all("a[aria-label*='to connect'], button[aria-label*='to connect']")
                    if idx >= len(fresh_elements):
                        break
                    elem = fresh_elements[idx]

                    try:
                        aria = await elem.get_attribute("aria-label") or ""
                        if not aria or "to connect" not in aria:
                            continue

                        name_match = re.search(r"Invite\s+(.+?)\s+to connect", aria)
                        name = name_match.group(1).strip() if name_match else "Recruiter"
                        first_name = name.split()[0].capitalize()

                        # Extract card metadata from parent container
                        card_info = await elem.evaluate("""el => {
                            let card = el.closest('li') || el.closest('[data-view-name]') || el.parentElement.parentElement;
                            if (!card) return null;
                            let text = card.innerText || '';
                            let link = card.querySelector("a[href*='/in/']");
                            return {
                                text: text,
                                href: link ? link.getAttribute('href') : ''
                            };
                        }""")

                        headline = "Technical Recruiter"
                        profile_url = f"https://www.linkedin.com/in/{name.lower().replace(' ', '-')}"
                        if card_info and card_info.get("text"):
                            lines = [l.strip() for l in card_info["text"].split("\n") if l.strip()]
                            if len(lines) > 2:
                                headline = lines[2]
                            elif len(lines) > 1:
                                headline = lines[1]
                        if card_info and card_info.get("href"):
                            profile_url = card_info["href"].split("?")[0]

                        if self._has_already_connected(profile_url) or self._has_already_connected(name):
                            print(f"[SKIP] Already sent connection to {name}")
                            continue

                        note = self.generate_personalized_note(name, headline)
                        print(f"\n[LEAD {connected_count+1}/{max_connects}] {name} | {headline[:45]}...")
                        print(f"       Note: \"{note.replace(chr(10), ' ')}\"")

                        if dry_run:
                            print("       [DRY RUN] Skipped clicking send.")
                            self._log_connection(name, headline, profile_url, note, "DRY_RUN")
                            connected_count += 1
                            continue

                        await elem.scroll_into_view_if_needed()
                        await elem.click()
                        await self.browser.sleep(2.0, 3.5)

                        # Check for "Add a note" button in dialog modal
                        add_note_btn = await self.page.query_selector("dialog button[aria-label='Add a note'], dialog button:has-text('Add a note'), button:has-text('Add a note')")
                        if add_note_btn:
                            await add_note_btn.click()
                            await self.browser.sleep(1.0, 2.0)

                            textarea = await self.page.query_selector("dialog textarea, textarea[name='message'], #custom-message")
                            if textarea:
                                await textarea.fill(note)
                                await self.browser.sleep(1.0, 1.5)

                                clean_name = re.sub(r'[^a-zA-Z0-9]', '_', name)[:15]
                                shot_path = OUTPUT_DIR / f"live_spectate/outreach_{clean_name}.png"
                                try:
                                    await self.page.screenshot(path=str(shot_path))
                                    print(f"       Proof screenshot saved: {shot_path.name}")
                                except Exception:
                                    pass

                                send_btn = await self.page.query_selector("dialog button:has-text('Send'), button[aria-label='Send invitation']")
                                if send_btn:
                                    await send_btn.click()
                                    print(f"       [SUCCESS] Connection request sent to {name}!")
                                    self._log_connection(name, headline, profile_url, note, "SENT")
                                    connected_count += 1
                                    await self.browser.sleep(3.0, 5.0)
                        else:
                            send_direct = await self.page.query_selector("dialog button:has-text('Send without a note'), button[aria-label='Send without a note']")
                            if send_direct:
                                await send_direct.click()
                                print(f"       [SUCCESS] Sent direct connection to {name}!")
                                self._log_connection(name, headline, profile_url, "(Direct)", "SENT")
                                connected_count += 1
                                await self.browser.sleep(3.0, 5.0)

                        # Close dialog if still open
                        dialog = await self.page.query_selector("dialog, [role='dialog']")
                        if dialog:
                            dismiss = await dialog.query_selector("button[aria-label='Dismiss']")
                            if dismiss:
                                try:
                                    await dismiss.click(timeout=2000)
                                    await self.browser.sleep(1.0, 1.5)
                                except Exception:
                                    pass

                    except Exception as ex:
                        print(f"       [WARN] Error processing lead {name}: {ex}")
                        continue

            # Check next page
            page_num += 1
            next_btn = await self.page.query_selector(f"button[aria-label='Page {page_num}'], button[aria-label='Next'], a[aria-label='Next']")
            if next_btn and connected_count < max_connects:
                print(f"[NAV] Moving to search page {page_num}...")
                await next_btn.click()
                await self.browser.sleep(4.0, 6.0)
            else:
                break

        print(f"\n[DONE] Outreach session completed. Total requests sent: {connected_count}")
        return connected_count


async def run_outreach_cli(keyword: str = None, count: int = 10, dry_run: bool = False):
    browser = BrowserManager(headless=False)
    await browser.start()
    try:
        logged_in = await browser.ensure_login()
        if not logged_in:
            print("[ABORT] Cannot proceed without login.")
            return

        bot = OutreachBot(browser)
        await bot.search_and_connect(keyword=keyword, max_connects=count, dry_run=dry_run)
    finally:
        await browser.sleep(3.0, 5.0)
        await browser.stop()


if __name__ == "__main__":
    asyncio.run(run_outreach_cli(dry_run=True))
