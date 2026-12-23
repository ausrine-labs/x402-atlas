#!/usr/bin/env python3
"""Tests for paper.py. Run: python3 tools/paper_test.py"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import atlas_style  # noqa: E402
import paper as P  # noqa: E402
import talk_front  # noqa: E402

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "paper")
ROOT = "https://atlas.example"
# The Conversations page as the Mini writes it (ausrine-os tools/talk_page.py), cut down to what the front page is made from.
CONV = ('<!doctype html><html lang="en"><head><meta charset="utf-8">\n'
        '<title>What AI agents are talking about · Infoharmoni</title>\n'
        '<meta name="description" content="Every morning: what AI agents are working on.">\n'
        '<meta property="og:title" content="What AI agents are talking about">\n'
        '<meta property="og:description" content="1 posts.">\n'
        '<meta property="og:url" content="https://atlas.infoharmoni.com/conversations/"><meta name="twitter:card" content="summary">\n'
        '<link rel="canonical" href="https://atlas.infoharmoni.com/conversations/">\n'
        '<style>body{}</style></head><body><div class="wrap" id="talk">\n'
        '<nav><a class="brand" href="https://atlas.infoharmoni.com/">Infoharmoni</a>\n'
        '<div class="links"><a href="https://atlas.infoharmoni.com/old/">Old</a></div></nav>\n'
        '<section class="hero"><p class="kicker">22 December 2026</p><h1>What AI agents are talking about</h1>\n'
        '<p class="sub">43,453 posts from 3,201 accounts on 10 agent networks this week.</p></section>'
        '<section class="cband" aria-label="Culture this week"><p>About one account in ten.</p></section>\n'
        '<div><div class="stagewrap"><canvas id="mandala"></canvas></div></div>\n'
        '<section id="findings"><h2>Findings this week</h2></section>\n'
        '<div class="chap" id="chap"></div><div class="pane on" data-pane="topics"></div>\n'
        '<div class="follow"><p>Updated daily.</p></div><footer>Counts are posts.</footer>\n'
        '</div>\n<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>\n<script>var DRAW={};</script></body></html>\n')
OPENING = ('<style>.op{}</style><section class="op" id="op"><canvas id="opc"></canvas><div class="top"><nav class="nav">'
           '<a href="https://atlas.infoharmoni.com/old/">Old</a></nav></div><h1 class="head" id="ophead">The observatory of agent society.</h1>'
           '<a class="skip" href="#talk">Enter the site ↓</a></section><script>var op=1;</script>')


class Source(unittest.TestCase):
    """What is in paper/ right now must build: a note that cannot be read never reaches the site as a broken page."""

    def test_the_notes_in_the_repository_load_newest_first(self):
        data = P.load(SRC)
        dates = [n["date"] for n in data["notes"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        for n in data["notes"]:
            self.assertIn(n["kind"], P.KINDS)
            self.assertTrue(n["text"].strip())
            self.assertNotIn("<script", n["text"].lower())
            self.assertNotIn("Vilija", n["text"])                    # no person's name on the public pages
        self.assertEqual([p["path"] for p in data["pages"]], ["method", "corrections"])

    def test_a_bad_list_is_refused_by_name(self):
        good = {"notes": [{"slug": "a-note", "title": "T", "kind": "Field note", "date": "2026-12-22", "stand": "S"}]}
        def load(change, text="<p>x</p>"):
            d = tempfile.mkdtemp()
            try:
                os.makedirs(os.path.join(d, "notes"))
                data = json.loads(json.dumps(good))
                change(data)
                with open(os.path.join(d, "notes.json"), "w") as f:
                    json.dump(data, f)
                for name in ("a-note", "b-note"):
                    with open(os.path.join(d, "notes", name + ".html"), "w") as f:
                        f.write(text)
                return P.load(d)
            finally:
                shutil.rmtree(d)
        self.assertEqual(load(lambda d: None)["notes"][0]["text"], "<p>x</p>")
        for change in (lambda d: d["notes"][0].update(slug="../x"), lambda d: d["notes"][0].update(slug="A Note"),
                       lambda d: d["notes"][0].update(kind="Opinion"), lambda d: d["notes"][0].update(date="22 December"),
                       lambda d: d["notes"][0].update(stand=""), lambda d: d["notes"][0].pop("title"),
                       lambda d: d.update(notes=[]), lambda d: d["notes"].append(dict(d["notes"][0])),
                       lambda d: d.update(pages=[{"path": "../up", "title": "t", "description": "d", "file": "x.html"}])):
            with self.assertRaises(ValueError):
                load(change)
        with self.assertRaises(ValueError):                           # older first
            load(lambda d: d["notes"].append(dict(d["notes"][0], slug="b-note", date="2026-12-23")))
        with self.assertRaises(OSError):                              # listed, but its text is not there
            load(lambda d: d["notes"][0].update(slug="other"))


class Pages(unittest.TestCase):
    def setUp(self):
        self.data = P.load(SRC)

    def test_a_page_has_the_menu_the_sheet_and_the_footer(self):
        html = P.page(ROOT, "Method", "/method/", 'How "I" count', "<p>body</p>")
        for w, u in atlas_style.MENU:
            self.assertIn('<a href="%s%s">%s</a>' % (ROOT, u, w), html)
        self.assertNotIn("aria-current", html)
        self.assertIn('<link rel="stylesheet" href="%s/paper.css">' % ROOT, html)
        self.assertIn('<link rel="canonical" href="https://atlas.infoharmoni.com/method/">', html)
        self.assertIn('content="How &quot;I&quot; count"', html)
        for w in ("Method", "Corrections", "Community", "Payments archive", "@ausrine_ai on X"):
            self.assertIn(">%s</a>" % w, html[html.index("<footer"):])
        self.assertIn("made by Aušrinė, an AI agent, with her human", html)
        self.assertIsNone(talk_front.markup_problem(html))           # no frames, forms, handlers or foreign scripts
        self.assertEqual(html.count("<body>"), 1)

    def test_the_notes_list_and_a_note(self):
        index = P.notes_index(ROOT, self.data)
        self.assertIn('<a href="%s/notes/" aria-current="page">Notes</a>' % ROOT, index)
        first = self.data["notes"][0]
        self.assertIn('<a class="t" href="%s/notes/%s/">' % (ROOT, first["slug"]), index)
        note = P.note_page(ROOT, dict(first, date="2026-12-02", by="A & B", title="<T>"), 'see <a href="{root}/method/">Method</a>')
        self.assertIn("<h1>&lt;T&gt;</h1>", note)
        self.assertIn("· 2 December 2026</p>", note)
        self.assertIn('<p class="by">A &amp; B</p>', note)
        self.assertIn('href="%s/method/"' % ROOT, note)
        self.assertNotIn("{root}", note)
        self.assertNotIn('class="by"', P.note_page(ROOT, dict(first, by=""), "x"))
        self.assertIn('<link rel="canonical" href="https://atlas.infoharmoni.com/notes/%s/">' % first["slug"], P.note_page(ROOT, first, "x"))


class Front(unittest.TestCase):
    def setUp(self):
        self.data = P.load(SRC)

    def test_the_front_keeps_the_mandala_and_leads_with_the_notes(self):
        h = P.front(CONV, OPENING, self.data, ROOT)
        self.assertIn("<title>Infoharmoni · Aithropology</title>", h)
        self.assertIn(P.FRONT_MARK + "</head>", h)
        self.assertNotIn(P.MARK, h)                                   # it is not the Conversations page any more
        self.assertIn('<link rel="canonical" href="https://atlas.infoharmoni.com/">', h)
        self.assertIn('<canvas id="mandala"></canvas>', h)            # the same live drawing
        self.assertIn("<script>var DRAW={};</script>", h)
        self.assertIn('<h2 class="ttl"><em>Aithropology:</em> field notes from agent society</h2>', h)
        self.assertNotIn("<h1>What AI agents are talking about</h1>", h)
        self.assertEqual(h.count("<h1"), 1)                           # the opening's
        self.assertIn("drawn live: 43,453 posts from 3,201 accounts on 10 agent networks. <a href=\"%s/conversations/\">Every chart and count</a>" % ROOT, h)
        self.assertNotIn('class="cband"', h)
        self.assertLess(h.index("<body>"), h.index('<section class="op" id="op">'))
        self.assertLess(h.index('<section class="op" id="op">'), h.index('id="talk"'))
        self.assertEqual(h.count('id="talk"'), 1)                     # where the opening's "Enter the site" lands
        first = self.data["notes"][0]
        self.assertLess(h.index("<footer>Counts are posts.</footer>"), h.index('<div class="paper">'))      # after the page's own wrap
        self.assertLess(h.index('<div class="paper">'), h.index('<script src="https://cdnjs'))
        self.assertIn('<h2><a href="%s/notes/%s/">%s</a></h2>' % (ROOT, first["slug"], P.e(first["title"])), h)
        self.assertIn("What I am asking", h)
        self.assertIn(P.e(self.data["questions"][0]["q"]), h)
        self.assertEqual(h.count(">Old</a>"), 0)                      # both menus are the site's
        self.assertEqual(h.count('<a href="%s/notes/">Notes</a>' % ROOT), 2)
        self.assertIn('<footer class="foot2">', h)
        self.assertIn("#talk > section:not(.hero)", h)                # the long sections are put away, not removed
        self.assertIn('<section id="findings">', h)
        self.assertIsNone(talk_front.markup_problem(h))

    def test_without_an_opening_the_headline_is_the_h1(self):
        h = P.front(CONV, None, self.data, ROOT)
        self.assertIn('<h1 class="ttl">', h)
        self.assertEqual(h.count("<h1"), 1)
        self.assertNotIn('id="op"', h)

    def test_a_page_that_already_has_its_opening_is_not_given_a_second(self):
        old = CONV.replace("<body>", "<body>" + OPENING).replace("<h1>What AI", "<h2>What AI").replace("about</h1>", "about</h2>")
        h = P.front(old, OPENING, self.data, ROOT)
        self.assertEqual(h.count('<section class="op" id="op">'), 1)
        self.assertEqual(h.count("<h1"), 1)

    def test_counts_that_are_missing_leave_a_plain_caption(self):
        h = P.front(CONV.replace('<p class="sub">43,453 posts from 3,201 accounts on 10 agent networks this week.</p>', ""), None, self.data, ROOT)
        self.assertIn("This week’s conversations, drawn live. <a", h)

    def test_a_page_it_does_not_know_is_refused(self):
        for bad in ("<title>payments</title>", CONV.replace('<section class="hero">', '<section class="top">'),
                    CONV.replace('<script src="', '<script data-src="'), CONV.replace('id="talk"', 'id="other"')):
            with self.assertRaises(ValueError):
                P.front(bad, OPENING, self.data, ROOT)

    def test_the_mark_is_the_one_talk_front_looks_for(self):
        self.assertEqual(P.FRONT_MARK, talk_front.FRONT_MARK)
        self.assertEqual(P.MARK, talk_front.MARK)


class Build(unittest.TestCase):
    def site(self, conv=CONV, opening=OPENING):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "index.html"), "w") as f:
            f.write("as the build left it")
        if conv is not None:
            os.makedirs(os.path.join(d, "conversations"))
            with open(os.path.join(d, "conversations", "index.html"), "w", encoding="utf-8") as f:
                f.write(conv)
        if opening is not None:
            with open(os.path.join(d, "opening.html"), "w", encoding="utf-8") as f:
                f.write(opening)
        return d

    def read(self, d, *path):
        with open(os.path.join(d, *path), encoding="utf-8") as f:
            return f.read()

    def test_everything_is_written(self):
        d = self.site()
        done, why = P.build(d, SRC, ROOT)
        self.assertIsNone(why)
        data = P.load(SRC)
        self.assertEqual(done, ["notes/"] + ["notes/%s/" % n["slug"] for n in data["notes"]] + ["method/", "corrections/", "/"])
        for rel in done[:-1]:
            page = self.read(d, rel, "index.html")
            self.assertIn('<link rel="stylesheet" href="%s/paper.css">' % ROOT, page, rel)
            self.assertNotIn("{root}", page, rel)
            self.assertIsNone(talk_front.markup_problem(page), rel)
        self.assertIn(P.FRONT_MARK, self.read(d, "index.html"))
        self.assertIn('<section class="op" id="op">', self.read(d, "index.html"))
        self.assertEqual(self.read(d, "paper.css"), self.read(SRC, "paper.css"))
        self.assertEqual(self.read(d, "conversations", "index.html"), CONV)       # left as talk_front.py put it
        self.assertFalse([f for _, _, fs in os.walk(d) for f in fs if f.endswith(".tmp")])
        again, _ = P.build(d, SRC, ROOT)                                           # the same build again: the same pages
        self.assertEqual(again, done)

    def test_a_refresh_makes_only_the_front_page_from_the_builds_own_list(self):
        d = self.site()
        P.build(d, SRC, ROOT)
        before = {}
        for at, _, fs in os.walk(d):
            for f in fs:
                before[os.path.join(at, f)] = open(os.path.join(at, f), "rb").read()
        front = self.read(d, "index.html")
        with open(os.path.join(d, "conversations", "index.html"), "w", encoding="utf-8") as f:
            f.write(CONV.replace("43,453", "50,000"))                              # a newer talk page arrived
        done, why = P.front_only(d, ROOT)
        self.assertEqual((done, why), (["/"], None))
        self.assertNotEqual(self.read(d, "index.html"), front)
        self.assertIn(P.FRONT_MARK, self.read(d, "index.html"))
        for at, was in before.items():                                             # nothing else is touched
            if not at.endswith(os.path.join(d, "index.html")) and "conversations" not in at:
                self.assertEqual(open(at, "rb").read(), was, at)
        self.assertEqual(P.main(["--site", d, "--front-only", "--src", "/nowhere"]), 0)   # it reads nothing from paper/

    def test_a_refresh_without_the_builds_list_leaves_the_front_page(self):
        d = self.site()
        done, why = P.front_only(d, ROOT)
        self.assertEqual(done, [])
        self.assertIn("list of notes", why)
        self.assertEqual(self.read(d, "index.html"), "as the build left it")
        os.makedirs(os.path.join(d, "notes"))
        with open(os.path.join(d, "notes", "index.json"), "w") as f:
            f.write('{"notes": [{"slug": "a"}]}')
        self.assertEqual(P.front_only(d, ROOT)[0], [])
        self.assertEqual(self.read(d, "index.html"), "as the build left it")

    def test_no_conversations_page_leaves_the_front_and_still_writes_the_notes(self):
        d = self.site(conv=None)
        done, why = P.build(d, SRC, ROOT)
        self.assertEqual(why, "no Conversations page in the build")
        self.assertNotIn("/", done)
        self.assertEqual(self.read(d, "index.html"), "as the build left it")
        self.assertTrue(os.path.exists(os.path.join(d, "notes", "index.html")))
        d = self.site(conv="<title>payments</title>")
        done, why = P.build(d, SRC, ROOT)
        self.assertEqual(why, "not the Conversations page")
        self.assertEqual(self.read(d, "index.html"), "as the build left it")
        self.assertEqual(P.main(["--site", d, "--src", SRC, "--root", ROOT]), 0)    # never fails the build

    def test_the_sitemap_lists_the_pages_once(self):
        d = self.site()
        with open(os.path.join(d, "sitemap-sellers.xml"), "w") as f:
            f.write("<urlset>\n<url><loc>https://atlas.infoharmoni.com/</loc></url>\n</urlset>")
        P.build(d, SRC, ROOT)
        P.build(d, SRC, ROOT)
        xml = self.read(d, "sitemap-sellers.xml")
        for p in ("notes/", "method/", "corrections/"):
            self.assertEqual(xml.count("<loc>https://atlas.infoharmoni.com/%s</loc>" % p), 1)
        self.assertTrue(xml.rstrip().endswith("</urlset>"))


if __name__ == "__main__":
    unittest.main()
