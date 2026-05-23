import math
import os
import time
from datetime import datetime, timedelta, timezone

import requests

GITHUB_API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
AI_KEYWORDS = [
    "ai",
    "machine-learning",
    "deep-learning",
    "llm",
    "artificial-intelligence",
    "nlp",
]
MAX_OR_BRANCHES = 5  # GitHub Search rejects queries with too many OR branches


def _token() -> str | None:
    return os.getenv("GITHUB_TOKEN")


def _headers() -> dict:
    h = dict(HEADERS)
    token = _token()
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _api_get(url: str, params: dict | None = None, timeout: int = 30) -> requests.Response:
    """GET request with rate-limit handling: retry on 403/429 with backoff."""
    for attempt in range(3):
        resp = requests.get(
            url, headers=_headers(), params=params, timeout=timeout
        )
        if resp.status_code == 401 and _token():
            # Bad token — retry anonymously
            resp = requests.get(url, headers=HEADERS, params=params, timeout=timeout)
        if resp.status_code in (403, 429):
            wait = 2 ** attempt * 10
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp
    resp.raise_for_status()
    return resp


def _search_repos(
    query: str, sort: str = "stars", per_page: int = 10
) -> list[dict]:
    url = f"{GITHUB_API}/search/repositories"
    resp = _api_get(
        url, params={"q": query, "sort": sort, "order": "desc", "per_page": per_page}
    )
    return resp.json().get("items", [])


def _heat_score(repo: dict) -> float:
    stars = repo.get("stargazers_count", 0)
    created = datetime.fromisoformat(
        repo.get("created_at", "").replace("Z", "+00:00")
    )
    days = max((datetime.now(timezone.utc) - created).days, 1)
    velocity = stars / days
    return velocity + math.log10(stars + 1)


def _batched_search(keywords: list[str], qualifier: str) -> list[dict]:
    """Search with keywords split across multiple API calls."""
    date_cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).strftime(
        "%Y-%m-%d"
    )
    results: dict[int, dict] = {}
    for i in range(0, len(keywords), MAX_OR_BRANCHES):
        batch = keywords[i : i + MAX_OR_BRANCHES]
        parts = [f"{kw} {qualifier}:>{date_cutoff}" for kw in batch]
        query = " OR ".join(parts)
        for repo in _search_repos(query):
            rid = repo["id"]
            if rid not in results:
                results[rid] = repo
        if i + MAX_OR_BRANCHES < len(keywords):
            time.sleep(2)  # Spacing between calls to avoid rate limits
    return list(results.values())


def fetch_top_repos(top_n: int = 5) -> list[dict]:
    """Fetch top N trending AI repos from GitHub."""
    new_repos = _batched_search(AI_KEYWORDS, "created")
    time.sleep(2)
    active_repos = _batched_search(AI_KEYWORDS, "pushed")

    seen: dict[int, dict] = {}
    for repo in new_repos:
        rid = repo["id"]
        seen[rid] = repo
        repo["_heat"] = _heat_score(repo)
        repo["_source"] = "new"

    for repo in active_repos:
        rid = repo["id"]
        if rid not in seen:
            repo["_heat"] = _heat_score(repo)
            repo["_source"] = "active"
            seen[rid] = repo

    ranked = sorted(
        seen.values(), key=lambda r: r["_heat"], reverse=True
    )
    return ranked[:top_n]


def fetch_readme(repo_full_name: str) -> str | None:
    """Fetch README content for a repository."""
    url = f"{GITHUB_API}/repos/{repo_full_name}/readme"
    resp = _api_get(url)
    if resp.status_code == 404:
        return None
    data = resp.json()
    download_url = data.get("download_url")
    if not download_url:
        return None
    content_resp = requests.get(download_url, timeout=30)
    content_resp.raise_for_status()
    text = content_resp.text
    if len(text) > 8000:
        text = text[:8000] + "\n\n... (truncated)"
    return text
