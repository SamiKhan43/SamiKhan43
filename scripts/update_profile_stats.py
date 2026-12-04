#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

USERNAME = "SamiKhan43"
OUTPUT = Path("assets/github-stats-card.svg")


def github_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "SamiKhan43-profile-card",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_profile():
    profile = github_json(f"https://api.github.com/users/{USERNAME}")
    repos = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?per_page=100&page={page}&type=owner"
        )
        batch = github_json(url)
        repos.extend(repo for repo in batch if not repo.get("private", False))

        if len(batch) < 100:
            break
        page += 1

    return profile, repos


def language_chip(x: int, y: int, name: str, color: str) -> str:
    width = max(84, 36 + len(name) * 7)
    safe_name = html.escape(name)
    return f'''<rect x="{x}" y="{y}" width="{width}" height="28" rx="6" fill="#151515" stroke="#303030" />
    <circle cx="{x + 16}" cy="{y + 14}" r="4" fill="{color}" />
    <text x="{x + 28}" y="{y + 18}" fill="#d4d4d4" font-size="12" font-weight="600">{safe_name}</text>'''


def render(profile: dict, repos: list[dict]) -> str:
    repo_count = len(repos)
    stars = sum(repo.get("stargazers_count") or 0 for repo in repos)
    followers = profile.get("followers") or 0
    languages = Counter(
        repo["language"] for repo in repos if repo.get("language")
    )
    updated = datetime.now(timezone.utc).strftime("%b %d, %Y").upper()

    colors = {
        "Python": "#3572A5",
        "HTML": "#e34c26",
        "JavaScript": "#f1e05a",
        "C++": "#f34b7d",
        "CSS": "#563d7c",
        "TypeScript": "#3178c6",
        "Shell": "#89e051",
    }

    chips = []
    x = 164
    for name, _ in languages.most_common(3):
        chips.append(language_chip(x, 163, name, colors.get(name, "#bdbdbd")))
        x += max(84, 36 + len(name) * 7) + 10

    if not chips:
        chips.append(
            '<text x="164" y="181" fill="#7d7d7d" font-size="12">'
            'No language data yet</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="220" viewBox="0 0 820 220" role="img" aria-labelledby="title desc">
  <title id="title">Samiullah's GitHub statistics</title>
  <desc id="desc">Public repository count, stars, followers, and top languages.</desc>
  <rect x="0.5" y="0.5" width="819" height="219" rx="10" fill="#0a0a0a" stroke="#2a2a2a" />
  <rect x="0" y="0" width="4" height="220" rx="2" fill="#f0f0f0" />
  <text x="28" y="38" fill="#ffffff" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="18" font-weight="700">GitHub Overview</text>
  <text x="792" y="37" fill="#7d7d7d" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="11" text-anchor="end">@SamiKhan43 · UPDATED {updated}</text>
  <line x1="28" y1="55" x2="792" y2="55" stroke="#2a2a2a" />
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif">
    <text x="30" y="87" fill="#7d7d7d" font-size="10" font-weight="600" letter-spacing="1.2">PUBLIC REPOSITORIES</text>
    <text x="30" y="128" fill="#f0f0f0" font-size="32" font-weight="700">{repo_count}</text>
    <text x="290" y="87" fill="#7d7d7d" font-size="10" font-weight="600" letter-spacing="1.2">STARS ACROSS PUBLIC REPOS</text>
    <text x="290" y="128" fill="#f0f0f0" font-size="32" font-weight="700">{stars}</text>
    <text x="550" y="87" fill="#7d7d7d" font-size="10" font-weight="600" letter-spacing="1.2">FOLLOWERS</text>
    <text x="550" y="128" fill="#f0f0f0" font-size="32" font-weight="700">{followers}</text>
  </g>
  <line x1="28" y1="151" x2="792" y2="151" stroke="#2a2a2a" />
  <text x="30" y="180" fill="#7d7d7d" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="10" font-weight="600" letter-spacing="1.2">TOP LANGUAGES</text>
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif">{''.join(chips)}</g>
  <text x="790" y="207" fill="#555555" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="10" text-anchor="end">Generated with GitHub Actions · no external stats service</text>
</svg>
'''


def main():
    profile, repos = fetch_profile()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(profile, repos), encoding="utf-8")


if __name__ == "__main__":
    main()
