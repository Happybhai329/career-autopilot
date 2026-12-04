"""
Browser Manager Module
Provides persistent Chromium context with anti-detection headers, session storage,
and human-like typing and scrolling simulation.
"""

import asyncio
import os
import random
import time
from pathlib import Path
from playwright.async_api import async_playwright, BrowserContext, Page
from config import SESSION_DIR, SAFETY_SETTINGS

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36"
]


class BrowserManager:
    def __init__(self, headless: bool = None):
        self.headless = headless if headless is not None else SAFETY_SETTINGS.get("headless", False)
        self.playwright = None
        self.context: BrowserContext = None
        self.page: Page = None

    def _cleanup_stale_locks(self):
        """Ensures no orphaned ms-playwright processes lock the session directory."""
        import subprocess
        try:
            subprocess.run(
                'powershell -Command "Get-Process chrome -ErrorAction SilentlyContinue | Where-Object { $_.Path -like \'*ms-playwright*\' } | Stop-Process -Force"',
                shell=True, capture_output=True, timeout=5
            )
        except Exception:
            pass

    async def start(self):
        """Initializes Playwright with a persistent browser session."""
        self._cleanup_stale_locks()
        self.playwright = await async_playwright().start()
        
        # User agent and viewport mimicking realistic desktop
        ua = random.choice(USER_AGENTS)
        
        self.context = await self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(SESSION_DIR),
            headless=self.headless,
            channel="chromium",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--start-maximized"
            ],
            viewport={"width": 1366, "height": 768},
            user_agent=ua,
            locale="en-US",
            timezone_id="Asia/Kolkata"
        )
        
        # Get existing page or create new one
        if self.context.pages:
            self.page = self.context.pages[0]
        else:
            self.page = await self.context.new_page()

        # Anti-detect script injections
        await self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        print(f"[BROWSER] Session loaded from {SESSION_DIR}. Headless: {self.headless}")
        return self.page

    async def stop(self):
        """Closes browser context and Playwright instance cleanly."""
        if self.context:
            await self.context.close()
        if self.playwright:
            await self.playwright.stop()
        print("[BROWSER] Context closed cleanly.")

    async def sleep(self, min_s: float = None, max_s: float = None):
        """Randomized human sleep."""
        min_val = min_s if min_s is not None else SAFETY_SETTINGS["min_delay"]
        max_val = max_s if max_s is not None else SAFETY_SETTINGS["max_delay"]
        delay = random.uniform(min_val, max_val)
        await asyncio.sleep(delay)

    async def human_type(self, selector: str, text: str):
        """Types text character by character with slight randomized delays."""
        element = await self.page.wait_for_selector(selector, state="visible", timeout=10000)
        await element.click()
        await self.sleep(0.3, 0.7)
        # Clear existing text
        await element.fill("")
        
        for char in text:
            await self.page.keyboard.type(char)
            t_min, t_max = SAFETY_SETTINGS.get("typing_delay_range", (0.04, 0.12))
            await asyncio.sleep(random.uniform(t_min, t_max))

    async def human_scroll(self, distance: int = 500):
        """Smoothly scrolls page downward with step increments."""
        steps = random.randint(4, 8)
        step_dist = distance / steps
        for _ in range(steps):
            await self.page.mouse.wheel(0, step_dist)
            await asyncio.sleep(random.uniform(0.1, 0.25))

    async def is_logged_in(self) -> bool:
        """Verifies if the session is currently authenticated on LinkedIn."""
        try:
            cookies = await self.context.cookies(["https://www.linkedin.com"])
            has_li_at = any(c.get("name") == "li_at" and len(c.get("value", "")) > 10 for c in cookies)
            if has_li_at:
                return True

            url = self.page.url.lower()
            if any(k in url for k in ["feed", "mynetwork", "jobs", "messaging", "in/"]):
                if not any(k in url for k in ["login", "signup", "checkpoint"]):
                    return True

            return False
        except Exception as e:
            print(f"[AUTH] Error checking login status: {e}")
            return False

    async def ensure_login(self) -> bool:
        """
        Checks if logged in; if not, pauses and waits for user to log in manually in Chromium.
        Once logged in, cookies and local storage are saved persistently.
        """
        print("[AUTH] Checking LinkedIn session status...")
        if await self.is_logged_in():
            print("[AUTH] SUCCESS: Logged in session detected!")
            return True

        print("\n" + "="*70)
        print(" [ACTION REQUIRED] Please log in to your LinkedIn account in the browser.")
        print(" You only need to do this ONCE. Session will be saved automatically.")
        print(" Solve any 2FA or Captcha if prompted.")
        print("="*70 + "\n")

        await self.page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        
        # Poll for successful login
        max_wait = 180  # 3 minutes
        start_time = time.time()
        while time.time() - start_time < max_wait:
            if "feed" in self.page.url or await self.page.query_selector(".global-nav__me, #global-nav"):
                print("[AUTH] Successfully detected login! Session saved.")
                await self.sleep(3.0, 5.0)
                return True
            await asyncio.sleep(2.5)

        print("[AUTH] Timed out waiting for manual login.")
        return False
