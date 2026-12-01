"""Reddit scraper — dual-mode.

Mode 1 (default, nol kredensial): RSS feed  /r/{sub}/{sort}.rss
Mode 2 (opsional, lebih kaya):    OAuth app-only -> oauth.reddit.com

Endpoint .json anonim sudah diblokir Reddit (HTTP 403) sejak 2025.
RSS masih terbuka dan cukup untuk MVP (title, body excerpt, author, tanggal).
RSS tidak membawa score/num_comments — isi 0; upgrade ke OAuth untuk itu.
"""
import asyncio
import html
import re
from datetime import datetime, timezone

import feedparser
import httpx

from app.config import settings
from app.models.pain_point import PainPoint

RSS_URL = "https://www.reddit.com/r/{sub}/{sort}.rss"
OAUTH_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
OAUTH_API = "https://oauth.reddit.com/r/{sub}/{sort}"
RSS_MAX_LIMIT = 25  # cap dari Reddit

_TAG_RE = re.compile(r"<[^>]+>")
_ID_RE = re.compile(r"/comments/([a-z0-9]+)")


def _clean(text: str) -> str:
    if not text:
        return ""
    return _TAG_RE.sub(" ", html.unescape(text)).strip()


def _parse_dt(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def _post_id(url: str) -> str:
    m = _ID_RE.search(url or "")
    return m.group(1) if m else url


def _match(text: str, keywords: list[str] | None) -> bool:
    if not keywords:
        return True
    low = text.lower()
    return any(k.lower() in low for k in keywords)


# ---------- Mode 1: RSS ----------

async def _fetch_rss(client: httpx.AsyncClient, sub: str, sort: str, limit: int) -> str:
    r = await client.get(
        RSS_URL.format(sub=sub, sort=sort),
        params={"limit": min(limit, RSS_MAX_LIMIT)},
        headers={"User-Agent": settings.reddit_user_agent},
    )
    r.raise_for_status()
    return r.text


def _rss_to_points(sub: str, xml_text: str, keywords: list[str] | None) -> list[PainPoint]:
    feed = feedparser.parse(xml_text)
    out: list[PainPoint] = []
    for e in feed.entries:
        title = _clean(getattr(e, "title", ""))
        body = _clean(getattr(e, "summary", "") or getattr(e, "description", ""))
        link = getattr(e, "link", "")
        author = getattr(e, "author", None)
        if author:
            author = author.replace("/u/", "u/")
        if not _match(f"{title}\n{body}", keywords):
            continue
        out.append(
            PainPoint(
                source="reddit",
                source_id=_post_id(link),
                subreddit=sub,
                title=title,
                body=body,
                url=link,
                score=0,
                num_comments=0,
                created_utc=_parse_dt(
                    getattr(e, "updated", "") or getattr(e, "published", "")
                ),
                author=author,
            )
        )
    return out


# ---------- Mode 2: OAuth app-only ----------

async def _get_oauth_token(client: httpx.AsyncClient) -> str | None:
    if not (settings.reddit_client_id and settings.reddit_client_secret):
        return None
    r = await client.post(
        OAUTH_TOKEN_URL,
        data={"grant_type": "client_credentials"},
        auth=(settings.reddit_client_id, settings.reddit_client_secret),
        headers={"User-Agent": settings.reddit_user_agent},
    )
    r.raise_for_status()
    return r.json().get("access_token")


async def _fetch_oauth(
    client: httpx.AsyncClient, token: str, sub: str, sort: str, limit: int
) -> dict:
    r = await client.get(
        OAUTH_API.format(sub=sub, sort=sort),
        params={"limit": limit, "raw_json": 1},
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": settings.reddit_user_agent,
        },
    )
    r.raise_for_status()
    return r.json()


def _oauth_to_points(sub: str, payload: dict, keywords: list[str] | None) -> list[PainPoint]:
    out: list[PainPoint] = []
    for child in payload.get("data", {}).get("children", []):
        d = child.get("data", {})
        title = d.get("title", "")
        body = d.get("selftext", "")
        if not _match(f"{title}\n{body}", keywords):
            continue
        out.append(
            PainPoint(
                source="reddit",
                source_id=str(d.get("id", "")),
                subreddit=sub,
                title=title,
                body=body,
                url=f"https://reddit.com{d.get('permalink', '')}",
                score=int(d.get("score", 0)),
                num_comments=int(d.get("num_comments", 0)),
                created_utc=datetime.fromtimestamp(
                    float(d.get("created_utc", 0)), tz=timezone.utc
                ),
                author=d.get("author"),
            )
        )
    return out


# ---------- Orchestrator ----------

async def scrape_subreddits(
    subreddits: list[str],
    keywords: list[str] | None = None,
    limit_per_sub: int = 25,
    sort: str = "hot",
    mode: str = "auto",
) -> list[PainPoint]:
    """mode: 'auto' (OAuth bila creds ada, else RSS) | 'rss' | 'oauth'."""
    headers = {"User-Agent": settings.reddit_user_agent}
    points: list[PainPoint] = []

    async with httpx.AsyncClient(
        timeout=25.0, follow_redirects=True, headers=headers
    ) as client:
        token: str | None = None
        use_oauth = mode == "oauth" or (
            mode == "auto"
            and bool(settings.reddit_client_id and settings.reddit_client_secret)
        )
        if use_oauth:
            try:
                token = await _get_oauth_token(client)
            except Exception as exc:  # noqa: BLE001
                print(f"[reddit] OAuth gagal ({exc}) -> fallback RSS")
                token = None

        if token:
            print("[reddit] mode=OAUTH (oauth.reddit.com)")
            tasks = [
                _fetch_oauth(client, token, s, sort, limit_per_sub) for s in subreddits
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for sub, res in zip(subreddits, results):
                if isinstance(res, Exception):
                    print(f"[reddit] {sub} gagal: {res}")
                    continue
                pts = _oauth_to_points(sub, res, keywords)
                print(f"[reddit] {sub}: {len(pts)} post")
                points.extend(pts)
        else:
            print("[reddit] mode=RSS (nol kredensial)")
            tasks = [
                _fetch_rss(client, s, sort, limit_per_sub) for s in subreddits
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for sub, res in zip(subreddits, results):
                if isinstance(res, Exception):
                    print(f"[reddit] {sub} gagal: {res}")
                    continue
                pts = _rss_to_points(sub, res, keywords)
                print(f"[reddit] {sub}: {len(pts)} post")
                points.extend(pts)

    seen: set[str] = set()
    uniq: list[PainPoint] = []
    for p in points:
        if not p.source_id or p.source_id in seen:
            continue
        seen.add(p.source_id)
        uniq.append(p)
    return uniq
