"""Verify a candidate's claimed skills against their public GitHub activity."""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.services.skills import extract_skills_from_text, normalize_skills

logger = logging.getLogger(__name__)

_GITHUB_URL_RE = re.compile(r"github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))(?![A-Za-z0-9-])", re.I)
_RESERVED = {"orgs", "features", "about", "pricing", "login", "join", "topics", "collections", "sponsors"}


def find_github_username(text: str) -> str | None:
    for m in _GITHUB_URL_RE.finditer(text):
        user = m.group(1)
        if user.lower() not in _RESERVED:
            return user
    return None


def research_github(username: str | None, claimed_skills: list[str],
                    client: httpx.Client | None = None) -> dict:
    """Return a structured research report. Never raises: failures are reported in the dict."""
    report: dict = {"source": "github", "username": username, "status": "skipped"}
    settings = get_settings()
    if not username:
        report["note"] = "No GitHub profile link found in resume."
        return report
    if not settings.enable_github_research:
        report["note"] = "GitHub research disabled by configuration."
        return report

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ai-resume-screener"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    own_client = client is None
    client = client or httpx.Client(base_url="https://api.github.com", headers=headers, timeout=8)
    try:
        user_resp = client.get(f"/users/{username}")
        if user_resp.status_code == 404:
            return {**report, "status": "not_found", "note": "GitHub user does not exist."}
        user_resp.raise_for_status()
        repos_resp = client.get(f"/users/{username}/repos", params={"per_page": 100, "sort": "pushed"})
        repos_resp.raise_for_status()
        user, repos = user_resp.json(), repos_resp.json()
    except httpx.HTTPError as exc:
        logger.warning("GitHub research failed for %s: %s", username, exc)
        return {**report, "status": "error", "note": f"GitHub API error: {exc}"}
    finally:
        if own_client:
            client.close()

    own_repos = [r for r in repos if not r.get("fork")]
    languages = Counter(r["language"] for r in own_repos if r.get("language"))
    corpus = " ".join(
        f"{r.get('name', '')} {r.get('description') or ''} {' '.join(r.get('topics') or [])} {r.get('language') or ''}"
        for r in own_repos
    ).replace("-", " ")
    evidenced = set(extract_skills_from_text(corpus)) | set(normalize_skills(list(languages)))
    claimed = normalize_skills(claimed_skills)
    verified = [s for s in claimed if s in evidenced]

    last_push = max((r.get("pushed_at") or "" for r in own_repos), default="")
    days_since_push = None
    if last_push:
        pushed = datetime.fromisoformat(last_push.replace("Z", "+00:00"))
        days_since_push = (datetime.now(timezone.utc) - pushed).days

    return {
        **report,
        "status": "ok",
        "profile_url": user.get("html_url"),
        "public_repos": user.get("public_repos", 0),
        "followers": user.get("followers", 0),
        "original_repos": len(own_repos),
        "top_languages": [lang for lang, _ in languages.most_common(5)],
        "verified_skills": verified,
        "unverified_skills": [s for s in claimed if s not in evidenced],
        "days_since_last_push": days_since_push,
        "top_repos": [
            {"name": r["name"], "stars": r.get("stargazers_count", 0), "url": r.get("html_url")}
            for r in sorted(own_repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)[:3]
        ],
    }


def summarize_research(report: dict) -> str:
    if report.get("status") != "ok":
        return report.get("note", "No research performed.")
    v, u = report["verified_skills"], report["unverified_skills"]
    activity = (f"last push {report['days_since_last_push']} days ago"
                if report.get("days_since_last_push") is not None else "no recent activity")
    return (f"GitHub @{report['username']}: {report['original_repos']} original repos, "
            f"top languages {', '.join(report['top_languages']) or 'n/a'}, {activity}. "
            f"Skills evidenced on GitHub: {', '.join(v) or 'none'}. "
            f"Not evidenced: {', '.join(u) or 'none'}.")
