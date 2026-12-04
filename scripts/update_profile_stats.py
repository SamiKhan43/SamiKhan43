#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

USERNAME = "SamiKhan43"
OUTPUT = Path("assets/github-stats-card.svg")
GRAPHQL_URL = "https://api.github.com/graphql"


def request_json(url: str, payload: dict | None = None):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required to fetch contribution statistics.")

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "SamiKhan43-profile-card",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"

    request = Request(url, data=data, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_profile():
    profile = request_json(f"https://api.github.com/users/{USERNAME}")
    repos = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?per_page=100&page={page}&type=owner"
        )
        batch = request_json(url)
        repos.extend(repo for repo in batch if not repo.get("private", False))
        if len(batch) < 100:
            break
        page += 1

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=364)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        followers { totalCount }
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          totalIssueContributions
          totalPullRequestContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
      }
    }
    """
    result = request_json(
        GRAPHQL_URL,
        {
            "query": query,
            "variables": {
                "login": USERNAME,
                "from": start.isoformat(),
                "to": end.isoformat(),
            },
        },
    )
    if result.get("errors"):
        raise RuntimeError("GitHub contribution query failed: " + str(result["errors"]))

    user = result["data"]["user"]
    if user is None:
        raise RuntimeError(f"GitHub user {USERNAME} was not found.")

    return profile, repos, user


def language_chip(x: int, y: int, name: str, color: str) -> str:
    safe_name = html.escape(name)
    width = max(76, 34 + len(name) * 7)
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="24" rx="5" '
        'fill="#111111" stroke="#303030" />'
        f'<circle cx="{x + 13}" cy="{y + 12}" r="3.5" fill="{color}" />'
        f'<text x="{x + 23}" y="{y + 16}" fill="#d4d4d4" '
        f'font-size="11" font-weight="600">{safe_name}</text>'
    )


def render(profile: dict, repos: list[dict], user: dict) -> str:
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    repo_count = len(repos)
    stars = sum(repo.get("stargazers_count") or 0 for repo in repos)
    followers = user["followers"]["totalCount"]
    total = calendar["totalContributions"]
    commits = collection["totalCommitContributions"]
    issues = collection["totalIssueContributions"]
    pull_requests = collection["totalPullRequestContributions"]
    updated = datetime.now(timezone.utc).strftime("%b %d, %Y").upper()

    colors = ["#202020", "#454545", "#777777", "#aaaaaa", "#ededed"]
    weeks = calendar["weeks"]
    cells = []
    month_labels = []
    previous_month = None
    x_start, y_start, cell, gap = 34, 239, 10, 4

    for week_index, week in enumerate(weeks[-53:]):
        for day in week["contributionDays"]:
            day_date = date.fromisoformat(day["date"])
            count = day["contributionCount"]
            level = 0 if count == 0 else min(4, 1 + (count - 1) // 4)
            x = x_start + week_index * (cell + gap)
            y = y_start + ((day_date.weekday() + 1) % 7) * (cell + gap)
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                f'rx="2" fill="{colors[level]}">'
                f'<title>{day_date.isoformat()}: {count} contributions</title></rect>'
            )
            if day_date.month != previous_month and day_date.day <= 7:
                month_labels.append(
                    f'<text x="{x}" y="228" fill="#777777" font-size="10">'
                    f'{day_date.strftime("%b")}</text>'
                )
                previous_month = day_date.month

    language_colors = {
        "Python": "#3572A5",
        "HTML": "#e34c26",
        "JavaScript": "#f1e05a",
        "C++": "#f34b7d",
        "CSS": "#563d7c",
        "TypeScript": "#3178c6",
        "Shell": "#89e051",
    }
    languages = Counter(repo["language"] for repo in repos if repo.get("language"))
    chips = []
    x = 34
    for name, _ in languages.most_common(3):
        chips.append(language_chip(x, 337, name, language_colors.get(name, "#bdbdbd")))
        x += max(76, 34 + len(name) * 7) + 8

    metrics = [
        ("PUBLIC CONTRIBUTIONS", total),
        ("COMMITS", commits),
        ("PULL REQUESTS", pull_requests),
        ("ISSUES", issues),
    ]
    metric_svg = []
    for index, (label, value) in enumerate(metrics):
        x = 34 + index * 194
        metric_svg.append(
            f'<text x="{x}" y="91" fill="#858585" font-size="10" '
            f'font-weight="600" letter-spacing="1.1">{label}</text>'
            f'<text x="{x}" y="127" fill="#f0f0f0" font-size="29" '
            f'font-weight="700">{value:,}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="375" viewBox="0 0 820 375" role="img" aria-labelledby="title desc">
  <title id="title">Samiullah's GitHub activity and statistics</title>
  <desc id="desc">Contributions over the last year, commits, pull requests, issues, public repositories, stars, followers, and top languages.</desc>
  <rect x="0.5" y="0.5" width="819" height="374" rx="10" fill="#0a0a0a" stroke="#2a2a2a" />
  <rect x="0" y="0" width="4" height="375" rx="2" fill="#f0f0f0" />
  <text x="28" y="39" fill="#ffffff" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="18" font-weight="700">GitHub Activity</text>
  <text x="792" y="38" fill="#777777" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="10" text-anchor="end">@SamiKhan43 · UPDATED {updated}</text>
  <line x1="28" y1="56" x2="792" y2="56" stroke="#2a2a2a" />
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif">{''.join(metric_svg)}</g>
  <line x1="28" y1="151" x2="792" y2="151" stroke="#2a2a2a" />
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="10">
    <text x="34" y="174" fill="#858585">PUBLIC REPOS <tspan fill="#e6e6e6" font-weight="700">{repo_count}</tspan></text>
    <text x="230" y="174" fill="#858585">STARS <tspan fill="#e6e6e6" font-weight="700">{stars}</tspan></text>
    <text x="390" y="174" fill="#858585">FOLLOWERS <tspan fill="#e6e6e6" font-weight="700">{followers}</tspan></text>
    <text x="792" y="174" fill="#777777" text-anchor="end">LAST 365 DAYS</text>
  </g>
  <text x="34" y="210" fill="#e6e6e6" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="12" font-weight="600">Contribution activity</text>
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif">{''.join(month_labels)}</g>
  <g>{''.join(cells)}</g>
  <g font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="9" fill="#777777">
    <text x="34" y="357">Less</text>
    <rect x="61" y="347" width="10" height="10" rx="2" fill="#202020" />
    <rect x="75" y="347" width="10" height="10" rx="2" fill="#454545" />
    <rect x="89" y="347" width="10" height="10" rx="2" fill="#777777" />
    <rect x="103" y="347" width="10" height="10" rx="2" fill="#aaaaaa" />
    <rect x="117" y="347" width="10" height="10" rx="2" fill="#ededed" />
    <text x="133" y="357">More</text>
    <text x="792" y="357" text-anchor="end">Top languages: {', '.join(html.escape(name) for name, _ in languages.most_common(3)) or '—'}</text>
  </g>
  <text x="792" y="369" fill="#555555" font-family="'Segoe UI',Ubuntu,Arial,sans-serif" font-size="8" text-anchor="end">Generated with GitHub Actions · GitHub contribution data</text>
</svg>
'''


def main():
    profile, repos, user = fetch_profile()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(profile, repos, user), encoding="utf-8")


if __name__ == "__main__":
    main()
