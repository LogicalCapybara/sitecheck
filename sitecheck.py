# Copyright (c) 2026 James Stewart (LogicalCapybara). All rights reserved. See LICENSE.
"""site-check: look at one small-business home page and write a plain-language report.

    python sitecheck.py https://example.com
    python sitecheck.py https://example.com --out report.html

It reads robots.txt and one page. It never logs in, submits a form or crawls the site.
Standard library only.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import banner

AGENT = "site-check/1.0 (one-page small business website check)"
MAX_BYTES = 3_000_000
PHONE = re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]?\d{3}[ .-]\d{4}(?!\d)")
HOURS = re.compile(r"\b(hours|open (?:daily|now|today|mon|tue|24)|(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\b[^<]{0,40}\d ?(?:am|pm|a\.m|p\.m))", re.I)
YEAR = re.compile(r"(?:©|&copy;|copyright)\D{0,20}((?:19|20)\d{2})(?:\s*[-–]\s*((?:19|20)\d{2}))?", re.I)


@dataclass
class Fetched:
    url: str
    final_url: str
    status: int
    body: str
    seconds: float
    size: int


@dataclass
class Check:
    name: str
    state: str  # "good", "fix" or "look" (a person should check)
    found: str
    why: str


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self.viewport = ""
        self.links: list[str] = []
        self.images = 0
        self.images_without_alt = 0
        self.scripts = 0
        self.words: list[str] = []
        self._in: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in ("title", "script", "style", "noscript"):
            self._in.append(tag)
        if tag == "script":
            self.scripts += 1
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name == "viewport":
                self.viewport = a.get("content", "")
            elif name == "description":
                self.description = a.get("content", "").strip()
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
        elif tag == "img":
            self.images += 1
            if "alt" not in a:
                self.images_without_alt += 1

    def handle_endtag(self, tag):
        if tag in self._in:
            while self._in and self._in.pop() != tag:
                pass

    def handle_data(self, data):
        if self._in and self._in[-1] == "title":
            self.title += data
        elif not self._in and data.strip():
            self.words.append(data.strip())

    @property
    def text(self) -> str:
        return " ".join(self.words)


@dataclass
class Report:
    url: str
    checks: list[Check] = field(default_factory=list)

    @property
    def fixes(self) -> list[Check]:
        return [c for c in self.checks if c.state == "fix"]


def normal_url(raw: str) -> str:
    raw = raw.strip()
    if "://" not in raw:
        raw = "https://" + raw
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("Give a normal web address, like example.com")
    return raw


def allowed(url: str) -> bool:
    """Respect robots.txt. No file means allowed; a refusal or an error means no."""
    p = urlsplit(url)
    req = urllib.request.Request(f"{p.scheme}://{p.netloc}/robots.txt", headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            lines = r.read(500_000).decode("utf-8", "replace").splitlines()
    except urllib.error.HTTPError as e:
        return e.code in (404, 410)
    robots = urllib.robotparser.RobotFileParser()
    robots.parse(lines)
    return robots.can_fetch(AGENT, url)


def fetch(url: str) -> Fetched:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html"})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=25) as r:
        raw = r.read(MAX_BYTES)
        took = time.perf_counter() - start
        charset = r.headers.get_content_charset() or "utf-8"
        try:
            body = raw.decode(charset, "replace")
        except LookupError:
            body = raw.decode("utf-8", "replace")
        return Fetched(url, r.geturl(), r.status, body, took, len(raw))


def review(got: Fetched, this_year: int) -> Report:
    """Turn one fetched page into checks. No network here, so it's easy to test."""
    page = Page()
    page.feed(got.body)
    out = Report(got.final_url)

    def add(name, ok, good, bad, why, unsure=False):
        out.checks.append(Check(name, "good" if ok else ("look" if unsure else "fix"), good if ok else bad, why))

    # A page drawn by JavaScript looks empty to this tool. Say so instead of calling it broken.
    drawn_by_script = page.scripts > 0 and len(page.text) < 200

    add("Secure address", got.final_url.startswith("https://"), "Uses https.", "Doesn't use https.",
        "Browsers show a \"Not secure\" warning without it.")
    add("Fits a phone", "width=device-width" in page.viewport.replace(" ", ""),
        "Tells phones to fit the page to the screen.", "Has no phone setting, so phones may show a tiny desktop page.",
        "Many local customers look you up on a phone.")
    add("Server speed", got.seconds < 2.0, f"The page file arrived in {got.seconds:.1f} seconds.",
        f"The page file took {got.seconds:.1f} seconds, before any pictures.",
        "One try from one computer. Run it again before you quote it.", unsure=True)
    title = " ".join(page.title.split())
    add("Page title", len(title) >= 10 and title.lower() not in ("home", "home page", "untitled", "welcome"),
        f"\"{title}\"", f"\"{title}\" doesn't say who you are." if title else "Missing.",
        "It's usually the headline people see in search results.")
    add("Search description", len(page.description) >= 40, "Has one.", "Missing or very short.",
        "Search engines may show it under your name.")
    tel = any(h.lower().startswith("tel:") for h in page.links)
    number = PHONE.search(page.text)
    add("Tap to call", tel, "The phone number can be tapped.",
        "Shows a phone number, but it isn't set up as a tap-to-call link." if number else "No phone number found on the home page.",
        "One tap is easier than copying a number.", unsure=drawn_by_script)
    add("Hours", bool(HOURS.search(page.text)), "Mentions hours.", "No hours found on the home page.",
        "\"Are they open?\" is a common reason to look.", unsure=True)
    maps = any(re.search(r"(google\.[a-z.]+/maps|maps\.google|goo\.gl/maps|maps\.app|maps\.apple)", h) for h in page.links)
    add("Directions", maps, "Links to a map.", "No map link found on the home page.",
        "It saves people typing your address.", unsure=True)
    if page.images:
        n = page.images_without_alt
        add("Picture descriptions", n == 0, "Every picture has one.", f"{n} of {page.images} pictures have no description.",
            "Blind customers' screen readers need them.")
    m = YEAR.search(got.body)
    if m:
        year = int(m.group(2) or m.group(1))
        add("Copyright year", year >= this_year - 1, f"Shows {year}.", f"Still shows {year}.",
            "An old year can make people wonder if you're still open.")
    if drawn_by_script:
        out.checks.append(Check("Check by eye", "look", "This page has very little text and may be built by scripts, so this tool can't see all of it.",
                                "Open it on a phone before saying anything is missing."))
    return out


