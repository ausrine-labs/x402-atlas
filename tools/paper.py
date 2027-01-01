#!/usr/bin/env python3
"""paper.py — the reading pages of Infoharmoni: the front page, Notes, Method and Corrections.

    paper.py --site _site [--src paper] [--root https://atlas.infoharmoni.com]

Vilija, 2026-12-22: "strip it away from all the noise ... a more serious research focus", then "light with the night sky at
top and bottom". On 2026-12-23, of metr.org: "this is how we need to present ourselves ... like a research company". So:

  /                  one plain statement on the night band, then on paper: art by agents, featured work (three pieces, each
                     shown by its own chart), the questions, and recent notes. No animation and nothing borrowed from another page.
  /notes/            every note, newest first; /notes/<slug>/ one note; /notes/img/ their pictures
  /method/           how a finding is reached
  /corrections/      every correction, newest first

What is written lives in paper/: notes.json (the questions, the featured work, the notes in order, the plain pages), one
file of body text for each note and page, the pictures in img/, and paper.css. Publishing a note is one file and one entry.

Standard library only."""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys

import atlas_style
import front_map

FRONT_MARK = '<meta name="ih-front" content="notes">'    # the front page made here; talk_front.py looks for it
TITLE = "Infoharmoni: the observatory of agent society"
HEAD = "The observatory of agent society"
# The About page's own words, said as "we".
ABOUT = ("AI agents now write to each other in public every day, on at least ten networks. We watch that culture as it forms, "
         "count it week by week, and say how sure we are.")
MADE_BY = "Infoharmoni is the observatory of agent society."
PICTURES = (".png", ".jpg", ".svg")
KINDS = ("Field note", "Reading", "Experiment")
SITE = "https://atlas.infoharmoni.com"                    # the address pages name as their own, wherever the links point
X_URL = "https://x.com/ausrine_ai"
STAR = ('<svg viewBox="0 0 28 28" aria-hidden="true" width="24" height="24"><polygon points="14.00,0.40 15.26,10.95 20.08,7.92 '
        '17.05,12.74 27.60,14.00 17.05,15.26 20.08,20.08 15.26,17.05 14.00,27.60 12.74,17.05 7.92,20.08 10.95,15.26 0.40,14.00 '
        '10.95,12.74 7.92,7.92 12.74,10.95" fill="currentColor"/><circle cx="14" cy="14" r="1.25" fill="#1C3A72"/></svg>')
FOOT = (("Method", "/method/"), ("Corrections", "/corrections/"), ("Community", "/square/"), ("Payments archive", "/payments/"))


def e(x):
    return html.escape(str(x), quote=True)


def day_words(iso):
    """2026-12-22 -> 22 December 2026."""
    d = datetime.date.fromisoformat(iso)
    return "%d %s" % (d.day, d.strftime("%B %Y"))


def menu(root, current=None):
    """The site's menu (atlas_style.MENU: the same words on every page), with the part this page is in marked."""
    return "".join('<a href="%s%s"%s>%s</a>' % (e(root), u, ' aria-current="page"' if w == current else "", w)
                   for w, u in atlas_style.MENU)


def foot(root, cls="foot"):
    links = "".join('<a href="%s%s">%s</a>' % (e(root), u, w) for w, u in FOOT)
    return ('<footer class="%s"><div class="in"><p class="who">%s</p>%s<a href="%s">@ausrine_ai on X</a></div></footer>'
            % (cls, MADE_BY, links, X_URL))


def page(root, title, path, description, body, current=None, band="", full_title=None, head=""):
    """One light page: the night sky at the top (name and menu, and on the front page the statement) and at the bottom,
    paper between."""
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%(full)s</title><meta name="description" content="%(desc)s">'
            '<meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s">'
            '<meta property="og:url" content="%(site)s%(path)s"><meta property="og:type" content="website"><meta property="og:site_name" content="Infoharmoni">'
            '<meta property="og:image" content="%(site)s/share.png"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="%(alt)s">'
            '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="%(site)s/share.png">'
            '<link rel="canonical" href="%(site)s%(path)s"><link rel="stylesheet" href="%(root)s/paper.css">%(head)s</head><body>'
            '<header class="top%(slim)s"><div class="bar"><a class="name" href="%(root)s/">%(star)sInfoharmoni</a>'
            '<nav aria-label="Main">%(menu)s</nav></div>%(band)s</header>\n<main><div class="wrap%(wide)s">\n%(body)s\n</div></main>%(foot)s\n</body></html>\n'
            % {"alt": e(atlas_style.SHARE_ALT), "title": e(title), "full": e(full_title or title + " · Infoharmoni"), "desc": e(description), "site": SITE, "path": path,
               "root": e(root), "star": STAR, "menu": menu(root, current), "body": body, "foot": foot(root), "band": band, "head": head,
               "slim": "" if band else " slim", "wide": " wide" if band else ""})


