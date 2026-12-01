#!/usr/bin/env python3
"""Fetch the public contribution calendar for a GitHub user (stdlib only)."""
import json
import os
import re
import sys
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone
from html.parser import HTMLParser

DEFAULT_USER = "dgphaney-dev"
OUT = "data/contributions.json"
URL = "https://github.com/users/{user}/contributions"

LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


class ContribParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.cells: list[tuple[str, str, int]] = []
        self.counts: dict[str, int] = {}
        self._tip_for: str | None = None
        self._tip_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in (attr_map.get("class") or ""):
            date = attr_map.get("data-date")
            cid = attr_map.get("id") or ""
            if date:
                level = LEVELS.get((attr_map.get("data-level-name") or "").upper(), 0)
                if not level and attr_map.get("data-level"):
                    level = int(attr_map["data-level"])
                self.cells.append((date, cid, level))
        elif tag == "tool-tip" and attr_map.get("for"):
            self._tip_for = attr_map["for"]
            self._tip_buf = []

    def handle_data(self, data: str) -> None:
        if self._tip_for is not None:
            self._tip_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip" and self._tip_for is not None:
            txt = "".join(self._tip_buf).strip()
            m = re.match(r"(\d+)\s+contribution", txt)
            self.counts[self._tip_for] = int(m.group(1)) if m else 0
            self._tip_for = None
            self._tip_buf = []


def fetch(user: str) -> list[dict]:
    req = urllib.request.Request(
        URL.format(user=user),
        headers={"User-Agent": "Mozilla/5.0 (profile-art)", "X-Requested-With": "XMLHttpRequest"},
    )
    html_text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
    parser = ContribParser()
    parser.feed(html_text)
    days = [
        {"date": date, "count": parser.counts.get(cid, 0), "level": level}
        for date, cid, level in parser.cells
    ]
    days.sort(key=lambda d: d["date"])
    return days


def derive(days: list[dict]) -> dict:
    total = sum(d["count"] for d in days)
    best = max(days, key=lambda d: d["count"]) if days else {"date": "", "count": 0}

    cur = longest = run = 0
    for d in days:
        if d["count"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    # Keep active streak intact if today still has 0 commits
    trailing = days[:-1] if days and days[-1]["count"] == 0 else days
    for d in reversed(trailing):
        if d["count"] > 0:
            cur += 1
        else:
            break

    months = OrderedDict()
    for d in days:
        m = d["date"][:7]
        months[m] = months.get(m, 0) + d["count"]

    return {
        "total": total,
        "current_streak": cur,
        "longest_streak": longest,
        "best_day": {"date": best["date"], "count": best["count"]},
        "months": months,
    }


def main() -> None:
    user = os.environ.get("GH_USERNAME") or (sys.argv[1] if len(sys.argv) > 1 else DEFAULT_USER)
    days = fetch(user)
    if not days:
        raise SystemExit("[fetch] no day cells found")
    stats = derive(days)
    payload = {
        "user": user,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "days": days,
        "stats": stats,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"[fetch] {len(days)} days, {stats['total']} contributions -> {OUT}")


if __name__ == "__main__":
    main()
