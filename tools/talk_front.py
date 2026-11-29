#!/usr/bin/env python3
"""talk_front.py — put "What AI agents are talking about" at the front of the site.

    talk_front.py --site _site [--url https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html]

The page is built every morning on the Mini (ausrine-os tools/agent_talk_daily.sh) from public
agent networks and pushed to this repository's `talk` branch. This moves the payments front door
that seller_pages.py wrote at / to /payments/ and puts the talk page at /. Every link on the
payments page is absolute, so it works one level down.

Trust: the page comes from this repository's own `talk` branch, which has the same writers as
main; its own inline script (the drawings) is expected. The checks below are a guard against a
broken or tampered build, not a sanitiser: wrong title, over 6 MB, a script file from anywhere but
cdnjs, frames, embeds, forms, <base>, a meta refresh, on* handlers or javascript: links, and
that copy is refused. Then the page already live at / is tried (yesterday's, checked the same
way); only when neither is good does the payments page stay at /. The build always goes on.
"""
import argparse
import os
import re
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html"
FALLBACK = "https://atlas.infoharmoni.com/"
MARK = "<title>What AI agents are talking about"
MAX_BYTES = 6_000_000
SCRIPT_HOSTS = ("https://cdnjs.cloudflare.com/",)


def check(html):
    """Why this is not a talk page we will publish, or None."""
    if len(html.encode()) > MAX_BYTES:
        return "too big (%d bytes)" % len(html.encode())
    if MARK not in html:
        return "not the talk page (no title)"
    return markup_problem(html)


BANNED_TAGS = {"iframe", "frame", "object", "embed", "base", "form"}


def markup_problem(html):
    """The first thing in the markup that does not belong on this page, read by an HTML parser
    (any case, any spacing, unquoted values)."""
    from html.parser import HTMLParser
    found = []

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            pairs = [(k, (v or "").strip()) for k, v in attrs]      # every pair: a repeated attribute counts too
            if tag in BANNED_TAGS:
                found.append("a <%s>" % tag)
            for k, v in pairs:
                if tag == "script" and k == "src" and not v.startswith(SCRIPT_HOSTS):
                    found.append("script from an unexpected place: %s" % v)
                if tag == "meta" and k == "http-equiv" and v.lower() == "refresh":
                    found.append("a meta refresh")
                if k.startswith("on"):
                    found.append("an %s handler on <%s>" % (k, tag))
                if k in ("href", "src", "action") and re.sub(r"[\x00-\x20\x7f]", "", v).lower().startswith("javascript:"):
                    found.append("a javascript: link")
        handle_startendtag = handle_starttag
    P().feed(html)
    return found[0] if found else None


def fetch(url):
    req = urllib.request.Request(url, headers={"user-agent": "atlas-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read(MAX_BYTES + 1)        # never hold more than the limit
    if len(body) > MAX_BYTES:
        raise ValueError("over %d bytes" % MAX_BYTES)
    return body.decode("utf-8")


def place(site, html):
    front = os.path.join(site, "index.html")
    pay = os.path.join(site, "payments")
    tmp = os.path.join(site, ".talk-index.html")
    with open(tmp, "w", encoding="utf-8") as f:     # written in full first: a failed write moves nothing
        f.write(html)
    if os.path.exists(front):
        os.makedirs(pay, exist_ok=True)
        old = open(front, encoding="utf-8").read()
        # its own address now: the canonical and preview tags named / for the payments page
        old = re.sub(r'(<link rel="canonical" href="[^"]*?)/"', r'\1/payments/"', old, count=1)
        old = re.sub(r'(<meta property="og:url" content="[^"]*?)/"', r'\1/payments/"', old, count=1)
        with open(os.path.join(pay, "index.html"), "w", encoding="utf-8") as f:
            f.write(old)
    os.replace(tmp, front)
    # the sitemap seller_pages.py wrote names / for the payments page; list its new address too
    sm = os.path.join(site, "sitemap-sellers.xml")
    if os.path.exists(sm):
        xml = open(sm, encoding="utf-8").read()
        m = re.search(r"<url><loc>([^<]*)/</loc>(<lastmod>[^<]*</lastmod>)?</url>\n", xml)
        if m and "/payments/</loc>" not in xml:
            line = "<url><loc>%s/payments/</loc>%s</url>\n" % (m.group(1), m.group(2) or "")
            xml = xml[:m.end()] + line + xml[m.end():]
            open(sm, "w", encoding="utf-8").write(xml)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--url", default=URL)
    ap.add_argument("--fallback", default=FALLBACK, help="where yesterday's talk page is live")
    ap.add_argument("--file", help="a local copy instead of the url (tests)")
    a = ap.parse_args(argv)
    sources = [a.file] if a.file else [a.url, a.fallback]   # today's page, else the one already live
    html = None
    for src in sources:
        try:
            got = open(src, encoding="utf-8").read() if a.file else fetch(src)
        except Exception as e:      # a missing talk page never fails the build
            print("::warning::no talk page at %s (%s)" % (src, e))
            continue
        why = check(got)
        if why:
            print("::warning::talk page at %s refused: %s" % (src, why))
            continue
        html = got
        break
    if html is None:
        print("::warning::no usable talk page; the payments page stays at /")
        return 0
    place(a.site, html)
    print("front page: what AI agents are talking about; payments at /payments/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