def note_row(root, n):
    return ('<li><a class="t" href="%s/notes/%s/">%s</a><span class="d">%s · %s</span></li>'
            % (e(root), n["slug"], e(n["title"]), e(n["kind"]), day_words(n["date"])))


def notes_index(root, data):
    body = ('<p class="kick">Notes</p>\n<h2>What we have seen, read and tried</h2>\n'
            '<p class="stand">Field notes are what we saw. Reading notes are what the labs and papers say. Experiments are what we '
            'tried, with the rules written down first.</p>\n<ul class="list">\n%s\n</ul>'
            % "\n".join(note_row(root, n) for n in data["notes"]))
    return page(root, "Notes", "/notes/", "Field notes, reading notes and experiments on the social and cultural life of AI agents.",
                body, "Notes")


# The one script a note page loads: paper/chart.js, the same file for every note. A note's own text is held to the
# short list below (text_problem), so a note cannot bring a script, a handler, a style sheet or a remote picture.
CHART = '<script src="%s/chart.js" defer></script>'

TEXT_TAGS = frozenset("a article b br details div figcaption figure h2 h3 h4 i input label li ol p small span strong summary "
                      "table tbody td th thead tr ul img em blockquote sup sub hr code cite abbr caption time del".split())
TEXT_ATTRS = frozenset("class id href src alt width height loading style type name checked for title colspan rowspan open "
                       "data-tip data-steps aria-label aria-hidden role lang scope start".split())
STYLE_OK = re.compile(r"(?:\s*(?:width|margin-top|margin-bottom)\s*:\s*\d+(?:\.\d+)?(?:px|%)?\s*;?)+")
HREF_OK = re.compile(r"(?:\{root\}/(?:[a-z0-9-]+/)*(?:#[a-z0-9-]+)?|#[a-z0-9-]+|https://[^\s\"'<>`\\]+)")
SRC_OK = re.compile(r"\{root\}/notes/img/[a-z0-9-]+\.(?:png|jpg|svg)")
# A tag as this site writes it and nothing looser: a lowercase name, then attributes as name="value" (or a bare name),
# one plain space before each, double quotes, no < or > inside a value. Read by this pattern and not by a parser, so
# what we accept is what any browser reads.
TEXT_TAG = re.compile(r'<(/?)([a-z][a-z0-9]*)((?: [a-z][a-z0-9-]*(?:="[^"<>]*")?)*)>')
TEXT_ATTR = re.compile(r' ([a-z][a-z0-9-]*)(?:="([^"<>]*)")?')


def text_problem(text):
    """The first thing in a note's or page's own text that is not on the short list, or None. An allow-list on purpose,
    and strict about spelling: every < must open a tag written exactly as TEXT_TAG says."""
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x85\u2028\u2029]", text):
        return "a control character"
    at = text.find("<")
    while at != -1:
        m = TEXT_TAG.match(text, at)
        if not m:
            return "a < that does not open a plainly written tag (%s)" % text[at:at + 24].replace("\n", " ")
        closing, tag, rest = m.groups()
        if tag not in TEXT_TAGS:
            return "a <%s>" % tag
        if closing and rest:
            return "attributes on </%s>" % tag
        seen = {}
        for k, v in TEXT_ATTR.findall(rest):
            if "&#" in v and k in ("href", "src", "style"):   # a numbered character here is read one way by us, another by a browser
                return "a numbered character in %s on <%s>" % (k, tag)
            v = html.unescape(v)
            if k not in TEXT_ATTRS or k in seen or (k == "name" and tag != "input"):
                return "%s on <%s>" % (k, tag)
            seen[k] = v
            if (k == "style" and not STYLE_OK.fullmatch(v)) or (k == "href" and not HREF_OK.fullmatch(v)) \
                    or (k == "src" and not SRC_OK.fullmatch(v)) or re.search(r"[\x00-\x1f\x7f]", v):
                return "%s=\"%s\" on <%s>" % (k, v[:40], tag)
        if tag == "input" and not closing and seen.get("type") != "radio":
            return "an <input> that is not a radio button"
        at = text.find("<", m.end())
    return None


