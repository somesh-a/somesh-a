#!/usr/bin/env python3
"""
Animated GitHub Profile SVG Card Renderer for Someshwaran Arumugam (@somesh-a).

Features:
- Embeds optimized local portrait (profile/assets/avatar.jpg) as a base64 data URI
  with animated multi-color bezel rings in header.svg and intro-chat.svg.
- Queries GitHub GraphQL API using GITHUB_TOKEN for live profile metrics.
- Falls back cleanly to clearly labelled sample data when no token is available.
- Embeds per-card subsetted WOFF2 fonts (Space Grotesk, Inter, JetBrains Mono)
  using fontTools + brotli so SVGs render identically inside GitHub's camo proxy.
- Full GPU-friendly SVG/CSS animations across all cards, with STATIC=1 and
  @media (prefers-reduced-motion: reduce) support.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import io
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    from fontTools.subset import Options, Subsetter, load_font, save_font  # type: ignore

    HAS_FONTTOOLS = True
except ImportError:
    HAS_FONTTOOLS = False

ROOT_DIR = Path(__file__).resolve().parent.parent
PROFILE_DIR = Path(__file__).resolve().parent
CARDS_DIR = PROFILE_DIR / "cards"
FONTS_DIR = PROFILE_DIR / "fonts"
ASSETS_DIR = PROFILE_DIR / "assets"
AVATAR_PATH = ASSETS_DIR / "avatar.jpg"
ICONS_PATH = PROFILE_DIR / "icons.json"

PALETTE = {
    "bg": "#0F1012",
    "surface": "#16181C",
    "surface_alt": "#1D2026",
    "border": "#282C36",
    "border_soft": "#1F232B",
    "text": "#F4F5F7",
    "text_soft": "#C5CAD4",
    "muted": "#8F96A3",
    "tangerine": "#FF8A3D",
    "butter": "#FFD45C",
    "sage": "#8FD694",
    "blush": "#FF9EB1",
}

PROFILE = {
    "name": "Someshwaran Arumugam",
    "username": "somesh-a",
    "degree": "B.Tech in Artificial Intelligence & Data Science",
    "grad_year": "2025",
    "tenure": "2021–2025",
    "college": "Gnanamani College of Technology, Namakkal",
    "location": "Thanjavur, Tamil Nadu, India",
    "roles": ["AI Engineer", "Data Scientist", "Data Analyst"],
    "learning": [
        "Generative AI",
        "LLMs",
        "AI Agents",
        "Cloud AI",
        "AI Application Development",
    ],
    "email": "asomesh72@gmail.com",
    "github_url": "https://github.com/somesh-a",
    "linkedin_url": "https://www.linkedin.com/in/somesh-waran-a-a34457273",
    "linkedin_handle": "somesh-waran-a-a34457273",
}

PROJECTS = [
    {
        "file": "project-airline.svg",
        "num": "01",
        "title": "Airline Passenger Analysis",
        "accent": PALETTE["tangerine"],
        "summary": [
            "Analysed passenger trends, airline",
            "performance, flight delays, and revenue",
            "KPIs with interactive executive dashboards.",
        ],
        "stack": ["Python", "Pandas", "NumPy", "Power BI", "Tableau"],
        "visual": "bars",
    },
    {
        "file": "project-attrition.svg",
        "num": "02",
        "title": "Employee Attrition Prediction",
        "accent": PALETTE["butter"],
        "summary": [
            "Developed an ML attrition prediction",
            "pipeline comparing Logistic Regression,",
            "Random Forest, and Decision Trees.",
        ],
        "stack": ["Python", "Scikit-learn", "Logistic Reg", "Random Forest"],
        "visual": "tree",
    },
    {
        "file": "project-walmart.svg",
        "num": "03",
        "title": "Walmart Sales Forecasting",
        "accent": PALETTE["sage"],
        "summary": [
            "Analysed historical sales trends and",
            "built demand forecasting & inventory",
            "insights across store departments.",
        ],
        "stack": ["Python", "SQL", "ARIMA", "Prophet", "Power BI"],
        "visual": "forecast",
    },
    {
        "file": "project-ipl.svg",
        "num": "04",
        "title": "IPL 2023 Stats Tracker",
        "accent": PALETTE["blush"],
        "summary": [
            "Created an interactive cricket statistics",
            "dashboard tracking team, batting, and",
            "bowling metrics from live data feeds.",
        ],
        "stack": ["Tableau", "Data Feeds", "Visual Analytics"],
        "visual": "radar",
    },
]

TROPHY_ITEMS = [
    {
        "badge": "2ND PRIZE",
        "title": "Paper Presentation",
        "sub": "Technical Symposium Award",
        "color": PALETTE["butter"],
        "kind": "medal",
    },
    {
        "badge": "3RD PRIZE",
        "title": "Chatbot Development",
        "sub": "Conversational AI Competition",
        "color": PALETTE["tangerine"],
        "kind": "medal",
    },
    {
        "badge": "3RD PRIZE",
        "title": "Homepage Designing",
        "sub": "Web UI Design Contest",
        "color": PALETTE["blush"],
        "kind": "medal",
    },
    {
        "badge": "ACTIVE",
        "title": "Tech & Coding Workshops",
        "sub": "Hands-on Participation",
        "color": PALETTE["sage"],
        "kind": "trophy",
    },
    {
        "badge": "MICROSOFT",
        "title": "Azure AI Doc Intel",
        "sub": "Document Intelligence Cert",
        "color": PALETTE["tangerine"],
        "kind": "cert",
    },
    {
        "badge": "MICROSOFT",
        "title": "Azure AI Language",
        "sub": "NLP & Language Services Cert",
        "color": PALETTE["butter"],
        "kind": "cert",
    },
    {
        "badge": "EDUREKA × PWC",
        "title": "BI Internship Cert",
        "sub": "With PwC Academy Certification",
        "color": PALETTE["sage"],
        "kind": "cert",
    },
    {
        "badge": "WORKSHOP",
        "title": "ChatGPT & AI Tools",
        "sub": "Applied Prompting & Workflows",
        "color": PALETTE["blush"],
        "kind": "cert",
    },
]

COMPETITIVE_PROFILES = [
    {
        "file": "cp-leetcode.svg",
        "platform": "leetcode",
        "name": "LeetCode",
        "color": PALETTE["tangerine"],
        "placeholder_url": "leetcode.com/u/YOUR_HANDLE",
        "metric_labels": ["Problems Solved", "Contest Rating", "Global Rank"],
    },
    {
        "file": "cp-codechef.svg",
        "platform": "codechef",
        "name": "CodeChef",
        "color": PALETTE["butter"],
        "placeholder_url": "codechef.com/users/YOUR_HANDLE",
        "metric_labels": ["Rating", "Star Tier", "Problems Solved"],
    },
    {
        "file": "cp-geeksforgeeks.svg",
        "platform": "geeksforgeeks",
        "name": "GeeksforGeeks",
        "color": PALETTE["sage"],
        "placeholder_url": "geeksforgeeks.org/user/YOUR_HANDLE",
        "metric_labels": ["Coding Score", "Problems Solved", "Monthly Rank"],
    },
    {
        "file": "cp-hackerrank.svg",
        "platform": "hackerrank",
        "name": "HackerRank",
        "color": PALETTE["blush"],
        "placeholder_url": "hackerrank.com/profile/YOUR_HANDLE",
        "metric_labels": ["Badges", "Certificates", "SQL / Python Stars"],
    },
]

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    createdAt
    followers {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    pullRequests {
      totalCount
    }
    issues {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def esc(value: Any) -> str:
    """Escape text safely for XML/SVG."""
    return html.escape(str(value), quote=True)


def load_icons() -> dict[str, Any]:
    with ICONS_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_avatar_data_uri() -> str:
    """Load profile/assets/avatar.jpg as a base64 JPEG data URI for SVG embedding."""
    if not AVATAR_PATH.exists():
        return ""
    raw = AVATAR_PATH.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def render_icon(paths: list[str], x: float, y: float, size: float, color: str) -> str:
    """Render a 24x24 vector icon scaled and positioned at (x, y)."""
    scale = size / 24.0
    path_tags = "".join(f'<path d="{esc(d)}" fill="{color}"/>' for d in paths)
    return f'<g transform="translate({x:.2f},{y:.2f}) scale({scale:.4f})">{path_tags}</g>'


class FontEmbedder:
    """Subsets local OFL TTF fonts to WOFF2 base64 @font-face CSS per SVG."""

    FONT_SPECS = [
        ("Space Grotesk", 700, "SpaceGrotesk-Bold.ttf"),
        ("Inter", 400, "Inter-Regular.ttf"),
        ("Inter", 600, "Inter-SemiBold.ttf"),
        ("Inter", 700, "Inter-Bold.ttf"),
        ("JetBrains Mono", 400, "JetBrainsMono-Regular.ttf"),
        ("JetBrains Mono", 700, "JetBrainsMono-Bold.ttf"),
    ]

    def __init__(self, fonts_dir: Path) -> None:
        self.fonts_dir = fonts_dir
        self._cache: dict[tuple[str, str], str] = {}
        self.available = HAS_FONTTOOLS and all(
            (fonts_dir / spec[2]).exists() for spec in self.FONT_SPECS
        )

    def build_font_face_css(self, svg_body: str) -> str:
        if not self.available:
            return ""
        plain = re.sub(r"<[^>]+>", " ", svg_body)
        plain = html.unescape(plain)
        chars = "".join(
            sorted(set(plain + "0123456789%+-.,:/@()[]·—–&|# "))
        )
        rules: list[str] = []
        for family, weight, filename in self.FONT_SPECS:
            b64 = self._subset_base64(filename, chars)
            if b64:
                rules.append(
                    f"@font-face{{"
                    f"font-family:'{family}';"
                    f"font-style:normal;"
                    f"font-weight:{weight};"
                    f"font-display:swap;"
                    f"src:url(data:font/woff2;base64,{b64}) format('woff2');"
                    f"}}"
                )
        return "".join(rules)

    def _subset_base64(self, filename: str, chars: str) -> str:
        key = (filename, chars)
        if key in self._cache:
            return self._cache[key]
        font_path = self.fonts_dir / filename
        if not font_path.exists():
            return ""
        options = Options()
        options.flavor = "woff2"
        options.desubroutinize = True
        options.drop_tables += ["DSIG"]
        font = load_font(str(font_path), options)
        subsetter = Subsetter(options)
        subsetter.populate(text=chars)
        subsetter.subset(font)
        buf = io.BytesIO()
        save_font(font, buf, options)
        encoded = base64.b64encode(buf.getvalue()).decode("ascii")
        self._cache[key] = encoded
        return encoded


def build_sample_github_data(username: str, reason: str) -> dict[str, Any]:
    """Generate clearly labelled sample data when GITHUB_TOKEN is unavailable."""
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start = start - dt.timedelta(days=(start.weekday() + 1) % 7)
    weeks: list[dict[str, Any]] = []
    cur = start
    idx = 0
    while cur <= today:
        days = []
        for wd in range(7):
            if cur > today:
                break
            wave = (
                math.sin(idx * 0.27)
                + math.cos(idx * 0.11 + wd * 0.7)
                + (1.2 if wd in (1, 2, 4, 5) else 0.1)
            )
            if idx % 17 == 0:
                count = 0
            elif wave > 1.8:
                count = 7
            elif wave > 1.0:
                count = 4
            elif wave > 0.2:
                count = 2
            else:
                count = 1 if idx % 3 != 0 else 0
            days.append(
                {
                    "date": cur.isoformat(),
                    "contributionCount": count,
                    "weekday": wd,
                }
            )
            cur += dt.timedelta(days=1)
            idx += 1
        weeks.append({"contributionDays": days})

    all_days = [d for w in weeks for d in w["contributionDays"]]
    total_contribs = sum(d["contributionCount"] for d in all_days)
    cur_streak, cur_range, best_streak, best_range = compute_streaks(all_days)
    return {
        "is_sample": True,
        "sample_reason": reason,
        "login": username,
        "created_at": "2022-01-01T00:00:00Z",
        "created_year": "2022",
        "followers": 12,
        "public_repos": 14,
        "stars": 18,
        "commits": max(total_contribs - 32, 120),
        "prs": 19,
        "issues": 8,
        "total_contributions": total_contribs,
        "current_streak": cur_streak,
        "current_streak_range": cur_range,
        "longest_streak": best_streak,
        "longest_streak_range": best_range,
        "languages": [
            {"name": "Python", "pct": 48.2, "color": PALETTE["tangerine"]},
            {"name": "Jupyter Notebook", "pct": 24.6, "color": PALETTE["butter"]},
            {"name": "SQL", "pct": 14.1, "color": PALETTE["sage"]},
            {"name": "HTML / CSS", "pct": 7.8, "color": PALETTE["blush"]},
            {"name": "Shell / YAML", "pct": 5.3, "color": "#8E96A8"},
        ],
        "weeks": weeks,
        "all_days": all_days,
    }


def fmt_short_date(iso_date: str) -> str:
    if not iso_date:
        return "—"
    d = dt.date.fromisoformat(iso_date[:10])
    return d.strftime("%b %d")


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, str, int, str]:
    if not days:
        return 0, "No data", 0, "No data"

    best_len = 0
    best_start = ""
    best_end = ""
    run_len = 0
    run_start = ""
    for d in days:
        if d["contributionCount"] > 0:
            if run_len == 0:
                run_start = d["date"]
            run_len += 1
            if run_len >= best_len:
                best_len = run_len
                best_start = run_start
                best_end = d["date"]
        else:
            run_len = 0

    cur_len = 0
    cur_end = ""
    cur_start = ""
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        if cur_len == 0:
            cur_end = days[idx]["date"]
        cur_start = days[idx]["date"]
        cur_len += 1
        idx -= 1

    cur_range = (
        f"{fmt_short_date(cur_start)} – {fmt_short_date(cur_end)}"
        if cur_len > 0
        else "No active streak"
    )
    best_range = (
        f"{fmt_short_date(best_start)} – {fmt_short_date(best_end)}"
        if best_len > 0
        else "No streak recorded"
    )
    return cur_len, cur_range, best_len, best_range


def fetch_github_data(username: str) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token.strip():
        return build_sample_github_data(
            username, "GITHUB_TOKEN not set — showing sample preview"
        )

    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": username}}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token.strip()}",
            "Content-Type": "application/json",
            "User-Agent": "somesh-a-profile-renderer",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return build_sample_github_data(
            username, f"GraphQL unreachable ({type(exc).__name__}) — sample preview"
        )

    if body.get("errors") or not body.get("data", {}).get("user"):
        return build_sample_github_data(
            username, "GraphQL returned error/missing user — sample preview"
        )

    user = body["data"]["user"]
    repos = user["repositories"]
    nodes = repos.get("nodes") or []
    total_stars = sum(n.get("stargazerCount", 0) for n in nodes)

    lang_sizes: dict[str, int] = {}
    for repo in nodes:
        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            name = edge["node"]["name"]
            lang_sizes[name] = lang_sizes.get(name, 0) + int(edge.get("size", 0))

    total_lang_bytes = sum(lang_sizes.values())
    palette_cycle = [
        PALETTE["tangerine"],
        PALETTE["butter"],
        PALETTE["sage"],
        PALETTE["blush"],
        "#7AC7E8",
        "#B59EFF",
    ]
    sorted_langs = sorted(lang_sizes.items(), key=lambda kv: kv[1], reverse=True)
    languages: list[dict[str, Any]] = []
    if total_lang_bytes > 0:
        top = sorted_langs[:4]
        other_bytes = sum(v for _, v in sorted_langs[4:])
        for i, (lname, lbytes) in enumerate(top):
            languages.append(
                {
                    "name": lname,
                    "pct": round((lbytes / total_lang_bytes) * 100, 1),
                    "color": palette_cycle[i % len(palette_cycle)],
                }
            )
        if other_bytes > 0:
            languages.append(
                {
                    "name": "Other",
                    "pct": round((other_bytes / total_lang_bytes) * 100, 1),
                    "color": "#8E96A8",
                }
            )
    else:
        languages = [
            {"name": "No public code yet", "pct": 100.0, "color": PALETTE["muted"]}
        ]

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal.get("weeks") or []
    all_days = [d for w in weeks for d in w.get("contributionDays", [])]
    cur_streak, cur_range, best_streak, best_range = compute_streaks(all_days)
    commits = int(cc.get("totalCommitContributions", 0)) + int(
        cc.get("restrictedContributionsCount", 0)
    )
    created_at = user.get("createdAt", "")
    created_year = created_at[:4] if created_at else "—"

    return {
        "is_sample": False,
        "sample_reason": "",
        "login": user.get("login", username),
        "created_at": created_at,
        "created_year": created_year,
        "followers": int((user.get("followers") or {}).get("totalCount", 0)),
        "public_repos": int(repos.get("totalCount", 0)),
        "stars": total_stars,
        "commits": commits,
        "prs": int((user.get("pullRequests") or {}).get("totalCount", 0)),
        "issues": int((user.get("issues") or {}).get("totalCount", 0)),
        "total_contributions": int(cal.get("totalContributions", 0)),
        "current_streak": cur_streak,
        "current_streak_range": cur_range,
        "longest_streak": best_streak,
        "longest_streak_range": best_range,
        "languages": languages,
        "weeks": weeks,
        "all_days": all_days,
    }


def wrap_svg(
    width: int,
    height: int,
    body: str,
    animations_css: str,
    embedder: FontEmbedder,
    static: bool,
    title: str,
) -> str:
    font_css = embedder.build_font_face_css(body)
    base_css = (
        f"{font_css}"
        ".display{font-family:'Space Grotesk','Inter','Segoe UI',system-ui,sans-serif;font-weight:700;}"
        ".sans{font-family:'Inter','Segoe UI',system-ui,sans-serif;font-weight:400;}"
        ".sans-sb{font-family:'Inter','Segoe UI',system-ui,sans-serif;font-weight:600;}"
        ".sans-b{font-family:'Inter','Segoe UI',system-ui,sans-serif;font-weight:700;}"
        ".mono{font-family:'JetBrains Mono','Cascadia Mono',Consolas,monospace;font-weight:400;}"
        ".mono-b{font-family:'JetBrains Mono','Cascadia Mono',Consolas,monospace;font-weight:700;}"
    )
    if static:
        motion_css = (
            "*,*::before,*::after{animation:none !important;transition:none !important;}"
        )
    else:
        motion_css = (
            f"{animations_css}"
            "@media (prefers-reduced-motion: reduce){"
            "*,*::before,*::after{animation:none !important;transition:none !important;}"
            ".anim-reveal{opacity:1 !important;transform:none !important;}"
            ".anim-dash{stroke-dashoffset:0 !important;}"
            "}"
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="{esc(title)}" '
        f'preserveAspectRatio="xMidYMid meet">'
        f"<title>{esc(title)}</title>"
        f"<style>{base_css}{motion_css}</style>"
        f"{body}"
        f"</svg>\n"
    )


def card_frame(width: int, height: int, accent: str | None = None) -> str:
    """Base charcoal card frame with subtle inner top highlight."""
    bar = (
        f'<rect x="24" y="0" width="84" height="3" rx="1.5" fill="{accent}"/>'
        if accent
        else ""
    )
    return (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" '
        f'fill="{PALETTE["bg"]}" stroke="{PALETTE["border"]}"/>'
        f'<rect x="12" y="12" width="{width - 24}" height="{height - 24}" rx="12" '
        f'fill="{PALETTE["surface"]}" stroke="{PALETTE["border_soft"]}"/>'
        f"{bar}"
    )


def status_pill(x: float, y: float, is_sample: bool, live_label: str = "GRAPHQL LIVE") -> str:
    if is_sample:
        label = "SAMPLE DATA"
        color = PALETTE["butter"]
        w = 98
    else:
        label = live_label
        color = PALETTE["sage"]
        w = max(88, len(label) * 7 + 26)
    return (
        f'<g transform="translate({x - w:.1f},{y:.1f})">'
        f'<rect width="{w}" height="22" rx="11" fill="{PALETTE["surface_alt"]}" stroke="{color}" stroke-opacity="0.45"/>'
        f'<circle cx="12" cy="11" r="3.5" fill="{color}" class="pulse-dot"/>'
        f'<text x="21" y="14.5" class="mono-b" font-size="9.5" fill="{color}" letter-spacing="0.6">{esc(label)}</text>'
        f"</g>"
    )


def render_header(
    avatar_uri: str, embedder: FontEmbedder, static: bool
) -> str:
    w, h = 900, 268
    dots = []
    for gx in range(554, 868, 22):
        for gy in range(34, 236, 22):
            dots.append(
                f'<circle cx="{gx}" cy="{gy}" r="1.1" fill="{PALETTE["border"]}"/>'
            )

    # Portrait center & orbiting AI constellation around avatar
    cx, cy, r_avatar = 742, 124, 62
    satellites = [
        (cx - 88, cy - 38, 5.5, PALETTE["tangerine"], "d0"),
        (cx + 88, cy - 42, 6.0, PALETTE["butter"], "d1"),
        (cx + 94, cy + 36, 5.5, PALETTE["sage"], "d2"),
        (cx - 84, cy + 44, 5.0, PALETTE["blush"], "d3"),
    ]
    sat_lines = "".join(
        f'<line x1="{cx}" y1="{cy}" x2="{sx}" y2="{sy}" '
        f'stroke="{sc}" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="4 4" class="sat-line"/>'
        for sx, sy, _, sc, _ in satellites
    )
    sat_nodes = "".join(
        f'<g class="node-{cls}">'
        f'<circle cx="{sx}" cy="{sy}" r="{sr + 5}" fill="{sc}" fill-opacity="0.16"/>'
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{sc}"/>'
        f"</g>"
        for sx, sy, sr, sc, cls in satellites
    )

    if avatar_uri:
        portrait_svg = (
            f'<clipPath id="hdr-avatar-clip"><circle cx="{cx}" cy="{cy}" r="{r_avatar}"/></clipPath>'
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar + 12}" fill="url(#hdr-glow)" class="avatar-halo"/>'
            f'<g class="ring-cw">'
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar + 18}" stroke="{PALETTE["border"]}" stroke-width="1.2" stroke-dasharray="6 6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar + 9}" stroke="url(#hdr-grad)" stroke-width="3" stroke-dasharray="110 28 70 28" stroke-linecap="round"/>'
            f"</g>"
            f'<g class="ring-ccw">'
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar + 26}" stroke="{PALETTE["tangerine"]}" stroke-opacity="0.28" stroke-width="1.2" stroke-dasharray="3 9"/>'
            f"</g>"
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar + 3}" fill="{PALETTE["bg"]}"/>'
            f'<image href="{avatar_uri}" x="{cx - r_avatar}" y="{cy - r_avatar}" '
            f'width="{r_avatar * 2}" height="{r_avatar * 2}" clip-path="url(#hdr-avatar-clip)" '
            f'preserveAspectRatio="xMidYMid slice"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar}" stroke="url(#hdr-vignette)" stroke-width="4" fill="none"/>'
        )
    else:
        portrait_svg = (
            f'<circle cx="{cx}" cy="{cy}" r="{r_avatar}" fill="{PALETTE["surface_alt"]}" stroke="url(#hdr-grad)" stroke-width="3"/>'
            f'<text x="{cx}" y="{cy + 10}" text-anchor="middle" class="display" font-size="32" fill="{PALETTE["tangerine"]}">SA</text>'
        )

    roles = [
        ("AI Engineer", PALETTE["tangerine"], 36, 128),
        ("Data Scientist", PALETTE["butter"], 174, 134),
        ("Data Analyst", PALETTE["sage"], 318, 124),
        ("GenAI & LLMs", PALETTE["blush"], 452, 124),
    ]
    role_pills = "".join(
        f'<g transform="translate({rx}, 202)" class="role-pill" style="animation-delay:{idx * 0.2:.1f}s">'
        f'<rect width="{rw}" height="28" rx="14" fill="{PALETTE["surface_alt"]}" stroke="{rc}" stroke-opacity="0.55"/>'
        f'<circle cx="14" cy="14" r="3.5" fill="{rc}"/>'
        f'<text x="25" y="18" class="sans-sb" font-size="11.5" fill="{PALETTE["text"]}">{esc(rl)}</text>'
        f"</g>"
        for idx, (rl, rc, rx, rw) in enumerate(roles)
    )

    body = (
        card_frame(w, h)
        + f"<defs>"
        f'<linearGradient id="hdr-grad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{PALETTE["tangerine"]}"/>'
        f'<stop offset="35%" stop-color="{PALETTE["butter"]}"/>'
        f'<stop offset="70%" stop-color="{PALETTE["sage"]}"/>'
        f'<stop offset="100%" stop-color="{PALETTE["blush"]}"/>'
        f"</linearGradient>"
        f'<radialGradient id="hdr-glow" cx="50%" cy="50%" r="50%">'
        f'<stop offset="55%" stop-color="{PALETTE["tangerine"]}" stop-opacity="0.28"/>'
        f'<stop offset="100%" stop-color="{PALETTE["bg"]}" stop-opacity="0"/>'
        f"</radialGradient>"
        f'<radialGradient id="hdr-vignette" cx="50%" cy="50%" r="50%">'
        f'<stop offset="82%" stop-color="{PALETTE["bg"]}" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="{PALETTE["bg"]}" stop-opacity="0.65"/>'
        f"</radialGradient>"
        f'<clipPath id="hdr-bar-clip"><rect x="36" y="12" width="500" height="3" rx="1.5"/></clipPath>'
        f"</defs>"
        f'<rect x="36" y="12" width="500" height="3" rx="1.5" fill="url(#hdr-grad)"/>'
        f'<g clip-path="url(#hdr-bar-clip)">'
        f'<rect x="-120" y="12" width="120" height="3" fill="#FFFFFF" fill-opacity="0.55" class="beam-sweep"/>'
        f"</g>"
        + "".join(dots)
        + sat_lines
        + portrait_svg
        + sat_nodes
        + f'<g transform="translate(36, 36)">'
        f'<rect width="290" height="24" rx="12" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["sage"]}" stroke-opacity="0.5"/>'
        f'<circle cx="14" cy="12" r="4" fill="{PALETTE["sage"]}" class="pulse-dot"/>'
        f'<text x="26" y="15.5" class="mono-b" font-size="10" fill="{PALETTE["sage"]}" letter-spacing="0.6">AVAILABLE FOR AI &amp; DATA ROLES</text>'
        f"</g>"
        + f'<text x="36" y="104" class="display" font-size="35" fill="{PALETTE["text"]}" letter-spacing="-0.5">{esc(PROFILE["name"])}</text>'
        + f'<text x="36" y="131" class="mono-b" font-size="13.5" fill="{PALETTE["tangerine"]}">@{esc(PROFILE["username"])}</text>'
        + f'<text x="128" y="131" class="sans" font-size="13.5" fill="{PALETTE["muted"]}">·  {esc(PROFILE["location"])}</text>'
        + f'<text x="36" y="160" class="sans-sb" font-size="13.5" fill="{PALETTE["text_soft"]}">2025 {esc(PROFILE["degree"])}</text>'
        + f'<text x="36" y="181" class="sans" font-size="12.5" fill="{PALETTE["muted"]}">{esc(PROFILE["college"])} ({esc(PROFILE["tenure"])})</text>'
        + role_pills
        + f'<rect x="650" y="218" width="184" height="24" rx="12" fill="{PALETTE["bg"]}" stroke="{PALETTE["border"]}"/>'
        + f'<circle cx="664" cy="230" r="3" fill="{PALETTE["tangerine"]}" class="pulse-dot"/>'
        + f'<text x="748" y="233.5" text-anchor="middle" class="mono-b" font-size="9.5" fill="{PALETTE["text_soft"]}">PYTHON · ML · GENAI · BI</text>'
    )
    css = (
        "@keyframes pulseDot{0%,100%{opacity:1;transform:scale(1);}50%{opacity:.42;transform:scale(.8);}}"
        "@keyframes floatNode{0%,100%{transform:translateY(0px);}50%{transform:translateY(-4px);}}"
        f"@keyframes spinCW{{from{{transform:rotate(0deg);}}to{{transform:rotate(360deg);}}}}"
        f"@keyframes spinCCW{{from{{transform:rotate(360deg);}}to{{transform:rotate(0deg);}}}}"
        "@keyframes haloPulse{0%,100%{opacity:.85;transform:scale(1);}50%{opacity:1;transform:scale(1.04);}}"
        "@keyframes beamSweep{0%{transform:translateX(0);}100%{transform:translateX(660px);}}"
        "@keyframes dashFlow{to{stroke-dashoffset:-24;}}"
        "@keyframes pillBreath{0%,100%{transform:translateY(0);}50%{transform:translateY(-1.5px);}}"
        ".pulse-dot{transform-box:fill-box;transform-origin:center;animation:pulseDot 2.2s ease-in-out infinite;}"
        ".node-d0{animation:floatNode 3.4s ease-in-out infinite;}"
        ".node-d1{animation:floatNode 4.0s ease-in-out .5s infinite;}"
        ".node-d2{animation:floatNode 3.6s ease-in-out 1.1s infinite;}"
        ".node-d3{animation:floatNode 4.3s ease-in-out 1.7s infinite;}"
        f".ring-cw{{transform-origin:{cx}px {cy}px;animation:spinCW 18s linear infinite;}}"
        f".ring-ccw{{transform-origin:{cx}px {cy}px;animation:spinCCW 28s linear infinite;}}"
        f".avatar-halo{{transform-origin:{cx}px {cy}px;animation:haloPulse 3.6s ease-in-out infinite;}}"
        ".beam-sweep{animation:beamSweep 3.8s ease-in-out infinite;}"
        ".sat-line{animation:dashFlow 2.4s linear infinite;}"
        ".role-pill{animation:pillBreath 4.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Someshwaran Arumugam Profile Header")


def render_intro_chat(
    avatar_uri: str, embedder: FontEmbedder, static: bool
) -> str:
    w, h = 900, 366
    exchanges = [
        {
            "y": 66,
            "q": "Who are you and what's your academic background?",
            "a1": "I'm Someshwaran Arumugam (@somesh-a), a 2025 B.Tech graduate in Artificial Intelligence",
            "a2": "and Data Science from Gnanamani College of Technology, Namakkal (2021–2025), based in Thanjavur.",
            "accent": PALETTE["tangerine"],
            "delay": "0.1s",
        },
        {
            "y": 154,
            "q": "Which career roles and core tools do you focus on?",
            "a1": "Targeting AI Engineer, Data Scientist, and Data Analyst roles — combining Python, SQL, MySQL,",
            "a2": "ML/DL, NLP, Power BI, Tableau, Matplotlib, Seaborn, and Microsoft Azure AI services.",
            "accent": PALETTE["sage"],
            "delay": "0.35s",
        },
        {
            "y": 242,
            "q": "What are you currently learning & building next?",
            "a1": "Diving deep into Generative AI, LLMs, AI Agents, cloud AI technologies, and end-to-end",
            "a2": "AI application development — turning datasets into reliable predictive systems & dashboards.",
            "accent": PALETTE["butter"],
            "delay": "0.6s",
        },
    ]

    clip_defs = "".join(
        f'<clipPath id="chat-av-{i}"><circle cx="850" cy="{ex["y"] + 60}" r="15"/></clipPath>'
        for i, ex in enumerate(exchanges)
    )

    bubbles = []
    for i, ex in enumerate(exchanges):
        y = ex["y"]
        av_cy = y + 60
        if avatar_uri:
            av_svg = (
                f'<circle cx="850" cy="{av_cy}" r="17" stroke="{ex["accent"]}" stroke-opacity="0.7" stroke-width="1.5" fill="{PALETTE["bg"]}"/>'
                f'<image href="{avatar_uri}" x="835" y="{av_cy - 15}" width="30" height="30" clip-path="url(#chat-av-{i})" preserveAspectRatio="xMidYMid slice"/>'
            )
        else:
            av_svg = (
                f'<circle cx="850" cy="{av_cy}" r="16" fill="{PALETTE["surface_alt"]}" stroke="{ex["accent"]}" stroke-width="1.5"/>'
                f'<text x="850" y="{av_cy + 4}" text-anchor="middle" class="mono-b" font-size="10" fill="{ex["accent"]}">SA</text>'
            )

        bubbles.append(
            f'<g class="chat-msg" style="animation-delay:{ex["delay"]}">'
            f'<rect x="34" y="{y}" width="386" height="32" rx="14" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border"]}"/>'
            f'<circle cx="50" cy="{y + 16}" r="4" fill="{PALETTE["blush"]}" class="pulse-dot"/>'
            f'<text x="62" y="{y + 20}" class="sans-sb" font-size="11.5" fill="{PALETTE["text_soft"]}">{esc(ex["q"])}</text>'
            f'<rect x="206" y="{y + 38}" width="620" height="44" rx="14" fill="#181B21" stroke="{ex["accent"]}" stroke-opacity="0.48"/>'
            f'<rect x="206" y="{y + 46}" width="3.5" height="28" rx="1.75" fill="{ex["accent"]}"/>'
            f'<text x="222" y="{y + 56}" class="sans" font-size="11.6" fill="{PALETTE["text"]}">{esc(ex["a1"])}</text>'
            f'<text x="222" y="{y + 73}" class="sans" font-size="11.6" fill="{PALETTE["text_soft"]}">{esc(ex["a2"])}</text>'
            f"{av_svg}"
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["blush"])
        + f"<defs>{clip_defs}</defs>"
        + f'<circle cx="38" cy="34" r="5" fill="{PALETTE["blush"]}"/>'
        + f'<circle cx="56" cy="34" r="5" fill="{PALETTE["butter"]}"/>'
        + f'<circle cx="74" cy="34" r="5" fill="{PALETTE["sage"]}"/>'
        + f'<text x="94" y="38" class="mono-b" font-size="11" fill="{PALETTE["muted"]}" letter-spacing="0.8">INTRO · CONVERSATION BRIEF</text>'
        + f'<text x="866" y="38" text-anchor="end" class="mono" font-size="10.5" fill="{PALETTE["tangerine"]}">THANJAVUR, TN · INDIA</text>'
        + f'<line x1="28" y1="50" x2="872" y2="50" stroke="{PALETTE["border_soft"]}"/>'
        + "".join(bubbles)
        + f'<circle cx="46" cy="339" r="3" fill="{PALETTE["tangerine"]}" class="dot1"/>'
        + f'<circle cx="57" cy="339" r="3" fill="{PALETTE["butter"]}" class="dot2"/>'
        + f'<circle cx="68" cy="339" r="3" fill="{PALETTE["sage"]}" class="dot3"/>'
        + f'<text x="82" y="342.5" class="mono" font-size="10" fill="{PALETTE["muted"]}">Currently exploring: Generative AI · LLMs · AI Agents · Cloud AI · AI App Dev</text>'
    )
    css = (
        "@keyframes msgFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-2px);}}"
        "@keyframes dotBounce{0%,80%,100%{opacity:.35;transform:translateY(0);}40%{opacity:1;transform:translateY(-3px);}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.45;}}"
        ".chat-msg{animation:msgFloat 5.4s ease-in-out infinite;}"
        ".dot1{animation:dotBounce 1.4s ease-in-out infinite;}"
        ".dot2{animation:dotBounce 1.4s ease-in-out .2s infinite;}"
        ".dot3{animation:dotBounce 1.4s ease-in-out .4s infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Introduction Chat Card")


def render_tech_stack(
    icons_data: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 900, 468
    tools = icons_data["tech_stack"]
    assert len(tools) == 36, f"Expected 36 tools, found {len(tools)}"

    categories = [
        ("Core & Data", PALETTE["tangerine"], 448),
        ("ML & Modelling", PALETTE["butter"], 554),
        ("GenAI & Forecast", PALETTE["blush"], 678),
        ("BI, Cloud & Dev", PALETTE["sage"], 804),
    ]
    legend_svg = "".join(
        f'<circle cx="{lx}" cy="38" r="4" fill="{lc}" class="pulse-dot"/>'
        f'<text x="{lx + 9}" y="41.5" class="sans-sb" font-size="10.5" fill="{PALETTE["text_soft"]}">{esc(ln)}</text>'
        for ln, lc, lx in categories
    )

    cols = 6
    tile_w = 132
    tile_h = 52
    gap_x = 10
    gap_y = 10
    start_x = 29
    start_y = 74

    tiles = []
    for idx, tool in enumerate(tools):
        row = idx // cols
        col = idx % cols
        tx = start_x + col * (tile_w + gap_x)
        ty = start_y + row * (tile_h + gap_y)
        color = tool["color"]
        delay = (row * 0.18 + col * 0.11) % 3.0
        icon_svg = render_icon(tool["paths"], tx + 10, ty + 16, 20, color)
        label = tool["name"]
        if len(label) > 13 and " " in label:
            words = label.split(" ")
            best_split = min(
                range(1, len(words)),
                key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))),
            )
            line1 = " ".join(words[:best_split])
            line2 = " ".join(words[best_split:])
            text_svg = (
                f'<text x="{tx + 36}" y="{ty + 23}" class="sans-sb" font-size="9.8" fill="{PALETTE["text"]}">{esc(line1)}</text>'
                f'<text x="{tx + 36}" y="{ty + 36}" class="sans-sb" font-size="9.8" fill="{PALETTE["text_soft"]}">{esc(line2)}</text>'
            )
        else:
            font_size = "10.6" if len(label) <= 12 else "9.8"
            text_svg = f'<text x="{tx + 36}" y="{ty + 30}" class="sans-sb" font-size="{font_size}" fill="{PALETTE["text"]}">{esc(label)}</text>'
        tiles.append(
            f'<g class="tech-tile" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{tx}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="10" '
            f'fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border"]}"/>'
            f'<rect x="{tx}" y="{ty + 11}" width="2.5" height="30" rx="1.25" fill="{color}" fill-opacity="0.9"/>'
            f"{icon_svg}"
            f"{text_svg}"
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["tangerine"])
        + f'<text x="30" y="42" class="display" font-size="18" fill="{PALETTE["text"]}">36-Tool Technology Stack</text>'
        + f'<text x="272" y="42" class="mono-b" font-size="10.5" fill="{PALETTE["tangerine"]}">AI · DATA SCIENCE · BI · CLOUD</text>'
        + legend_svg
        + f'<line x1="28" y1="58" x2="872" y2="58" stroke="{PALETTE["border_soft"]}"/>'
        + "".join(tiles)
        + f'<text x="30" y="447" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">Python · SQL · ML/DL · GenAI &amp; LLMs · Forecasting · Power BI &amp; Tableau · Azure AI &amp; AWS Basics · Git/GitHub</text>'
    )
    css = (
        "@keyframes tileWave{0%,100%{opacity:1;transform:translateY(0);}50%{opacity:.82;transform:translateY(-1.8px);}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.45;}}"
        ".tech-tile{animation:tileWave 3.8s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "36-Tool Technology Stack")


def render_github_stats(
    gh: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 440, 260
    rows = [
        ("Total Stars", gh["stars"], PALETTE["butter"]),
        ("Total Commits", gh["commits"], PALETTE["tangerine"]),
        ("Pull Requests", gh["prs"], PALETTE["sage"]),
        ("Issues", gh["issues"], PALETTE["blush"]),
        ("Public Repos", gh["public_repos"], PALETTE["butter"]),
        ("Followers", gh["followers"], PALETTE["sage"]),
    ]
    circ = 2 * math.pi * 40
    ratio = min(1.0, max(0.22, gh["total_contributions"] / 400.0))
    dash_offset = circ * (1 - ratio)

    row_svg = []
    for i, (label, val, color) in enumerate(rows):
        ry = 76 + i * 28
        row_svg.append(
            f'<g transform="translate(178, {ry})" class="stat-row" style="animation-delay:{i * 0.14:.2f}s">'
            f'<rect width="234" height="23" rx="6" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border_soft"]}"/>'
            f'<circle cx="12" cy="11.5" r="3.5" fill="{color}"/>'
            f'<text x="23" y="15" class="sans" font-size="11.5" fill="{PALETTE["text_soft"]}">{esc(label)}</text>'
            f'<text x="223" y="15.5" text-anchor="end" class="mono-b" font-size="11.5" fill="{PALETTE["text"]}">{val:,}</text>'
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["tangerine"])
        + f'<text x="26" y="42" class="display" font-size="16" fill="{PALETTE["text"]}">GitHub Statistics</text>'
        + f'<text x="26" y="57" class="mono" font-size="10" fill="{PALETTE["muted"]}">@{esc(gh["login"])} · Member since {esc(gh["created_year"])}</text>'
        + status_pill(414, 24, gh["is_sample"])
        + f'<line x1="26" y1="66" x2="414" y2="66" stroke="{PALETTE["border_soft"]}"/>'
        + f'<g transform="translate(96, 154)">'
        + f'<circle r="48" stroke="{PALETTE["tangerine"]}" stroke-opacity="0.22" stroke-dasharray="4 6" stroke-width="1.2" class="outer-spin"/>'
        + f'<circle r="40" stroke="{PALETTE["surface_alt"]}" stroke-width="9"/>'
        + f'<circle r="40" stroke="{PALETTE["tangerine"]}" stroke-width="9" stroke-linecap="round" '
        + f'stroke-dasharray="{circ:.2f}" stroke-dashoffset="{dash_offset:.2f}" transform="rotate(-90)" class="gauge-arc"/>'
        + f'<text y="-2" text-anchor="middle" class="display" font-size="20" fill="{PALETTE["text"]}">{gh["total_contributions"]:,}</text>'
        + f'<text y="14" text-anchor="middle" class="mono" font-size="8.5" fill="{PALETTE["muted"]}">CONTRIBS / YR</text>'
        + f"</g>"
        + f'<text x="96" y="226" text-anchor="middle" class="sans" font-size="10" fill="{PALETTE["muted"]}">'
        + f'{"Sample preview values" if gh["is_sample"] else "Verified via GraphQL"}</text>'
        + "".join(row_svg)
    )
    css = (
        f"@keyframes drawGauge{{from{{stroke-dashoffset:{circ:.2f};}}to{{stroke-dashoffset:{dash_offset:.2f};}}}}"
        "@keyframes spinSlow{from{transform:rotate(0deg);}to{transform:rotate(360deg);}}"
        "@keyframes rowPulse{0%,100%{opacity:1;}50%{opacity:.82;}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        ".gauge-arc{animation:drawGauge 1.2s ease-out both;}"
        ".outer-spin{animation:spinSlow 22s linear infinite;}"
        ".stat-row{animation:rowPulse 4s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "GitHub Statistics")


def render_languages(
    gh: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 440, 260
    langs = gh["languages"]
    bar_x = 26
    bar_y = 82
    bar_w = 388
    bar_h = 14

    segments = []
    cur_x = float(bar_x)
    for i, lang in enumerate(langs):
        seg_w = max(4.0, bar_w * (lang["pct"] / 100.0))
        if i == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" '
            f'rx="3" fill="{lang["color"]}" class="lang-seg" style="animation-delay:{i * 0.08:.2f}s"/>'
        )
        cur_x += seg_w

    rows = []
    for i, lang in enumerate(langs[:6]):
        col = i % 2
        row = i // 2
        lx = 26 + col * 198
        ly = 116 + row * 40
        rows.append(
            f'<g transform="translate({lx}, {ly})" class="lang-card" style="animation-delay:{i * 0.16:.2f}s">'
            f'<rect width="190" height="32" rx="8" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border_soft"]}"/>'
            f'<circle cx="14" cy="16" r="4.5" fill="{lang["color"]}"/>'
            f'<text x="26" y="19.5" class="sans-sb" font-size="11" fill="{PALETTE["text"]}">{esc(lang["name"])}</text>'
            f'<text x="178" y="19.5" text-anchor="end" class="mono-b" font-size="11" fill="{lang["color"]}">{lang["pct"]:.1f}%</text>'
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["butter"])
        + f'<text x="26" y="42" class="display" font-size="16" fill="{PALETTE["text"]}">Language Distribution</text>'
        + f'<text x="26" y="57" class="mono" font-size="10" fill="{PALETTE["muted"]}">Owned non-fork repositories</text>'
        + status_pill(414, 24, gh["is_sample"])
        + f'<line x1="26" y1="66" x2="414" y2="66" stroke="{PALETTE["border_soft"]}"/>'
        + f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="{PALETTE["surface_alt"]}"/>'
        + f'<g class="bar-reveal">{"".join(segments)}</g>'
        + "".join(rows)
        + f'<text x="26" y="236" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">'
        + f'{"Sample language breakdown — set GITHUB_TOKEN for live repo bytes" if gh["is_sample"] else "Computed from GitHub GraphQL language byte sizes"}</text>'
    )
    css = (
        "@keyframes barGrowX{from{transform:scaleX(.25);}to{transform:scaleX(1);}}"
        "@keyframes segGlow{0%,100%{opacity:1;}50%{opacity:.78;}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        ".bar-reveal{transform-box:fill-box;transform-origin:left center;animation:barGrowX 1s ease-out both;}"
        ".lang-seg{animation:segGlow 3.6s ease-in-out infinite;}"
        ".lang-card{animation:segGlow 4.2s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Language Distribution")


def render_streak(gh: dict[str, Any], embedder: FontEmbedder, static: bool) -> str:
    w, h = 440, 224
    body = (
        card_frame(w, h, PALETTE["sage"])
        + f'<text x="26" y="42" class="display" font-size="16" fill="{PALETTE["text"]}">Contribution Streak</text>'
        + f'<text x="26" y="57" class="mono" font-size="10" fill="{PALETTE["muted"]}">365-day contribution cadence</text>'
        + status_pill(414, 24, gh["is_sample"])
        + f'<line x1="26" y1="66" x2="414" y2="66" stroke="{PALETTE["border_soft"]}"/>'
        + f'<rect x="26" y="82" width="120" height="114" rx="10" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border_soft"]}"/>'
        + f'<text x="86" y="128" text-anchor="middle" class="display" font-size="24" fill="{PALETTE["sage"]}">{gh["total_contributions"]:,}</text>'
        + f'<text x="86" y="149" text-anchor="middle" class="sans-sb" font-size="11" fill="{PALETTE["text"]}">Total Contribs</text>'
        + f'<text x="86" y="168" text-anchor="middle" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">Last 12 Months</text>'
        + f'<rect x="158" y="76" width="124" height="126" rx="12" fill="#181B22" stroke="{PALETTE["tangerine"]}" stroke-opacity="0.7"/>'
        + f'<circle cx="220" cy="108" r="24" fill="{PALETTE["tangerine"]}" fill-opacity="0.12" class="ember-glow"/>'
        + f'<circle cx="220" cy="108" r="22" stroke="{PALETTE["tangerine"]}" stroke-width="2.5" stroke-dasharray="6 4" class="streak-ring"/>'
        + f'<text x="220" y="114" text-anchor="middle" class="display" font-size="22" fill="{PALETTE["tangerine"]}">{gh["current_streak"]}</text>'
        + f'<text x="220" y="152" text-anchor="middle" class="sans-b" font-size="11.5" fill="{PALETTE["text"]}">Current Streak</text>'
        + f'<text x="220" y="170" text-anchor="middle" class="mono" font-size="9" fill="{PALETTE["butter"]}">{esc(gh["current_streak_range"])}</text>'
        + f'<rect x="294" y="82" width="120" height="114" rx="10" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border_soft"]}"/>'
        + f'<text x="354" y="128" text-anchor="middle" class="display" font-size="24" fill="{PALETTE["butter"]}">{gh["longest_streak"]}</text>'
        + f'<text x="354" y="149" text-anchor="middle" class="sans-sb" font-size="11" fill="{PALETTE["text"]}">Longest Streak</text>'
        + f'<text x="354" y="168" text-anchor="middle" class="mono" font-size="9" fill="{PALETTE["muted"]}">{esc(gh["longest_streak_range"])}</text>'
    )
    css = (
        "@keyframes spinStreak{from{transform:rotate(0deg);}to{transform:rotate(360deg);}}"
        "@keyframes emberPulse{0%,100%{opacity:.5;transform:scale(.95);}50%{opacity:1;transform:scale(1.1);}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        ".streak-ring{transform-box:fill-box;transform-origin:center;animation:spinStreak 14s linear infinite;}"
        ".ember-glow{transform-box:fill-box;transform-origin:center;animation:emberPulse 2.6s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Contribution Streak")


def render_activity_ribbon(
    gh: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 440, 224
    days = (gh.get("all_days") or [])[-60:]
    if not days:
        days = [{"date": "", "contributionCount": 0}] * 60
    counts = [int(d["contributionCount"]) for d in days]
    max_c = max(counts) if max(counts) > 0 else 1
    total_60 = sum(counts)
    active_60 = sum(1 for c in counts if c > 0)

    chart_x = 28
    chart_y = 166
    chart_w = 384
    chart_h = 74
    step = chart_w / max(1, len(counts))
    bar_w = max(3.0, step - 1.8)

    bars = []
    pts = []
    peak_idx = counts.index(max(counts)) if counts else 0
    peak_pt = (chart_x, chart_y - 10)
    for i, c in enumerate(counts):
        bx = chart_x + i * step
        bh = 4.0 if c == 0 else max(8.0, (c / max_c) * chart_h)
        by = chart_y - bh
        if c == 0:
            col = PALETTE["surface_alt"]
        elif c >= max_c * 0.75:
            col = PALETTE["blush"]
        elif c >= max_c * 0.45:
            col = PALETTE["tangerine"]
        elif c >= max_c * 0.2:
            col = PALETTE["butter"]
        else:
            col = PALETTE["sage"]
        bars.append(
            f'<rect x="{bx:.2f}" y="{by:.2f}" width="{bar_w:.2f}" height="{bh:.2f}" rx="1.5" '
            f'fill="{col}" class="ribbon-bar" style="animation-delay:{(i % 20) * 0.06:.2f}s"/>'
        )
        px = bx + bar_w / 2
        py = by - 4
        pts.append(f"{px:.1f},{py:.1f}")
        if i == peak_idx:
            peak_pt = (px, py)

    poly = (
        f'<polyline points="{" ".join(pts)}" stroke="{PALETTE["sage"]}" stroke-width="1.6" '
        f'stroke-opacity="0.8" stroke-dasharray="800" fill="none" class="trend-line"/>'
        f'<circle cx="{peak_pt[0]:.1f}" cy="{peak_pt[1]:.1f}" r="4.5" fill="{PALETTE["blush"]}" class="pulse-dot"/>'
    )

    body = (
        card_frame(w, h, PALETTE["blush"])
        + f'<text x="26" y="42" class="display" font-size="16" fill="{PALETTE["text"]}">60-Day Activity Ribbon</text>'
        + f'<text x="26" y="57" class="mono" font-size="10" fill="{PALETTE["muted"]}">Daily commit &amp; contribution pulse</text>'
        + status_pill(414, 24, gh["is_sample"])
        + f'<line x1="26" y1="66" x2="414" y2="66" stroke="{PALETTE["border_soft"]}"/>'
        + f'<line x1="26" y1="166" x2="414" y2="166" stroke="{PALETTE["border"]}"/>'
        + "".join(bars)
        + poly
        + f'<text x="28" y="192" class="mono-b" font-size="10.5" fill="{PALETTE["tangerine"]}">{total_60} contribs</text>'
        + f'<text x="155" y="192" class="mono-b" font-size="10.5" fill="{PALETTE["sage"]}">{active_60}/60 active days</text>'
        + f'<text x="412" y="192" text-anchor="end" class="mono-b" font-size="10.5" fill="{PALETTE["butter"]}">Peak: {max(counts)}/day</text>'
    )
    css = (
        "@keyframes barWave{0%,100%{transform:scaleY(1);opacity:1;}50%{transform:scaleY(.84);opacity:.8;}}"
        "@keyframes drawTrend{from{stroke-dashoffset:800;}to{stroke-dashoffset:0;}}"
        "@keyframes pulseDot{0%,100%{opacity:1;transform:scale(1);}50%{opacity:.45;transform:scale(.82);}}"
        ".ribbon-bar{transform-box:fill-box;transform-origin:bottom center;animation:barWave 3.2s ease-in-out infinite;}"
        ".trend-line{animation:drawTrend 1.8s ease-out both;}"
        ".pulse-dot{transform-box:fill-box;transform-origin:center;animation:pulseDot 2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "60-Day Activity Ribbon")


def render_tetris(gh: dict[str, Any], embedder: FontEmbedder, static: bool) -> str:
    w, h = 900, 250
    weeks = (gh.get("weeks") or [])[-52:]
    max_day = max(
        (d["contributionCount"] for wk in weeks for d in wk.get("contributionDays", [])),
        default=1,
    )
    max_day = max(max_day, 1)

    cell = 13
    gap = 3
    grid_x = 34
    grid_y = 84

    def level_color(count: int) -> str:
        if count <= 0:
            return "#1B1E25"
        ratio = count / max_day
        if ratio <= 0.25:
            return PALETTE["sage"]
        if ratio <= 0.50:
            return PALETTE["butter"]
        if ratio <= 0.75:
            return PALETTE["tangerine"]
        return PALETTE["blush"]

    cells = []
    for wi, wk in enumerate(weeks):
        for day in wk.get("contributionDays", []):
            wd = int(day.get("weekday", 0))
            cnt = int(day.get("contributionCount", 0))
            cx = grid_x + wi * (cell + gap)
            cy = grid_y + wd * (cell + gap)
            col = level_color(cnt)
            cls = ' class="peak-cell"' if cnt >= max_day * 0.75 and cnt > 0 else ""
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="3" fill="{col}"{cls}/>'
            )

    def tetromino(blocks: list[tuple[int, int]], ox: int, oy: int, color: str, cls: str) -> str:
        rects = "".join(
            f'<rect x="{ox + bx * (cell + gap)}" y="{oy + by * (cell + gap)}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{color}" stroke="{PALETTE["bg"]}" stroke-width="1"/>'
            for bx, by in blocks
        )
        return f'<g class="{cls}">{rects}</g>'

    tetrominos = (
        tetromino([(0, 0), (1, 0), (2, 0), (1, 1)], grid_x + 7 * 16, grid_y - 26, PALETTE["blush"], "tet-a")
        + tetromino([(0, 0), (0, 1), (1, 1), (1, 2)], grid_x + 19 * 16, grid_y - 32, PALETTE["sage"], "tet-b")
        + tetromino([(0, 0), (1, 0), (0, 1), (1, 1)], grid_x + 31 * 16, grid_y - 24, PALETTE["butter"], "tet-c")
        + tetromino([(0, 0), (0, 1), (0, 2), (1, 2)], grid_x + 43 * 16, grid_y - 32, PALETTE["tangerine"], "tet-d")
        + tetromino([(0, 0), (1, 0), (2, 0), (3, 0)], grid_x + 48 * 16, grid_y - 18, PALETTE["butter"], "tet-a")
    )

    legend_colors = ["#1B1E25", PALETTE["sage"], PALETTE["butter"], PALETTE["tangerine"], PALETTE["blush"]]
    legend_svg = "".join(
        f'<rect x="{748 + i * 16}" y="208" width="12" height="12" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(legend_colors)
    )

    body = (
        card_frame(w, h, PALETTE["tangerine"])
        + f'<text x="34" y="42" class="display" font-size="18" fill="{PALETTE["text"]}">Contribution Tetris Calendar</text>'
        + f'<text x="308" y="42" class="mono-b" font-size="10.5" fill="{PALETTE["tangerine"]}">52 WEEKS · {gh["total_contributions"]:,} CONTRIBUTIONS</text>'
        + status_pill(866, 24, gh["is_sample"])
        + f'<line x1="28" y1="58" x2="872" y2="58" stroke="{PALETTE["border_soft"]}"/>'
        + "".join(cells)
        + tetrominos
        + f'<text x="34" y="218" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">{"Sample 52-week skyline — GITHUB_TOKEN renders live GraphQL activity" if gh["is_sample"] else "Live 52-week GitHub contribution calendar rendered as Tetris blocks"}</text>'
        + f'<text x="716" y="218" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">Less</text>'
        + legend_svg
        + f'<text x="832" y="218" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">More</text>'
    )
    css = (
        "@keyframes dropA{0%{transform:translateY(0);opacity:0;}15%{opacity:.95;}80%{transform:translateY(48px);opacity:.95;}100%{transform:translateY(48px);opacity:0;}}"
        "@keyframes dropB{0%{transform:translateY(0);opacity:0;}15%{opacity:.95;}80%{transform:translateY(64px);opacity:.95;}100%{transform:translateY(64px);opacity:0;}}"
        "@keyframes peakPulse{0%,100%{opacity:1;}50%{opacity:.6;}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        ".tet-a{animation:dropA 4.4s ease-in infinite;}"
        ".tet-b{animation:dropB 5.1s ease-in 1.0s infinite;}"
        ".tet-c{animation:dropA 4.7s ease-in 1.9s infinite;}"
        ".tet-d{animation:dropB 5.3s ease-in 2.7s infinite;}"
        ".peak-cell{animation:peakPulse 2.6s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Contribution Tetris Calendar")


def render_trophies(embedder: FontEmbedder, static: bool) -> str:
    w, h = 900, 294
    cols = 4
    tile_w = 202
    tile_h = 92
    gap_x = 12
    gap_y = 12
    start_x = 28
    start_y = 74

    cards = []
    for idx, item in enumerate(TROPHY_ITEMS):
        row = idx // cols
        col = idx % cols
        tx = start_x + col * (tile_w + gap_x)
        ty = start_y + row * (tile_h + gap_y)
        c = item["color"]

        if item["kind"] == "medal":
            emblem = (
                f'<circle cx="{tx + 24}" cy="{ty + 28}" r="11" fill="{c}" fill-opacity="0.18" stroke="{c}" stroke-width="1.5" class="emblem-pulse"/>'
                f'<path d="M{tx + 20} {ty + 28}l3 3 5-6" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
            )
        elif item["kind"] == "trophy":
            emblem = (
                f'<rect x="{tx + 13}" y="{ty + 17}" width="22" height="22" rx="6" fill="{c}" fill-opacity="0.18" stroke="{c}" stroke-width="1.4" class="emblem-pulse"/>'
                f'<path d="M{tx + 19} {ty + 23}h10v4a5 5 0 0 1-10 0v-4zm5 9v4m-3.5 0h7" stroke="{c}" stroke-width="1.5" stroke-linecap="round"/>'
            )
        else:
            emblem = (
                f'<rect x="{tx + 13}" y="{ty + 17}" width="22" height="22" rx="6" fill="{c}" fill-opacity="0.18" stroke="{c}" stroke-width="1.4" class="emblem-pulse"/>'
                f'<path d="M{tx + 18} {ty + 24}h12M{tx + 18} {ty + 28}h12M{tx + 18} {ty + 32}h8" stroke="{c}" stroke-width="1.5" stroke-linecap="round"/>'
            )

        cards.append(
            f'<g class="trophy-card" style="animation-delay:{idx * 0.14:.2f}s">'
            f'<rect x="{tx}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="10" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border"]}"/>'
            f'<rect x="{tx}" y="{ty}" width="{tile_w}" height="3" rx="1.5" fill="{c}" fill-opacity="0.8"/>'
            f"{emblem}"
            f'<text x="{tx + 44}" y="{ty + 26}" class="mono-b" font-size="9.5" fill="{c}" letter-spacing="0.6">{esc(item["badge"])}</text>'
            f'<text x="{tx + 14}" y="{ty + 57}" class="sans-b" font-size="13" fill="{PALETTE["text"]}">{esc(item["title"])}</text>'
            f'<text x="{tx + 14}" y="{ty + 75}" class="sans" font-size="10.5" fill="{PALETTE["muted"]}">{esc(item["sub"])}</text>'
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["butter"])
        + '<defs><clipPath id="trophy-clip"><rect x="28" y="74" width="844" height="196" rx="10"/></clipPath></defs>'
        + f'<text x="30" y="42" class="display" font-size="18" fill="{PALETTE["text"]}">Trophy Cabinet</text>'
        + f'<text x="178" y="42" class="mono-b" font-size="10.5" fill="{PALETTE["butter"]}">VERIFIED AWARDS &amp; CERTIFICATIONS</text>'
        + f'<text x="870" y="42" text-anchor="end" class="mono" font-size="10" fill="{PALETTE["sage"]}">4 AWARDS · 4 CERTIFICATIONS</text>'
        + f'<line x1="28" y1="58" x2="872" y2="58" stroke="{PALETTE["border_soft"]}"/>'
        + "".join(cards)
        + '<g clip-path="url(#trophy-clip)"><rect x="-160" y="70" width="90" height="210" fill="#FFFFFF" fill-opacity="0.04" transform="skewX(-18)" class="shine-sweep"/></g>'
    )
    css = (
        "@keyframes trophyGlow{0%,100%{opacity:1;}50%{opacity:.84;}}"
        "@keyframes shineSweep{0%{transform:translateX(0) skewX(-18deg);}100%{transform:translateX(1160px) skewX(-18deg);}}"
        "@keyframes emblemPulse{0%,100%{stroke-opacity:1;}50%{stroke-opacity:.45;}}"
        ".trophy-card{animation:trophyGlow 4s ease-in-out infinite;}"
        ".shine-sweep{animation:shineSweep 5.5s ease-in-out infinite;}"
        ".emblem-pulse{animation:emblemPulse 2.8s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Trophy Cabinet")


def render_achievements(
    gh: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 900, 232
    milestones = [
        ("Repository Builder", gh["public_repos"], 20, "repos", PALETTE["tangerine"]),
        ("Commit Contributor", gh["commits"], 250, "commits", PALETTE["butter"]),
        ("PR Collaborator", gh["prs"], 25, "PRs", PALETTE["sage"]),
        ("Issue Reporter", gh["issues"], 15, "issues", PALETTE["blush"]),
        ("Star Collector", gh["stars"], 25, "stars", PALETTE["butter"]),
        ("Longest Streak", gh["longest_streak"], 30, "days", PALETTE["tangerine"]),
    ]

    cols = 3
    card_w = 274
    card_h = 62
    gap_x = 11
    gap_y = 12
    start_x = 28
    start_y = 74

    items = []
    for idx, (title, val, target, unit, color) in enumerate(milestones):
        row = idx // cols
        col = idx % cols
        mx = start_x + col * (card_w + gap_x)
        my = start_y + row * (card_h + gap_y)
        pct = min(1.0, val / target) if target > 0 else 0.0
        fill_w = max(8.0, 246 * pct) if val > 0 else 0.0
        tier = "UNLOCKED" if val > 0 else "0 RECORDED"
        items.append(
            f'<g transform="translate({mx},{my})">'
            f'<rect width="{card_w}" height="{card_h}" rx="10" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border"]}"/>'
            f'<text x="14" y="23" class="sans-b" font-size="12.5" fill="{PALETTE["text"]}">{esc(title)}</text>'
            f'<text x="260" y="23" text-anchor="end" class="mono-b" font-size="11.5" fill="{color}">{val:,} {esc(unit)}</text>'
            f'<rect x="14" y="34" width="246" height="6" rx="3" fill="{PALETTE["bg"]}"/>'
            + (
                f'<rect x="14" y="34" width="{fill_w:.1f}" height="6" rx="3" fill="{color}" class="ach-bar" style="animation-delay:{idx * 0.1:.1f}s"/>'
                if fill_w > 0
                else ""
            )
            + f'<text x="14" y="53" class="mono" font-size="9" fill="{PALETTE["muted"]}">Target milestone: {target} {esc(unit)}</text>'
            + f'<text x="260" y="53" text-anchor="end" class="mono-b" font-size="9" fill="{color if val > 0 else PALETTE["muted"]}">{tier}</text>'
            + "</g>"
        )

    body = (
        card_frame(w, h, PALETTE["sage"])
        + f'<text x="30" y="42" class="display" font-size="18" fill="{PALETTE["text"]}">GitHub Achievements</text>'
        + f'<text x="234" y="42" class="mono-b" font-size="10" fill="{PALETTE["sage"]}">MEASURED FROM GRAPHQL METRICS (NO FABRICATED BADGES)</text>'
        + status_pill(872, 24, gh["is_sample"], "API VERIFIED")
        + f'<line x1="28" y1="58" x2="872" y2="58" stroke="{PALETTE["border_soft"]}"/>'
        + "".join(items)
    )
    css = (
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        "@keyframes barGrow{from{transform:scaleX(.2);}to{transform:scaleX(1);}}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
        ".ach-bar{transform-box:fill-box;transform-origin:left center;animation:barGrow 1s ease-out both;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "GitHub Achievements")


def render_competitive_card(
    cp: dict[str, Any],
    icons_data: dict[str, Any],
    embedder: FontEmbedder,
    static: bool,
) -> str:
    w, h = 440, 152
    c = cp["color"]
    plat_icon = icons_data["platforms"][cp["platform"]]
    icon_svg = render_icon(plat_icon["paths"], 28, 28, 22, c)

    stat_boxes = []
    for i, lbl in enumerate(cp["metric_labels"]):
        bx = 26 + i * 132
        stat_boxes.append(
            f'<rect x="{bx}" y="78" width="124" height="48" rx="8" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border_soft"]}"/>'
            f'<text x="{bx + 62}" y="100" text-anchor="middle" class="mono-b" font-size="13" fill="{c}">—</text>'
            f'<text x="{bx + 62}" y="117" text-anchor="middle" class="sans" font-size="9.5" fill="{PALETTE["muted"]}">{esc(lbl)}</text>'
        )

    body = (
        card_frame(w, h, c)
        + f'<circle cx="39" cy="39" r="16" fill="{c}" fill-opacity="0.12" class="cp-halo"/>'
        + icon_svg
        + f'<text x="62" y="40" class="display" font-size="15.5" fill="{PALETTE["text"]}">{esc(cp["name"])}</text>'
        + f'<text x="62" y="55" class="mono" font-size="9.5" fill="{PALETTE["muted"]}">{esc(cp["placeholder_url"])}</text>'
        + f'<rect x="268" y="25" width="146" height="22" rx="11" fill="{PALETTE["surface_alt"]}" stroke="{c}" stroke-opacity="0.5"/>'
        + f'<circle cx="279" cy="36" r="3" fill="{c}" class="pulse-dot"/>'
        + f'<text x="346" y="39" text-anchor="middle" class="mono-b" font-size="9" fill="{c}">PLACEHOLDER · PENDING</text>'
        + "".join(stat_boxes)
    )
    css = (
        "@keyframes cpHalo{0%,100%{opacity:.55;transform:scale(.95);}50%{opacity:1;transform:scale(1.08);}}"
        "@keyframes pulseDot{0%,100%{opacity:1;}50%{opacity:.4;}}"
        ".cp-halo{transform-box:fill-box;transform-origin:center;animation:cpHalo 3s ease-in-out infinite;}"
        ".pulse-dot{animation:pulseDot 2.2s ease-in-out infinite;}"
    )
    return wrap_svg(
        w,
        h,
        body,
        css,
        embedder,
        static,
        f"{cp['name']} Competitive Programming Card (Placeholder)",
    )


def render_project_card(
    proj: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 440, 236
    c = proj["accent"]

    if proj["visual"] == "bars":
        visual = (
            f'<rect x="336" y="44" width="10" height="26" rx="2" fill="{c}" fill-opacity="0.45" class="pbar" style="animation-delay:0s"/>'
            f'<rect x="351" y="32" width="10" height="38" rx="2" fill="{c}" fill-opacity="0.7" class="pbar" style="animation-delay:.2s"/>'
            f'<rect x="366" y="24" width="10" height="46" rx="2" fill="{c}" class="pbar" style="animation-delay:.4s"/>'
            f'<rect x="381" y="38" width="10" height="32" rx="2" fill="{c}" fill-opacity="0.6" class="pbar" style="animation-delay:.6s"/>'
            f'<rect x="396" y="28" width="10" height="42" rx="2" fill="{c}" fill-opacity="0.85" class="pbar" style="animation-delay:.8s"/>'
        )
    elif proj["visual"] == "tree":
        visual = (
            f'<line x1="371" y1="32" x2="349" y2="56" stroke="{c}" stroke-width="1.6" stroke-opacity="0.7"/>'
            f'<line x1="371" y1="32" x2="393" y2="56" stroke="{c}" stroke-width="1.6" stroke-opacity="0.7"/>'
            f'<circle cx="371" cy="30" r="7" fill="{c}" class="pnode"/>'
            f'<circle cx="349" cy="58" r="6" fill="{c}" fill-opacity="0.75" class="pnode" style="animation-delay:.5s"/>'
            f'<circle cx="393" cy="58" r="6" fill="{c}" fill-opacity="0.55" class="pnode" style="animation-delay:1s"/>'
        )
    elif proj["visual"] == "forecast":
        visual = (
            f'<polyline points="334,64 352,50 368,54 384,36 406,26" stroke="{c}" stroke-width="2.4" stroke-dasharray="140" fill="none" stroke-linecap="round" class="proj-line"/>'
            f'<circle cx="406" cy="26" r="4.5" fill="{c}" class="pnode"/>'
        )
    else:
        visual = (
            f'<circle cx="374" cy="46" r="22" stroke="{c}" stroke-opacity="0.35" stroke-width="1.3"/>'
            f'<circle cx="374" cy="46" r="13" stroke="{c}" stroke-opacity="0.55" stroke-width="1.3"/>'
            f'<polygon points="374,26 392,44 380,62 358,52" fill="{c}" fill-opacity="0.32" stroke="{c}" stroke-width="1.4" class="pradar"/>'
            f'<line x1="374" y1="46" x2="374" y2="24" stroke="{c}" stroke-width="1.6" class="radar-sweep"/>'
        )

    summary_lines = "".join(
        f'<text x="28" y="{120 + i * 19}" class="sans" font-size="12" fill="{PALETTE["text_soft"]}">{esc(line)}</text>'
        for i, line in enumerate(proj["summary"])
    )

    pills = []
    px = 28
    for tag in proj["stack"]:
        pw = len(tag) * 6.8 + 18
        if px + pw > 414:
            break
        pills.append(
            f'<g transform="translate({px}, 182)">'
            f'<rect width="{pw:.1f}" height="24" rx="12" fill="{PALETTE["surface_alt"]}" stroke="{c}" stroke-opacity="0.45"/>'
            f'<text x="{pw / 2:.1f}" y="15.5" text-anchor="middle" class="mono-b" font-size="9.5" fill="{c}">{esc(tag)}</text>'
            f"</g>"
        )
        px += pw + 7

    body = (
        card_frame(w, h, c)
        + f'<rect x="28" y="28" width="40" height="22" rx="6" fill="{c}" fill-opacity="0.16" stroke="{c}" stroke-opacity="0.5"/>'
        + f'<text x="48" y="42.5" text-anchor="middle" class="mono-b" font-size="10.5" fill="{c}">{esc(proj["num"])}</text>'
        + visual
        + f'<text x="28" y="88" class="display" font-size="17" fill="{PALETTE["text"]}">{esc(proj["title"])}</text>'
        + summary_lines
        + "".join(pills)
    )
    css = (
        "@keyframes pbarWave{0%,100%{transform:scaleY(1);}50%{transform:scaleY(.62);}}"
        "@keyframes pnodePulse{0%,100%{transform:scale(1);opacity:1;}50%{transform:scale(1.22);opacity:.72;}}"
        "@keyframes drawForecast{0%{stroke-dashoffset:140;}50%,100%{stroke-dashoffset:0;}}"
        "@keyframes radarSpin{from{transform:rotate(0deg);}to{transform:rotate(360deg);}}"
        ".pbar{transform-box:fill-box;transform-origin:bottom center;animation:pbarWave 2.4s ease-in-out infinite;}"
        ".pnode{transform-box:fill-box;transform-origin:center;animation:pnodePulse 2.4s ease-in-out infinite;}"
        ".proj-line{animation:drawForecast 3.4s ease-in-out infinite;}"
        ".pradar{transform-box:fill-box;transform-origin:center;animation:pnodePulse 3s ease-in-out infinite;}"
        ".radar-sweep{transform-origin:374px 46px;animation:radarSpin 4.5s linear infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, proj["title"])


def render_socials(
    icons_data: dict[str, Any], embedder: FontEmbedder, static: bool
) -> str:
    w, h = 900, 146
    contacts = [
        ("email", "Email", PROFILE["email"], PALETTE["tangerine"], 28),
        ("github", "GitHub", "github.com/somesh-a", PALETTE["sage"], 314),
        ("linkedin", "LinkedIn", "in/somesh-waran-a-a34457273", PALETTE["butter"], 600),
    ]
    cards = []
    for idx, (key, title, handle, color, x) in enumerate(contacts):
        icon_paths = icons_data["platforms"][key]["paths"]
        icon_svg = render_icon(icon_paths, x + 16, 76, 22, color)
        cards.append(
            f'<g class="social-pill" style="animation-delay:{idx * 0.25:.2f}s">'
            f'<rect x="{x}" y="62" width="272" height="54" rx="10" fill="{PALETTE["surface_alt"]}" stroke="{PALETTE["border"]}"/>'
            f'<rect x="{x}" y="72" width="3" height="34" rx="1.5" fill="{color}"/>'
            f"{icon_svg}"
            f'<text x="{x + 48}" y="83" class="mono-b" font-size="10" fill="{color}" letter-spacing="0.5">{esc(title.upper())}</text>'
            f'<text x="{x + 48}" y="102" class="sans-sb" font-size="11.5" fill="{PALETTE["text"]}">{esc(handle)}</text>'
            f"</g>"
        )

    body = (
        card_frame(w, h, PALETTE["tangerine"])
        + f'<text x="30" y="42" class="display" font-size="17" fill="{PALETTE["text"]}">Socials &amp; Contact</text>'
        + f'<text x="870" y="42" text-anchor="end" class="mono" font-size="10" fill="{PALETTE["muted"]}">OPEN TO AI ENGINEER · DATA SCIENTIST · DATA ANALYST ROLES</text>'
        + "".join(cards)
    )
    css = (
        "@keyframes socialFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-1.8px);}}"
        ".social-pill{animation:socialFloat 4s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Social Links and Contact")


def render_footer(embedder: FontEmbedder, static: bool) -> str:
    w, h = 900, 122
    sparkles = [
        (92, 34, PALETTE["tangerine"], "0s"),
        (184, 52, PALETTE["butter"], ".6s"),
        (722, 48, PALETTE["sage"], "1.1s"),
        (816, 32, PALETTE["blush"], "1.6s"),
    ]
    spark_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="2.2" fill="{sc}" class="twinkle" style="animation-delay:{sd}"/>'
        for sx, sy, sc, sd in sparkles
    )
    body = (
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" fill="{PALETTE["bg"]}" stroke="{PALETTE["border"]}"/>'
        f'<defs><clipPath id="ftr-clip"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15"/></clipPath></defs>'
        f'<g clip-path="url(#ftr-clip)">'
        f'<path class="wave-a" d="M-60 76 Q 160 44 420 76 T 960 76 L 960 124 L -60 124 Z" fill="{PALETTE["tangerine"]}" fill-opacity="0.16"/>'
        f'<path class="wave-b" d="M-60 88 Q 210 58 460 88 T 960 88 L 960 124 L -60 124 Z" fill="{PALETTE["sage"]}" fill-opacity="0.14"/>'
        f'<path class="wave-c" d="M-60 98 Q 240 74 520 98 T 960 98 L 960 124 L -60 124 Z" fill="{PALETTE["blush"]}" fill-opacity="0.13"/>'
        f"</g>"
        + spark_svg
        + f'<text x="450" y="45" text-anchor="middle" class="display" font-size="16" fill="{PALETTE["text"]}">{esc(PROFILE["name"])} · @{esc(PROFILE["username"])}</text>'
        + f'<text x="450" y="68" text-anchor="middle" class="mono" font-size="11" fill="{PALETTE["butter"]}">Thanjavur, Tamil Nadu, India  ·  B.Tech AI &amp; Data Science (2025)</text>'
    )
    css = (
        "@keyframes waveSlideA{0%,100%{transform:translateX(0);}50%{transform:translateX(-22px);}}"
        "@keyframes waveSlideB{0%,100%{transform:translateX(0);}50%{transform:translateX(22px);}}"
        "@keyframes twinkle{0%,100%{opacity:1;transform:scale(1);}50%{opacity:.25;transform:scale(.6);}}"
        ".wave-a{animation:waveSlideA 7s ease-in-out infinite;}"
        ".wave-b{animation:waveSlideB 9s ease-in-out infinite;}"
        ".wave-c{animation:waveSlideA 11s ease-in-out infinite;}"
        ".twinkle{transform-box:fill-box;transform-origin:center;animation:twinkle 2.8s ease-in-out infinite;}"
    )
    return wrap_svg(w, h, body, css, embedder, static, "Animated Profile Footer")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render animated SVG cards for @somesh-a GitHub profile."
    )
    parser.add_argument(
        "--user",
        default=os.environ.get("GITHUB_USER", PROFILE["username"]),
        help="GitHub login to query via GraphQL (default: somesh-a)",
    )
    parser.add_argument(
        "--static",
        action="store_true",
        default=os.environ.get("STATIC") == "1",
        help="Disable SVG animations (also controlled via STATIC=1)",
    )
    args = parser.parse_args()

    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    icons_data = load_icons()
    avatar_uri = load_avatar_data_uri()
    embedder = FontEmbedder(FONTS_DIR)
    gh = fetch_github_data(args.user)

    outputs: dict[str, str] = {
        "header.svg": render_header(avatar_uri, embedder, args.static),
        "intro-chat.svg": render_intro_chat(avatar_uri, embedder, args.static),
        "tech-stack.svg": render_tech_stack(icons_data, embedder, args.static),
        "github-stats.svg": render_github_stats(gh, embedder, args.static),
        "languages.svg": render_languages(gh, embedder, args.static),
        "streak.svg": render_streak(gh, embedder, args.static),
        "activity-ribbon.svg": render_activity_ribbon(gh, embedder, args.static),
        "tetris.svg": render_tetris(gh, embedder, args.static),
        "trophies.svg": render_trophies(embedder, args.static),
        "achievements.svg": render_achievements(gh, embedder, args.static),
        "socials.svg": render_socials(icons_data, embedder, args.static),
        "footer.svg": render_footer(embedder, args.static),
    }

    for cp in COMPETITIVE_PROFILES:
        outputs[cp["file"]] = render_competitive_card(cp, icons_data, embedder, args.static)

    for proj in PROJECTS:
        outputs[proj["file"]] = render_project_card(proj, embedder, args.static)

    for filename, svg_content in outputs.items():
        (CARDS_DIR / filename).write_text(svg_content, encoding="utf-8")

    mode = "STATIC=1" if args.static else "ANIMATED"
    source = f"SAMPLE ({gh['sample_reason']})" if gh["is_sample"] else "GITHUB GRAPHQL LIVE"
    fonts_msg = "embedded subset WOFF2" if embedder.available else "system font fallback"
    avatar_msg = "avatar embedded" if avatar_uri else "avatar fallback"
    print(f"Rendered {len(outputs)} cards to {CARDS_DIR} [{mode} | {source} | {fonts_msg} | {avatar_msg}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