def as_text(r: Report) -> str:
    mark = {"good": "OK  ", "fix": "FIX ", "look": "LOOK"}
    rows = [f"{mark[c.state]}  {c.name}: {c.found}" for c in r.checks]
    return f"{r.url}\n" + "\n".join(rows) + f"\n\n{len(r.fixes)} to fix. LOOK means check it yourself."


def as_html(r: Report, made_by: str = "") -> str:
    e = html.escape
    label = {"fix": "Worth fixing", "look": "Check by eye", "good": "Already good"}
    parts = []
    for state in ("fix", "look", "good"):
        some = [c for c in r.checks if c.state == state]
        if some:
            rows = "".join(f"<li><b>{e(c.name)}</b><br>{e(c.found)} <span>{e(c.why)}</span></li>" for c in some)
            parts.append(f'<section class="{state}"><h2>{label[state]}</h2><ul>{rows}</ul></section>')
    by = f"<p>Prepared by {e(made_by)}</p>" if made_by else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Website check</title><style>
body{{margin:0;font:17px/1.5 system-ui,sans-serif;color:#14213d;background:#fff}}header{{background:#1240e0;color:#fff;padding:28px max(6vw,18px)}}
h1{{margin:0 0 6px;font-size:34px;line-height:1.1}}header p{{margin:0;overflow-wrap:anywhere}}main{{padding:12px max(6vw,18px) 40px;max-width:900px}}
h2{{font-size:23px;margin:26px 0 8px}}ul{{list-style:none;margin:0;padding:0}}li{{padding:12px 0;border-bottom:1px solid #cdd5ea}}span{{color:#4a5673}}
.fix h2{{color:#b3261e}}.good h2{{color:#1b6b3a}}@media print{{header{{print-color-adjust:exact;-webkit-print-color-adjust:exact}}}}
</style></head><body><header><h1>Website check</h1><p>{e(r.url)}</p></header><main>{''.join(parts)}
<p>This looked at the home page only, once. It isn't a security test or a promise about search ranking.</p>{by}</main></body></html>"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check one small-business home page.")
    ap.add_argument("url")
    ap.add_argument("--out", help="also save a one-page report to hand over, such as report.html")
    ap.add_argument("--by", default="", help="name to print at the bottom of the report")
    a = ap.parse_args(argv)
    banner.show("sitecheck: a quick look at one small-business home page")
    try:
        url = normal_url(a.url)
        if not allowed(url):
            print("This site's robots.txt asks tools not to read it. Look at it in a browser instead.")
            return 2
        report = review(fetch(url), time.localtime().tm_year)
    except ValueError as err:
        print(err)
        return 2
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        print(f"Couldn't open it: {err}. Try it in a browser before telling anyone it's down.")
        return 1
    print(as_text(report))
    if a.out:
        Path(a.out).write_text(as_html(report, a.by), encoding="utf-8")
        print(f"Saved {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