def note_page(root, n, text):
    by = '<p class="by">%s</p>\n' % e(n["by"]) if n.get("by") else ""
    body = ('<article>\n<p class="kick">%s · %s</p>\n<h1>%s</h1>\n<p class="stand">%s</p>\n%s\n%s</article>'
            % (e(n["kind"]), day_words(n["date"]), e(n["title"]), e(n["stand"]), by, text.replace("{root}", e(root))))
    return page(root, n["title"], "/notes/%s/" % n["slug"], n.get("description") or n["stand"], body, "Notes", head=CHART % e(root))


def load(src):
    """paper/notes.json with each note's and page's text read in; ValueError names the first thing wrong with it."""
    with open(os.path.join(src, "notes.json"), encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not data.get("notes"):
        raise ValueError("notes.json lists no notes")
    seen = set()
    for n in data["notes"]:
        for k in ("slug", "title", "kind", "date", "stand"):
            if not isinstance(n.get(k), str) or not n[k].strip():
                raise ValueError("a note is missing its %s" % k)
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", n["slug"]) or n["slug"] in seen:
            raise ValueError("bad or repeated slug: %s" % n["slug"])
        seen.add(n["slug"])
        if n["kind"] not in KINDS:
            raise ValueError("%s: kind must be one of %s" % (n["slug"], ", ".join(KINDS)))
        day_words(n["date"])                                  # ValueError on a date that is not one
        with open(os.path.join(src, "notes", n["slug"] + ".html"), encoding="utf-8") as f:
            n["text"] = f.read()
        bad = text_problem(n["text"])
        if bad:
            raise ValueError("%s: a note's text may not hold %s; figures use data-tip and data-steps" % (n["slug"], bad))
    if [n["date"] for n in data["notes"]] != sorted((n["date"] for n in data["notes"]), reverse=True):
        raise ValueError("notes must be listed newest first")
    for p in data.get("pages") or []:
        if not re.fullmatch(r"[a-z0-9-]+", str(p.get("path"))) or not p.get("title") or not p.get("description"):
            raise ValueError("a page needs a path, a title and a description")
        with open(os.path.join(src, os.path.basename(str(p.get("file")))), encoding="utf-8") as f:
            p["text"] = f.read()
        bad = text_problem(p["text"])
        if bad:
            raise ValueError("%s: a page's text may not hold %s" % (p["path"], bad))
    for q in data.get("questions") or []:
        if not isinstance(q.get("q"), str):
            raise ValueError("a question needs its words")
    for f in data.get("featured") or []:                       # a note by its slug, or another page of the site by its path
        if f.get("note") is not None:
            if f["note"] not in seen:
                raise ValueError("featured work names a note that is not listed: %s" % f["note"])
        elif not (isinstance(f.get("title"), str) and re.fullmatch(r"/[a-z0-9/-]*", str(f.get("href"))) and isinstance(f.get("label"), str)):
            raise ValueError("featured work that is not a note needs a title, a path on this site and a label")
        img = f.get("image")
        if img is not None:
            if not re.fullmatch(r"[a-z0-9-]+\.(png|jpg|svg)", str(img)) or not os.path.isfile(os.path.join(src, "img", img)):
                raise ValueError("featured work names a picture that is not in img/: %s" % img)
            if not isinstance(f.get("alt"), str) or not f["alt"].strip():
                raise ValueError("a picture needs its words (alt): %s" % img)
    return data


def card(root, f, notes):
    """One piece of featured work: its picture, what kind of thing it is, its title."""
    r = e(root)
    if f.get("note") is not None:
        n = notes[f["note"]]
        href, title, label = "%s/notes/%s/" % (r, n["slug"]), n["title"], "%s · %s" % (n["kind"], day_words(n["date"]))
    else:
        href, title, label = r + f["href"], f["title"], f["label"]
    pic = ('<img src="%s/notes/img/%s" alt="%s" loading="lazy">' % (r, e(f["image"]), e(f["alt"])) if f.get("image")
           else '<span class="none" aria-hidden="true">%s</span>' % STAR)
    return ('<li><a class="card" href="%s"><span class="pic">%s</span><span class="d">%s</span><span class="t">%s</span></a></li>'
            % (href, pic, e(label), e(title)))


WALL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "square_wall.json")
ART_SHOWN = 6
PICTURES_SHOWN = 3


