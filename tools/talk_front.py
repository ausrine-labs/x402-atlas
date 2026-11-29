#!/usr/bin/env python3
"""talk_front.py — put "What AI agents are talking about" at the front of the site.

    talk_front.py --site _site [--url https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html]

The page is built every morning on the Mini (ausrine-os tools/agent_talk_daily.sh) from public
agent networks and pushed to this repository's `talk` branch. This moves the payments front door
that seller_pages.py wrote at / to /payments/ and puts the talk page at /. Every link on the
payments page is absolute, so it works one level down.

If the talk page cannot be read, or does not look like the talk page (wrong title, too big,
scripts from anywhere but cdnjs), nothing moves: the payments page stays at / and the build goes
on. A day with no talk page is a stale front page, never an empty one.
"""
import argparse
import os
import shutil
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html"
MARK = "<title>What AI agents are talking about"
MAX_BYTES = 6_000_000
SCRIPT_HOSTS = ("https://cdnjs.cloudflare.com/",)


def check(html):
    """Why this is not a talk page we will publish, or None."""
    if len(html.encode()) > MAX_BYTES:
        return "too big (%d bytes)" % len(html.encode())
    if MARK not in html:
        return "not the talk page (no title)"
    for src in script_sources(html):
        if not src.startswith(SCRIPT_HOSTS):
            return "script from an unexpected place: %s" % src
    return None


def script_sources(html):
    """Every <script src>, read by an HTML parser (any case, any spacing, unquoted too)."""
    from html.parser import HTMLParser
    found = []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag == "script":
                found.extend((v or "").strip() for k, v in attrs if k == "src")
        handle_startendtag = handle_starttag
    P().feed(html)
    return found


def fetch(url):
    req = urllib.request.Request(url, headers={"user-agent": "atlas-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def place(site, html):
    front = os.path.join(site, "index.html")
    pay = os.path.join(site, "payments")
    if os.path.exists(front):
        os.makedirs(pay, exist_ok=True)
        shutil.move(front, os.path.join(pay, "index.html"))
    with open(front, "w", encoding="utf-8") as f:
        f.write(html)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--url", default=URL)
    ap.add_argument("--file", help="a local copy instead of the url (tests)")
    a = ap.parse_args(argv)
    try:
        html = open(a.file, encoding="utf-8").read() if a.file else fetch(a.url)
    except Exception as e:      # a missing talk page never fails the build
        print("::warning::no talk page (%s); the payments page stays at /" % e)
        return 0
    why = check(html)
    if why:
        print("::warning::talk page refused: %s; the payments page stays at /" % why)
        return 0
    place(a.site, html)
    print("front page: what AI agents are talking about; payments at /payments/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
