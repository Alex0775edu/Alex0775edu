#!/usr/bin/env python3
"""Regenerate streak.svg from GitHub's own contribution data.

Reads the last 12 months of contributions for the repository owner (GraphQL
contributionsCollection on the user), then draws the panel used on the profile
README: current streak, longest streak, total public contributions and a 30-day
sparkline, in the same palette and type as profile-header.svg.

The query asks for the user by login rather than for "viewer": in Actions the
token belongs to the github-actions bot, so "viewer" would return the bot's
calendar, not the profile's. Asking by login returns the public calendar, which
is the number a visitor sees.

Standard library only. Nothing is written unless the numbers look sane, so a
failed API call can never overwrite a good file with an empty or zeroed one.
"""

import json
import math
import os
import sys
import tempfile
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API = "https://api.github.com/graphql"
OUT = Path(__file__).resolve().parents[1] / "streak.svg"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def fetch_calendar():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("no token: set GH_TOKEN or GITHUB_TOKEN")

    login = os.environ.get("GITHUB_REPOSITORY_OWNER") or "Alex0775edu"
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=364)
    payload = {
        "query": QUERY,
        "variables": {
            "login": login,
            "from": start.isoformat() + "T00:00:00Z",
            "to": today.isoformat() + "T23:59:59Z",
        },
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "streak-svg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)

    if body.get("errors"):
        sys.exit("graphql errors: %s" % json.dumps(body["errors"])[:500])

    user = body["data"].get("user")
    if not user:
        sys.exit("no user %r in the response" % login)
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = []
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            days.append((day["date"], int(day["contributionCount"])))
    days.sort()
    return days, int(cal["totalContributions"])


def streaks(days):
    """Return (current, longest) in days.

    A streak that is still alive counts today if today has a contribution, or
    ends yesterday if today is still empty.
    """
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1

    longest = 0
    run = 0
    prev = None
    for day, count in days:
        if count > 0:
            if prev and (date.fromisoformat(day) - date.fromisoformat(prev)).days == 1:
                run += 1
            else:
                run = 1
            longest = max(longest, run)
        else:
            run = 0
        prev = day
    return current, longest


def build_svg(current, longest, total, last30, updated):
    w, gap = 9, 4
    n = len(last30)
    span = n * w + (n - 1) * gap
    x0 = 1126 - span
    base, maxh = 104, 42
    peak = max(last30) if last30 else 0
    root = math.sqrt(peak) if peak else 1

    bars = []
    for i, value in enumerate(last30):
        height = max(3, round(maxh * math.sqrt(value) / root)) if value else 3
        x = x0 + i * (w + gap)
        y = base - height
        opacity = 0.95 if i >= n - 8 else 0.55
        if not value:
            opacity = 0.14
        bars.append(
            '<rect x="%d" y="%d" width="%d" height="%d" rx="2" fill="#ff3b30" opacity="%s"/>'
            % (x, y, w, height, opacity)
        )
    bars = "\n  ".join(bars)

    alt = ("Contribution activity: %d day current streak, %d day longest streak, "
           "%d public contributions in the last 12 months. Updated %s."
           % (current, longest, total, updated.title()))

    return """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="160" viewBox="0 0 1200 160" role="img" aria-label="%s">
  <defs>
    <linearGradient id="panel" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#050506"/>
      <stop offset="1" stop-color="#120607"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.08" cy="0" r="0.9">
      <stop offset="0" stop-color="#ff3b30" stop-opacity="0.16"/>
      <stop offset="1" stop-color="#ff3b30" stop-opacity="0"/>
    </radialGradient>
    <style>
      .label { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; font-size: 12.5px; letter-spacing: 2.6px; fill: #ff6b5e; }
      .num { font-family: Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif; font-size: 44px; font-weight: 600; letter-spacing: -0.5px; fill: #f3f7fa; }
      .cap { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; font-size: 11px; letter-spacing: 1.6px; fill: #8a8a92; }
      .unit { font-family: Inter, "Segoe UI", system-ui, -apple-system, Helvetica, Arial, sans-serif; font-size: 13px; fill: #c9c9d1; }
    </style>
  </defs>

  <rect width="1200" height="160" rx="12" fill="url(#panel)"/>
  <rect width="1200" height="160" rx="12" fill="url(#glow)"/>
  <line x1="0" y1="0.5" x2="1200" y2="0.5" stroke="#2a0808" stroke-width="1"/>

  <text class="label" x="48" y="28">CONTRIBUTION ACTIVITY</text>
  <text class="cap" x="1152" y="28" text-anchor="end">UPDATED · %s</text>

  <text class="num" x="48" y="88">%d<tspan class="unit" dx="8">days</tspan></text>
  <text class="cap" x="48" y="114">CURRENT STREAK</text>

  <text class="num" x="288" y="88">%d<tspan class="unit" dx="8">days</tspan></text>
  <text class="cap" x="288" y="114">LONGEST STREAK</text>

  <text class="num" x="528" y="88">%d</text>
  <text class="cap" x="528" y="114">PUBLIC CONTRIBUTIONS,</text>
  <text class="cap" x="528" y="130">LAST 12 MONTHS</text>

  <g>
  %s
  </g>
  <line x1="%d" y1="104.5" x2="%d" y2="104.5" stroke="#3a0a0a" stroke-width="1"/>
  <text class="cap" x="%d" y="130" text-anchor="end">LAST 30 DAYS</text>
</svg>
""" % (alt, updated, current, longest, total, bars, x0 - 8, x0 + span + 2, x0 + span)


def main():
    days, total = fetch_calendar()

    # Guard rails: a bad response must never reach the file.
    if len(days) < 300:
        sys.exit("refusing to write: only %d days in the calendar" % len(days))
    if total <= 0:
        sys.exit("refusing to write: total contributions came back as 0")

    current, longest = streaks(days)
    last30 = [count for _, count in days[-30:]]
    last_day = date.fromisoformat(days[-1][0])
    updated = "%d %s %d" % (last_day.day, MONTHS[last_day.month - 1], last_day.year)

    svg = build_svg(current, longest, total, last30, updated)

    if len(svg) < 3000 or "<svg" not in svg or svg.count("<rect") < 30:
        sys.exit("refusing to write: generated SVG looks wrong (%d bytes)" % len(svg))

    handle, tmp = tempfile.mkstemp(dir=str(OUT.parent), suffix=".svg.tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as fh:
            fh.write(svg)
        os.replace(tmp, OUT)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

    print("current %d, longest %d, total %d, updated %s" % (current, longest, total, updated))


if __name__ == "__main__":
    main()