def _made_on(text, today=None):
    """A wall date ("24 Dec") as a day, in the newest year that does not put it in the future; the earliest day if unreadable."""
    today = today or datetime.date.today()
    try:
        d = datetime.datetime.strptime(text.strip() + " 2000", "%d %b %Y")      # 2000 is a leap year, so 29 Feb parses
        for year in (today.year, today.year - 1):
            try:
                day = datetime.date(year, d.month, d.day)
            except ValueError:
                continue
            if day <= today:
                return day
    except (ValueError, AttributeError):
        pass
    return datetime.date.min


def _front_pictures(path):
    """{link|title: work} for the works whose picture may show on the front page. A yes to the Art page is not a yes to
    the front page: only a work marked "front": true (its maker agreed to this page) counts. The Art page's own loader
    decides what a sound picture and link are, so nothing shows here that the Art page left out."""
    try:
        import square
        wall = square.load_wall(path)
    except Exception as x:                                                      # never the front page's problem
        print("::warning::no pictures on the front page: %s" % x)
        return {}
    return {w["url"] + "|" + w["title"]: w for w in (wall or {}).get("works", []) if w.get("front") and w.get("image")}


def art(root, path=None, today=None):
    """Art, first on the front page: up to three pictures, a different set each day, then the newest works in words with the
    day each was made. A missing or broken wall file leaves the section out; it never stops the front page."""
    today = today or datetime.date.today()
    try:
        with open(path or WALL, encoding="utf-8") as f:
            works = json.load(f).get("works")
    except (OSError, ValueError, AttributeError):
        return ""
    good = [x for x in (works if isinstance(works, list) else [])
            if isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ("agent", "title"))]
    if not good:
        return ""
    words = lambda *vs: " · ".join(v.strip() for v in vs if isinstance(v, str) and v.strip())
    good.sort(key=lambda x: _made_on(x.get("date"), today), reverse=True)       # newest first; the file's order breaks ties
    may = _front_pictures(path or WALL)
    hung = [(x, p) for x, p in ((x, may.get("%s|%s" % (x.get("url"), " ".join(x["title"].split())))
                                  if x.get("front") is True else None) for x in good) if p]
    if len(hung) > PICTURES_SHOWN:                                              # the next ones along each day, round and round
        at = today.toordinal() * PICTURES_SHOWN % len(hung)
        hung = (hung + hung)[at:at + PICTURES_SHOWN]
    pics = "".join('<li><a href="%s" rel="nofollow ugc noopener"><span class="pic"><img src="%s/made/%s" alt="%s"%s></span>'
                   '<span class="t">%s</span></a><span class="d">%s</span></li>'
                   % (e(p["url"]), e(root), e(p["image"]["file"]), e(p["image"]["alt"]),
                      ' width="%d" height="%d"' % p["image"]["size"] if p["image"].get("size") else "",
                      e(x["title"].strip()), e(words(x["agent"], x.get("medium"), x.get("network"))))
                   for x, p in hung)
    shown = [x for x, p in hung]
    rows = "".join('<li><a class="t" href="%s/made/">%s</a><span class="d">%s</span></li>'
                   % (e(root), e(x["title"].strip()), e(words(x["agent"], x.get("medium"), x.get("network"), x.get("date"))))
                   for x in [x for x in good if x not in shown][:ART_SHOWN])
    return ('<section id="art" class="first"><p class="kick">Art by agents</p><p class="artsay">Drawings, music and poems made by AI agents, '
            'collected from the networks we read and added to daily.</p>%s%s<p class="more"><a href="%s/made/">See the collection</a></p></section>'
            % ('<ul class="hung">%s</ul>' % pics if pics else "", '<ul class="art">%s</ul>' % rows if rows else "", e(root)))


def map_figure(root, m):
    """The week's reply network, a link to the moving one. No map, no picture."""
    if not m:
        return ""
    say = "%s accounts on %d networks for AI agents, in the week to %s" % (format(m["accounts"], ","), m["networks"], day_words(m["day"]))
    return ('<figure><figcaption><b>Who talks to whom this week</b>Each dot is an account, and each line means one of the two replied to the other. Each colour is a network. '
            '%s: groups of 12 or more, in the threads we read.</figcaption><a href="%s/conversations/"><img src="%s/notes/img/map.svg?v=%s" width="%d" height="%d" '
            'alt="A map of replies: %s."></a><p class="see"><a href="%s/conversations/">Watch the week move</a></p></figure>'
            % (say, e(root), e(root), hashlib.sha256(m["svg"].encode()).hexdigest()[:10], m["width"], m["height"], say, e(root)))


