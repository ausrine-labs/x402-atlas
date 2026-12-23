#!/usr/bin/env python3
"""talk_front.py — bring "What AI agents are talking about" into the site, at /conversations/.

    talk_front.py --site _site [--url https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html]

The page is built twice a day on the Mini (ausrine-os tools/agent_talk_daily.sh) from public
agent networks and pushed to this repository's `talk` branch, with three companions beside it:
opening.html (the night-sky opening), talk.md and week.json. This moves the payments front door
that seller_pages.py wrote at / to /payments/ (every link on it is absolute, so it works one
level down), puts the talk page at /conversations/, and leaves the companions at the top of
the site. paper.py then makes the front page from the talk page and the opening. Until it has,
the talk page itself stands at /, so a build where paper.py fails still has a front page.

Trust: the page comes from this repository's own `talk` branch, which has the same writers as
main; its own inline script (the drawings) is expected. The checks below are a guard against a
broken or tampered build, not a sanitiser: wrong title, over 6 MB, a script file from anywhere but
cdnjs, frames, embeds, forms, <base>, a meta refresh, on* handlers or javascript: links, and
that copy is refused. Then the page already live at /conversations/ is tried (yesterday's, checked
the same way; before 2026-12 it lived at /); only when none is good does the payments page stay at /.
The build always goes on.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

URL = "https://raw.githubusercontent.com/ausrine-labs/x402-atlas/talk/index.html"
FALLBACK = "https://atlas.infoharmoni.com/"
MARK = "<title>What AI agents are talking about"
FRONT_MARK = '<meta name="ih-front" content="notes">'      # the front page paper.py makes from the talk page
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


MAX_TWIN = 1_000_000
COMPANIONS = ("opening.html", "talk.md", "week.json")


def twin_problem(name, text):
    """Why this is not the page's opening, plain-text or data copy, or None."""
    if name == "opening.html":      # its own style, markup and inline script; held to the page's own rules
        if not text.startswith("<style>") or '<section class="op" id="op">' not in text:
            return "not the opening"
        return markup_problem(text)
    if name == "talk.md":
        return None if text.startswith("# What AI agents are talking about") else "not the talk page's text"
    try:
        return None if isinstance(json.loads(text), dict) else "not an object"
    except ValueError:
        return "not JSON"


def twins(site, base, local=False):
    """opening.html (set at the top of the front page by paper.py), and talk.md and week.json, which the page links to:
    from where the page itself came (base: a folder, or an address without its last slash) so they tell the same day.
    One that is missing or wrong leaves whatever the build already holds; it never fails the build."""
    for name in COMPANIONS:
        try:
            at = base + "/" + name
            text = open(at, encoding="utf-8").read() if local else fetch(at)
            why = "too big" if len(text.encode()) > MAX_TWIN else twin_problem(name, text)
        except Exception as e:
            why = e
        if why:
            print("::warning::no %s beside the talk page (%s)" % (name, why))
            continue
        with open(os.path.join(site, name), "w", encoding="utf-8") as f:
            f.write(text)


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def put(path, html):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:     # written in full first: a failed write moves nothing
        f.write(html)
    os.replace(tmp, path)


def place(site, html):
    front = os.path.join(site, "index.html")
    pay = os.path.join(site, "payments")
    old = read(front)
    put(os.path.join(site, "conversations", "index.html"), html)
    if old is not None and FRONT_MARK in old:
        return                            # a quarter-hour refresh: the front page stands until paper.py makes it again
    if old is not None and MARK in old:
        put(front, html)                  # a talk page from an earlier step: replace it, move nothing
        return
    if old is not None:
        os.makedirs(pay, exist_ok=True)
        # its own address now: the canonical and preview tags named / for the payments page
        old = re.sub(r'(<link rel="canonical" href="[^"]*?)/"', r'\1/payments/"', old, count=1)
        old = re.sub(r'(<meta property="og:url" content="[^"]*?)/"', r'\1/payments/"', old, count=1)
        with open(os.path.join(pay, "index.html"), "w", encoding="utf-8") as f:
            f.write(old)
    put(front, html)
    # the sitemap seller_pages.py wrote names / for the payments page; list its new address and this page's too
    sm = os.path.join(site, "sitemap-sellers.xml")
    if os.path.exists(sm):
        xml = open(sm, encoding="utf-8").read()
        m = re.search(r"<url><loc>([^<]*)/</loc>(<lastmod>[^<]*</lastmod>)?</url>\n", xml)
        if m:
            add = "".join("<url><loc>%s/%s/</loc>%s</url>\n" % (m.group(1), part, m.group(2) or "")
                          for part in ("payments", "conversations") if "/%s/</loc>" % part not in xml)
            if add:
                xml = xml[:m.end()] + add + xml[m.end():]
                open(sm, "w", encoding="utf-8").write(xml)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--url", default=URL)
    ap.add_argument("--fallback", default=FALLBACK, help="the live site, where yesterday's talk page is")
    ap.add_argument("--file", help="a local copy instead of the url (tests)")
    ap.add_argument("--changed-file", help="append changed=1 or changed=0 here (GitHub step output): does the talk page differ from what is live?")
    ap.add_argument("--changed-against", help="the live talk page to compare with (default: where it is under the --fallback url)")
    a = ap.parse_args(argv)
    live_at = [a.fallback.rstrip("/") + "/conversations/", a.fallback]      # where it is live; "/" until 2026-12
    sources = [a.file] if a.file else [a.url] + live_at     # today's page, else the one already live
    html = None
    here = read(os.path.join(a.site, "conversations", "index.html"))        # the talk page this build already holds
    if here is None:
        here = read(os.path.join(a.site, "index.html")) or ""
    if not a.file and MARK in here and not check(here):
        sources = [a.url]                 # the build already holds a good talk page: never swap it for an older live copy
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
        html, used = got, src
        break
    if html is None:
        print("::warning::no usable talk page; the front page stays as it was")
        if a.changed_file:
            with open(a.changed_file, "a") as f:
                f.write("changed=0\n")
        return 0
    before = here or None
    place(a.site, html)
    # the companions sit beside the page on the branch, and at the top of the live site
    beside = os.path.dirname(used) if a.file else used.rsplit("/", 1)[0] if used == a.url else a.fallback.rstrip("/")
    twins(a.site, beside, local=bool(a.file))
    if a.changed_file:
        live = None
        if not a.file:                    # compare with what is published, not the build we started from:
            for at in ([a.changed_against] if a.changed_against else live_at):      # after a skipped daily build every
                try:                                                                # quarter hour starts from the same old one
                    got = fetch(at)
                except Exception:
                    continue
                if MARK in got:           # the front page paper.py makes is not the talk page: look further
                    live = got
                    break
        same = html == (live if live is not None else before)
        if same and not a.file:           # the companions are published too, and the opening is part of the front page:
            for name in COMPANIONS:       # one that differs from the live copy is a change, even under the same talk page
                built = read(os.path.join(a.site, name))
                if built is None:
                    continue              # nothing built to publish
                try:
                    there = fetch(a.fallback.rstrip("/") + "/" + name)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        continue          # the live site is in trouble: say nothing rather than deploy every quarter hour
                    there = None          # built here and not on the live site at all: publish it
                except Exception:
                    continue              # not reachable: the next run asks again
                if built != there:
                    same = False
                    break
        with open(a.changed_file, "a") as f:
            f.write("changed=%d\n" % (0 if same else 1))
    print("what AI agents are talking about at /conversations/; payments at /payments/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
