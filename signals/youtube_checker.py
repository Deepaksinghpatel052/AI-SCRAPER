import re

import aiohttp

from config.settings import YOUTUBE_API_KEY, SOCIAL_POSTS_LIMIT

API_BASE = "https://www.googleapis.com/youtube/v3"


class YouTubeChecker:
    """
    Fetches a business's most recent YouTube uploads via the official
    YouTube Data API v3 — the one platform in this add-on with a fully
    public, ToS-compliant way to read another channel's content (no login,
    no scraping, just the public API).
    """

    async def check(self, session: aiohttp.ClientSession, channel_url: str) -> list:
        """
        Resolve a YouTube channel URL and fetch its last SOCIAL_POSTS_LIMIT
        uploads.

        Returns [] if there's no URL, no API key configured, the channel
        can't be resolved, or it has no uploads.
        """
        if not channel_url or not YOUTUBE_API_KEY:
            return []

        try:
            channel_id = await self._resolve_channel_id(session, channel_url)
            if not channel_id:
                return []

            uploads_playlist_id = await self._get_uploads_playlist(session, channel_id)
            if not uploads_playlist_id:
                return []

            return await self._get_recent_videos(session, uploads_playlist_id)

        except Exception:
            return []

    async def _resolve_channel_id(self, session: aiohttp.ClientSession, channel_url: str) -> str:
        """Handle the four URL shapes YouTube channels can appear in."""
        channel_match = re.search(r"youtube\.com/channel/([\w-]+)", channel_url)
        if channel_match:
            return channel_match.group(1)

        handle_match = re.search(r"youtube\.com/@([\w.-]+)", channel_url)
        if handle_match:
            data = await self._get(session, "channels", {
                "part": "id", "forHandle": f"@{handle_match.group(1)}",
            })
            items = data.get("items", [])
            return items[0]["id"] if items else ""

        user_match = re.search(r"youtube\.com/user/([\w-]+)", channel_url)
        if user_match:
            data = await self._get(session, "channels", {
                "part": "id", "forUsername": user_match.group(1),
            })
            items = data.get("items", [])
            return items[0]["id"] if items else ""

        # /c/customname (and anything else) isn't directly resolvable via the
        # API anymore — best-effort fallback via channel search.
        custom_match = re.search(r"youtube\.com/c/([\w-]+)", channel_url)
        slug = custom_match.group(1) if custom_match else channel_url
        data = await self._get(session, "search", {
            "part": "snippet", "q": slug, "type": "channel", "maxResults": 1,
        })
        items = data.get("items", [])
        return items[0]["snippet"]["channelId"] if items else ""

    async def _get_uploads_playlist(self, session: aiohttp.ClientSession, channel_id: str) -> str:
        data = await self._get(session, "channels", {"part": "contentDetails", "id": channel_id})
        items = data.get("items", [])
        if not items:
            return ""
        return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    async def _get_recent_videos(self, session: aiohttp.ClientSession, playlist_id: str) -> list:
        data = await self._get(session, "playlistItems", {
            "part": "snippet",
            "playlistId": playlist_id,
            "maxResults": SOCIAL_POSTS_LIMIT,
        })
        videos = []
        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            videos.append({
                "title":        snippet.get("title", ""),
                "description":  snippet.get("description", "")[:300],
                "published_at": snippet.get("publishedAt", ""),
            })
        return videos

    async def _get(self, session: aiohttp.ClientSession, endpoint: str, params: dict) -> dict:
        params = {**params, "key": YOUTUBE_API_KEY}
        async with session.get(
            f"{API_BASE}/{endpoint}", params=params,
            timeout=aiohttp.ClientTimeout(total=10),
        ) as response:
            return await response.json()