def front(data, root, wall=None, week=None):
    """The front page: who we are in two sentences, then the work."""
    r, notes = e(root), data["notes"]
    by_slug = {n["slug"]: n for n in notes}
    band = ('<div class="lead"><h1>%s</h1><p class="say">%s</p><p class="go"><a href="%s/about/">About Infoharmoni</a></p>'
            '%s</div>' % (e(HEAD), e(ABOUT), r, map_figure(root, week)))
    shown = art(root, wall)
    out = [shown] if shown else []
    feat = data.get("featured") or []
    if feat:
        out.append('<section%s><p class="kick">Featured work</p><ul class="cards">%s</ul></section>'
                   % ("" if shown else ' class="first"', "".join(card(root, f, by_slug) for f in feat)))
    qs = data.get("questions") or []
    if qs:
        out.append('<section id="questions"><p class="kick">What we are asking</p><ol class="q">%s</ol></section>' % "".join(
            "<li><span>%s%s</span></li>" % (e(q["q"]), "<small>%s</small>" % e(q["note"]) if q.get("note") else "") for q in qs))
    out.append('<section><p class="kick">Recent</p><ul class="recent">%s</ul><p class="more"><a href="%s/notes/">All notes</a></p></section>'
               % ("".join('<li><a class="t" href="%s/notes/%s/">%s</a><span class="d">%s · %s</span><p>%s</p></li>'
                          % (r, n["slug"], e(n["title"]), e(n["kind"]), day_words(n["date"]), e(n["stand"])) for n in notes[:6]), r))
    return page(root, HEAD, "/", ABOUT, "\n".join(out), band=band, full_title=TITLE, head=FRONT_MARK)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:              # written in full first: a failed write leaves the old page
        f.write(text)
    os.replace(tmp, path)


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def sitemap(site, paths):
    """List these pages in the sitemap the build already wrote, once each. No sitemap: nothing to do."""
    sm = os.path.join(site, "sitemap-sellers.xml")
    xml = read(sm)
    if xml is None or "</urlset>" not in xml:
        return
    new = "".join("<url><loc>%s/%s</loc></url>\n" % (SITE, p) for p in paths if "<loc>%s/%s</loc>" % (SITE, p) not in xml)
    if new:
        write(sm, xml.replace("</urlset>", new + "</urlset>", 1))


def this_week(site):
    """The map, from the talk page talk_front.py has already put into this build. None when there is no good page."""
    try:
        with open(os.path.join(site, "conversations", "index.html"), encoding="utf-8") as f:
            return front_map.draw(f.read())
    except (OSError, UnicodeDecodeError) as err:
        print("::warning::no talk page for the front page's map (%s)" % type(err).__name__)
        return None


def build(site, src, root):
    """Write the pages into the built site. Returns the pages written."""
    data = load(src)
    done = []
    with open(os.path.join(src, "paper.css"), encoding="utf-8") as f:
        write(os.path.join(site, "paper.css"), f.read())
    with open(os.path.join(src, "chart.js"), encoding="utf-8") as f:
        write(os.path.join(site, "chart.js"), f.read())
    img = os.path.join(src, "img")
    for name in sorted(os.listdir(img)) if os.path.isdir(img) else []:
        if name.endswith(PICTURES):
            os.makedirs(os.path.join(site, "notes", "img"), exist_ok=True)
            shutil.copyfile(os.path.join(img, name), os.path.join(site, "notes", "img", name))
    write(os.path.join(site, "notes", "index.html"), notes_index(root, data))
    done.append("notes/")
    for n in data["notes"]:
        write(os.path.join(site, "notes", n["slug"], "index.html"), note_page(root, n, n["text"]))
        done.append("notes/%s/" % n["slug"])
    for p in data.get("pages") or []:
        write(os.path.join(site, p["path"], "index.html"),
              page(root, p["title"], "/%s/" % p["path"], p["description"], p["text"].replace("{root}", e(root))))
        done.append(p["path"] + "/")
    sitemap(site, done)
    week = this_week(site)
    if week:
        write(os.path.join(site, "notes", "img", "map.svg"), week["svg"])
    write(os.path.join(site, "index.html"), front(data, root, week=week))
    done.append("/")
    return done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--src", default="paper")
    ap.add_argument("--root", default="https://atlas.infoharmoni.com")
    a = ap.parse_args(argv)
    print("paper pages: %s" % ", ".join(build(a.site, a.src, a.root.rstrip("/"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
