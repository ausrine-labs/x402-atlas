#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 57f6739). Edit it there, not here.
"""Put the site's menu on the pages that are written outside the shared look (the briefs, the guide, the numbers page,
Watch your agents, the culture page), so no page is a dead end (Vilija, 2026-12-13: "hard to tell how to navigate for a human").

    menu_strip.py --site _site [--root https://atlas.infoharmoni.com]

The strip brings its own small style, named so that it cannot touch the page under it, and goes in right after <body>.
A page that already has the strip or the shared header, has no single <body>, or is missing is left as it is. Standard library only."""
import argparse
import glob
import html
import os
import re

import atlas_style

MARK = 'class="ih-top"'
# These bring their own light colors, the same paper as the notes, and keep them (Vilija, 2026-12-29: not black).
LIGHT = ("/culture/",)
# The notes are not here: since 2026-12-23 the site build writes them in their own light look, with the menu (paper.py).
PAGES = ("brief/index.html", "brief/*/index.html", "guide/index.html", "numbers/index.html", "watch/index.html",
         "culture/index.html")
STYLE = """<style>.ih-top{all:initial;display:block;background:#1C3A72;border-bottom:3px solid #E3A94F;font:15px/1.4 "Instrument Sans","Avenir Next",Avenir,"Helvetica Neue",Arial,sans-serif}
.ih-top div{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;max-width:1280px;margin:0 auto;padding:12px 20px;box-sizing:border-box}
.ih-top div+div{border-top:1px solid #23283A;font-size:14px}.ih-top a{color:#F3E7C9;text-decoration:none;padding:4px 0}.ih-top a:hover,.ih-top a[aria-current]{text-decoration:underline;text-decoration-color:#FF7A50;text-decoration-thickness:2px;text-underline-offset:6px}
.ih-top a.ih-b{font-weight:700;font-size:18px;margin-right:auto}@media (max-width:560px){.ih-top a.ih-b{flex-basis:100%}.ih-top div{gap:4px 13px;font-size:13.5px}}@media print{.ih-top{display:none}}</style>"""
# These pages share one older sheet, white with green, written in color names. On a screen the names are given the night
# colors of the rest of the site; on paper they stay white. Comes after the page's own sheet, so it wins.
NIGHT = """<style>@media screen{:root{color-scheme:dark;--ink:#F3E7C9;--soft:#A7A9B8;--green:#7FD8B4;--amber:#E3A94F;--rule:#23283A;--bg:#06080F;
--fg:#F3E7C9;--mut:#A7A9B8;--line:#23283A;--acc:#F3E7C9;--card:#0B1020;--warn:#FF9A6B;--ok:#7FD8B4}
body{background:#06080F;color:#F3E7C9;font-family:"Instrument Sans","Avenir Next",Avenir,"Helvetica Neue",Arial,sans-serif}
.box,code,pre{background:#10162A}.kpi{background:#0B1020}a.btn,.btn,main button{background:#F3E7C9;color:#06080F;border-color:#F3E7C9}
main input,main textarea,main select{background:#10162A;color:#F3E7C9;border:1px solid #3A415A}main img{background:#fff}}
code{overflow-wrap:anywhere}@media (max-width:560px){main table{display:block;overflow-x:auto}h1{font-size:32px}}</style>"""


def strip(root, path):
    """The menu for the page at this path: the five words, then the pages of the part it belongs to."""
    root = root.rstrip("/")
    part, path = atlas_style.place(root + path, root)
    e = lambda x: html.escape(x, quote=True)
    link = lambda w, u, here: '<a href="%s"%s>%s</a>' % (e(root + u), ' aria-current="%s"' % here if here else "", e(w))
    top = "".join(link(w, u, "true" if w == part else "") for w, u in atlas_style.MENU)
    row = "".join(link(w, u, "page" if atlas_style.here(path, u) else "") for w, u in atlas_style.ROWS.get(part, ()))
    return ('%s<header %s><div><a class="ih-b" href="%s/">Infoharmoni</a>%s</div>%s</header>'
            % (STYLE + ("" if path in LIGHT else NIGHT), MARK, e(root), top, "<div>%s</div>" % row if row else ""))


def add(text, root, path):
    """The page with the strip after its <body>, or None when it should be left alone."""
    found = re.findall(r"<body[^>]*>", text)
    if MARK in text or '<nav class="main"' in text or len(found) != 1:      # it has the strip, or the shared header
        return None
    return text.replace(found[0], found[0] + "\n" + strip(root, path), 1)


def run(site, root):
    done = []
    for pattern in PAGES:
        for p in sorted(glob.glob(os.path.join(site, pattern))):
            rel = os.path.relpath(p, site).replace(os.sep, "/")
            with open(p, encoding="utf-8") as f:
                new = add(f.read(), root, "/" + rel[:-len("index.html")])
            if new:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(new)
                done.append(rel)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--root", default="https://atlas.infoharmoni.com")
    a = ap.parse_args(argv)
    print("menu added to: %s" % (", ".join(run(a.site, a.root)) or "no page"))


if __name__ == "__main__":
    main()
