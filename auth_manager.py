"""
Auth Manager Module
Allows quick verification of LinkedIn session authentication and runs
one-time manual login flow with cookie persistence.
"""

import asyncio
import sys
from browser_manager import BrowserManager


async def run_auth_check(interactive: bool = True):
    print("=" * 60)
    print(" LINKEDIN AUTOMATION - SESSION AUTHENTICATION")
    print("=" * 60)
    
    # Always open non-headless during auth check so user can see and login
    browser = BrowserManager(headless=False)
    page = await browser.start()

    try:
        is_ok = await browser.is_logged_in()
        if is_ok:
            print("\n[OK] Valid session detected! You are already logged in.")
            # Fetch user name if available
            try:
                name_elem = await page.query_selector(".feed-identity-module__actor-meta")
                if name_elem:
                    text = await name_elem.inner_text()
                    print(f"[PROFILE] Active Account: {text.splitlines()[0]}")
            except Exception:
                pass
            return True

        if not interactive:
            print("\n[FAIL] No active session found.")
            return False

        # Interactive login
        success = await browser.ensure_login()
        if success:
            print("\n[SUCCESS] Authentication saved! Your future runs will use this session automatically.")
            return True
        else:
            print("\n[ERROR] Login could not be completed.")
            return False

    finally:
        print("[INFO] Closing browser window...")
        await browser.sleep(2.0, 3.0)
        await browser.stop()


if __name__ == "__main__":
    asyncio.run(run_auth_check(interactive=True))
