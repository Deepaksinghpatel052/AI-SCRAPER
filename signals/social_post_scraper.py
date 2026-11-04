import asyncio

from playwright.async_api import async_playwright

from config.settings import SOCIAL_POSTS_LIMIT, SOCIAL_SCRAPE_DELAY_SECONDS


class SocialPostScraper:
    """
    Best-effort scraper for public Facebook Page / Instagram profile posts.

    Unauthenticated: reads only what's already visible on the public page.
    No login, no CAPTCHA bypass, no proxy rotation. This is against
    Facebook's and Instagram's Terms of Service — that's a known,
    deliberately-accepted tradeoff (see the plan doc), not an oversight.

    Both platforms limit what's visible without logging in — Instagram
    especially, which often shows only a handful of posts (or none) to a
    logged-out visitor — and their page markup changes without notice, so
    this can return partial or empty results and may need selector updates
    over time. On any failure it returns [] rather than raising, matching
    this project's other checkers (TechChecker, SocialChecker).

    Usage: call start() once, reuse the instance across every lead, then
    close() when done — one shared browser, not one per lead.
    """

    def __init__(self):
        self._playwright = None
        self._browser = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)

    async def close(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def get_facebook_posts(self, url: str) -> list:
        return await self._scrape(url, self._extract_facebook_posts)

    async def get_instagram_posts(self, url: str) -> list:
        return await self._scrape(url, self._extract_instagram_posts)

    async def _scrape(self, url: str, extractor) -> list:
        if not url or not self._browser:
            return []

        page = None
        try:
            page = await self._browser.new_page()
            await page.goto(url, timeout=20000, wait_until="domcontentloaded")
            await page.wait_for_timeout(2000)  # let lazily-loaded content settle
            posts = await extractor(page)
            return posts[:SOCIAL_POSTS_LIMIT]
        except Exception:
            # Blocked, walled behind a login prompt, selector no longer
            # matches, timed out — any of these are expected outcomes here.
            return []
        finally:
            if page:
                await page.close()
            # Basic politeness between profile visits — not evasion, just
            # not hammering the site back-to-back.
            await asyncio.sleep(SOCIAL_SCRAPE_DELAY_SECONDS)

    async def _extract_facebook_posts(self, page) -> list:
        # Facebook's public-page markup is obfuscated and changes often;
        # these are the more stable data-* attributes public posts tend to
        # carry, rather than depending on generated class names.
        texts = await page.eval_on_selector_all(
            "[data-ad-preview='message'], [data-ad-comet-preview='message']",
            "elements => elements.map(el => el.innerText)",
        )
        return [{"text": t.strip()} for t in texts if t and t.strip()]

    async def _extract_instagram_posts(self, page) -> list:
        # Logged-out Instagram typically renders only a handful of posts
        # before walling off the rest. Post images carry Instagram's own
        # auto-generated alt text (not always the real caption) — reading
        # that is what's actually available without logging in.
        alt_texts = await page.eval_on_selector_all(
            "article img[alt]",
            "elements => elements.map(el => el.getAttribute('alt'))",
        )
        return [{"text": t.strip()} for t in alt_texts if t and t.strip()]
