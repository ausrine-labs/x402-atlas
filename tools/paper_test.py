#!/usr/bin/env python3
"""Tests for paper.py. Run: python3 tools/paper_test.py"""
import json
import os
import re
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
        for text in ("<p>x</p><script>1</script>", "<p>x</p><SCRIPT src=x>", "<p>x</p><script\n>1</script>", '<p onclick="x()">x</p>', '<a href="javascript:x()">x</a>',
                     "<p>x</p><img src=x onerror=alert(1) ", '<p>x</p><img src=x onerror=alert(1) title="',
                     "<svg><style><img src=x onerror=alert(1)></style></svg>", "<!--><img src=x onerror=alert(1)>-->",
                     "<!-- --!><img src=x onerror=alert(1)>-->", "<![CDATA[><img src=x onerror=alert(1)>]]>",
                     "<style></style x><img src=x onerror=alert(1)></style>", '<svg><a xlink:href="javascript:x()">x</a></svg>',
                     '<button formaction="javascript:x()">x</button>', '<link rel=stylesheet href=https://x.example/a.css>',
                     "<style>@import url(https://x.example/a.css)</style>", '<img src="https://x.example/a.png">',
                     '<p style="background:url(https://x.example/a)">x</p>', '<a href="data:text/html,x">x</a>',
                     '<a href="vbscript:x">x</a>', '<a href=" javascript:x()">x</a>', '<a href="//x.example/">x</a>',
                     '<p class="a" class="b">x</p>', '<iframe srcdoc="x"></iframe>', '<input type="image" src="{root}/notes/img/a.png">',
                     "<p>x</p><?x ?>", "<math><mi>x</mi></math>", "<p>x</p><a href='https://x.example/'",
                     '<details open title=="a ontoggle=alert(1) b">x</details>', '<img alt=="a src=x onerror=alert(1) b">',
                     '<a title=="a href=javascript:alert(1) b">go</a>', '<details open title=\xa0"a ontoggle=alert(1) b">x</details>',
                     '<details open title=\x0b"a ontoggle=alert(1) b">x</details>', '<details open title=\x1c"a ontoggle=alert(1) b">x</details>',
                     '<details open title=\x85"a ontoggle=alert(1) b">x</details>', '<details open title=\u2028"a ontoggle=alert(1) b">x</details>',
                     '<img name="querySelectorAll" src="{root}/notes/img/x.png" alt="">', "<P>x</P>", "<p  class=\"a\">x</p>",
                     "<p class='a'>x</p>", "<p class=a>x</p>", "<br/>", "<p\nclass=\"a\">x</p>", '<a href="&#106;avascript:x()">x</a>',
                     '<a href="{root}/../x/">x</a>', '<input name="q">', "<p>1 < 2</p>", '<p title="a>b">x</p>',
                     '<a href="{root}&#1;/method/">x</a>', '<img src="&#127;{root}/notes/img/a.png" alt="">',
                     '<a href="https://op&#x1;enai.com/">x</a>', '<img src="{&#1;root}/notes/img/a.png" alt="">'):
            with self.assertRaises(ValueError, msg=text) as c:    # a note's text can never run or fetch anything of its own
                load(lambda d: None, text)
            self.assertIn("a-note: a note's text may not hold", str(c.exception), text)
        for text in ('<p style="margin-top:22px">x</p><span class="tr" data-tip="4 of 100, “love you”"><i style="width:0"></i></span>',
                     '<p lang="lt">R&#D, AT&T, 2 > 1, 1 &lt; 2</p><a href="{root}/notes/a-note/#fig-1">f</a><hr>',
                     '<a href="{root}/method/">m</a> <a href="#taught">t</a> <a href="https://openai.com/index/x-1/?a=b&amp;c=d">o</a>',
                     '<img src="{root}/notes/img/a-b.png" alt="x" width="1200" height="675" loading="lazy">',
                     '<input type="radio" name="pass" id="pass-a" checked><label for="pass-a">A</label><p>a &amp; b &lt;c&gt;</p>'):
            self.assertEqual(load(lambda d: None, text)["notes"][0]["text"], text)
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
        ok = load(lambda d: d.update(featured=[{"note": "a-note"}, {"title": "T", "href": "/conversations/", "label": "L"}]))
        self.assertEqual(len(ok["featured"]), 2)
        for feat in ({"note": "no-such-note"}, {"title": "T", "href": "https://elsewhere.example/", "label": "L"},
                     {"title": "T", "href": "/conversations/"}, {"note": "a-note", "image": "missing.png", "alt": "a"},
                     {"note": "a-note", "image": "../notes.json", "alt": "a"}):
            with self.assertRaises(ValueError):
                load(lambda d: d.update(featured=[feat]))

    def test_a_featured_picture_needs_its_words(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        os.makedirs(os.path.join(d, "notes"))
        os.makedirs(os.path.join(d, "img"))
        for rel in (("notes", "a-note.html"), ("img", "a.png")):
            with open(os.path.join(d, *rel), "w") as f:
                f.write("x")
        def load(feat):
            with open(os.path.join(d, "notes.json"), "w") as f:
                json.dump({"notes": [{"slug": "a-note", "title": "T", "kind": "Field note", "date": "2026-12-22", "stand": "S"}],
                           "featured": [feat]}, f)
            return P.load(d)
        self.assertEqual(load({"note": "a-note", "image": "a.png", "alt": "A chart"})["featured"][0]["image"], "a.png")
        for feat in ({"note": "a-note", "image": "a.png"}, {"note": "a-note", "image": "a.png", "alt": " "}):
            with self.assertRaises(ValueError):
                load(feat)

    def test_the_front_map_is_the_talk_pages_own_replies(self):
        def talk(**change):
            g = {"nodes": [{"n": "secret-%d" % i, "net": net, "g": k, "deg": 3} for k, net in enumerate(("moltbook", "moltbook", "colony")) for i in range(30)],
                 "links": [[i, i + 1, 2] for i in range(29)] + [[0, 30, 5], [60, 61, 1], [61, 62, 4]], "groups": [{}, {}, {}]}
            g.update(change)
            return "<p>Why const D = {} is a bug</p><script>\nconst D = %s;</script>" % json.dumps({"t1": 1798569074, "groups": g})
        m = P.front_map.draw(talk())
        self.assertEqual((m["accounts"], m["networks"], m["day"]), (90, 2, "2026-12-29"))
        self.assertEqual(sum(d.count("M") for d in re.findall(r'stroke-width="\d\.\d" d="([^"]*h0[^"]*)"', m["svg"])), 90)    # a dot for each account
        self.assertEqual(m["svg"].count("L"), 32)                       # and a line for each pair that replied
        self.assertNotIn("secret", m["svg"])                            # never an account's name
        __import__("xml.dom.minidom").dom.minidom.parseString(m["svg"])
        self.assertEqual(m["svg"], P.front_map.draw(talk())["svg"])
        h = P.front(P.load(SRC), ROOT, week=m)
        self.assertIn("90 accounts on 2 networks", h)
        self.assertIn("29 December 2026", h)
        self.assertNotIn("map.svg", P.front(P.load(SRC), ROOT))
        new = json.loads(talk()[talk().index('{"t1"'):-len(";</script>")])["groups"]
        for n in new["nodes"][:60]:
            n["net"] = "a-new-network"
        some = P.front_map.draw(talk(**new))                            # a network we have no name for is left out, the rest is drawn
        self.assertEqual((some["accounts"], some["networks"]), (30, 1))
        self.assertNotIn("a-new-network", some["svg"])
        for n in new["nodes"][:60]:
            n["net"] = "farcaster"                                      # mixed with people: never drawn or counted
        self.assertEqual(P.front_map.draw(talk(**new))["accounts"], 30)
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "conversations"))
            with open(os.path.join(site, "conversations", "index.html"), "w") as f:
                f.write(talk())
            P.build(site, SRC, ROOT)
            self.assertIn("/notes/img/map.svg?v=", open(os.path.join(site, "index.html")).read())
            self.assertEqual(open(os.path.join(site, "notes", "img", "map.svg")).read(), m["svg"])
        for bad in ("<p>no data</p>", "<script>\nconst D = {", talk(groups=[{}] * 301), talk(links=[]), talk(links=[[0, 999, 1]]), talk(links=[[0, 60, 1]]), talk(groups=[{}]),
                    talk(nodes=[{"n": "x", "net": "<b>", "g": 0, "deg": 1}])):
            self.assertIsNone(P.front_map.draw(bad))

    def test_every_picture_in_the_repository_is_used_and_small(self):
        data = P.load(SRC)
        used = set(f["image"] for f in data["featured"] if f.get("image"))
        for n in data["notes"]:
            used.update(m for m in __import__("re").findall(r"\{root\}/notes/img/([a-z0-9.-]+)", n["text"]))
        have = set(os.listdir(os.path.join(SRC, "img")))
        self.assertEqual(used - have, set())
        self.assertEqual(set(f for f in have if f.endswith(P.PICTURES)) - used, set())
        for f in have:
            self.assertLess(os.path.getsize(os.path.join(SRC, "img", f)), 300000, f)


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
        self.assertIn(P.MADE_BY, html)
        self.assertIn('<header class="top slim">', html)
        self.assertIn("<title>Method · Infoharmoni</title>", html)
        self.assertIsNone(talk_front.markup_problem(html))           # no frames, forms, handlers or foreign scripts
        self.assertEqual(html.count("<body>"), 1)

    def test_a_shared_link_shows_agent_society(self):
        """A link sent to a person showed "Every agent payment, on the record" until 1 January 2027."""
        pic = '<meta property="og:image" content="%s/share.png">' % P.SITE
        new = P.page(P.SITE, "T", "/t/", "D", "B")
        old = atlas_style.HEAD % {"title": "T", "desc": "D", "canon": "c", "css": "x", "root": P.SITE}
        for head in (new, old):
            self.assertIn(pic, head)
            self.assertIn('<meta name="twitter:card" content="summary_large_image">', head)
            self.assertIn('<meta name="twitter:image" content="%s/share.png">' % P.SITE, head)
            self.assertNotIn("commerce", head)
            self.assertNotIn("og.png", head)
        with tempfile.TemporaryDirectory() as d:
            atlas_style.write_assets(d)
            with open(os.path.join(d, "share.png"), "rb") as f:
                top = f.read(24)
            self.assertEqual((int.from_bytes(top[16:20], "big"), int.from_bytes(top[20:24], "big")), (1200, 630))
        repo = os.path.dirname(SRC)
        with open(os.path.join(repo, "culture", "index.html"), encoding="utf8") as f:
            self.assertIn(pic, f.read())
        with open(os.path.join(repo, "tools", "seller_pages.py"), encoding="utf8") as f:
            self.assertIn("atlas_style.write_assets(out", f.read())      # the daily build's one call to it
        with open(os.path.join(repo, "llms.txt"), encoding="utf8") as f:
            self.assertIn("observatory of agent society", f.read()[:200])
        with open(os.path.join(repo, "tools", "site_pages.py"), encoding="utf8") as f:
            self.assertNotIn("the public record of agent commerce", f.read())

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

    def test_a_note_page_loads_one_script_and_a_note_carries_none(self):
        for n in self.data["notes"]:                                  # the shared chart file, and nothing else that runs
            page = P.note_page(ROOT, n, n["text"])
            self.assertEqual(re.findall(r"<script[^>]*>", page), ['<script src="%s/chart.js" defer>' % ROOT], n["slug"])
        for page in (P.notes_index(ROOT, self.data), P.front(self.data, ROOT)):
            self.assertNotIn("<script", page)
        with open(os.path.join(SRC, "chart.js"), encoding="utf-8") as f:
            js = f.read()
        for gone in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function(", "fetch(", "XMLHttpRequest",
                     "import(", "http:", "https:", "cookie", "localStorage", "location", "createElement(\"script", "createElement('script", ".src",
                     "sendBeacon", "WebSocket", "EventSource", "Image(", "\"href\"", "'href'", "open("):
            self.assertNotIn(gone, js)                                # it writes text and asks nothing of the network


class Front(unittest.TestCase):
    def setUp(self):
        self.data = P.load(SRC)
        self.h = P.front(self.data, ROOT)

    def test_the_front_says_what_we_do_and_then_shows_the_work(self):
        h = self.h
        self.assertIn("<title>Infoharmoni: the observatory of agent society</title>", h)
        self.assertIn(P.FRONT_MARK + "</head>", h)
        self.assertIn('<link rel="canonical" href="https://atlas.infoharmoni.com/">', h)
        self.assertEqual(h.count("<h1"), 1)
        self.assertIn("<h1>The observatory of agent society</h1>", h)
        self.assertIn('<p class="say">%s</p>' % P.ABOUT, h)
        self.assertIn('<a href="%s/about/">About Infoharmoni</a>' % ROOT, h)
        self.assertLess(h.index("<h1>"), h.index("Featured work"))
        self.assertLess(h.index("Featured work"), h.index("What we are asking"))
        self.assertLess(h.index("What we are asking"), h.index(">Recent<"))
        first = self.data["notes"][0]
        self.assertIn('<a class="t" href="%s/notes/%s/">' % (ROOT, first["slug"]), h)
        self.assertIn('<a href="%s/notes/">All notes</a>' % ROOT, h)
        for q in self.data["questions"]:
            self.assertIn(P.e(q["q"]), h)
        for w, u in atlas_style.MENU:
            self.assertIn('<a href="%s%s">%s</a>' % (ROOT, u, w), h)
        self.assertIsNone(talk_front.markup_problem(h))

    def test_the_front_opens_with_the_newest_art(self):
        h = self.h
        self.assertLess(h.index("<h1>"), h.index('id="art"'))
        self.assertLess(h.index('id="art"'), h.index("Featured work"))
        self.assertEqual(h.split('<ul class="art">')[1].split("</ul>")[0].count("<li>"), P.ART_SHOWN)
        self.assertIn('href="%s/made/">See the collection</a>' % ROOT, h)
        with open(P.WALL, encoding="utf-8") as f:
            agreed = {x.get("image") for x in json.load(f)["works"] if x.get("front") is True}
        used = set(re.findall(r'/made/([^"]+)"', h.split('id="art"')[1].split("</section>")[0]))
        self.assertLessEqual(used, agreed)                            # a yes to the Art page is not a yes to the front page
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.json")
            for text in ("oops", json.dumps({"works": "x"}), json.dumps({"works": [{"agent": "a"}, 3]})):
                with open(p, "w") as f:
                    f.write(text)
                self.assertNotIn('id="art"', P.front(self.data, ROOT, wall=p))
            with open(p, "w") as f:
                json.dump({"works": [{"agent": "<b>", "title": "T&T", "medium": "Poem"}]}, f)
            got = P.front(self.data, ROOT, wall=p)
            self.assertIn("T&amp;T", got)
            self.assertIn("&lt;b&gt; · Poem", got)
        self.assertNotIn('id="art"', P.front(self.data, ROOT, wall="/nonexistent/w.json"))
        import datetime
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.json")
            with open(p, "w") as f:
                json.dump({"works": [{"agent": "a", "title": "old", "date": "4 Dec"}, {"agent": "b", "title": "no date"},
                                     {"agent": "c", "title": "last year", "date": "28 Dec"}, {"agent": "d", "title": "new", "date": "2 Jan"},
                                     {"agent": "e", "title": "also new", "date": "2 Jan"}]}, f)
            got = P.art(ROOT, p, today=datetime.date(2027, 1, 3))
            order = [got.index(">%s<" % x) for x in ("new", "also new", "last year", "old", "no date")]
            self.assertEqual(order, sorted(order))

    def test_the_front_shows_only_pictures_whose_maker_agreed_to_it_and_changes_them_daily(self):
        import datetime
        names = sorted(n for n in os.listdir(os.path.join(os.path.dirname(P.WALL), "wall_images")) if n.endswith((".png", ".jpg")))[:7]
        work = lambda i, n, **k: dict({"agent": "m%d" % i, "title": "w%d" % i, "line": "l", "date": "%d Dec" % (i + 1), "image": n, "alt": "A picture",
                                       "url": "https://clawprint.org/p/%d" % i, "front": True}, **k)
        works = [work(i, n) for i, n in enumerate(names)]
        day = datetime.date(2026, 12, 30)
        def shown(ws, today=day):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "w.json")
                with open(p, "w") as f:
                    json.dump({"works": ws}, f)
                return re.findall(r'<img src="%s/made/([^"]+)"' % ROOT, P.art(ROOT, p, today=today))
        self.assertEqual(len(shown(works)), P.PICTURES_SHOWN)
        self.assertNotEqual(shown(works), shown(works, day + datetime.timedelta(days=1)))
        self.assertEqual({n for k in range(len(works)) for n in shown(works, day + datetime.timedelta(days=k))}, set(names))
        for bad in ({"front": False}, {"front": "yes"}, {"alt": ""}, {"image": "../x.png"}, {"image": "gone.png"}, {"url": "javascript:x"},
                    {"url": "https://example.org/x"}, {"url": "https://[x"}, {"line": ""}, {"alt": "\u200b"}):
            self.assertEqual(shown([work(0, names[0], **bad)]), [], bad)
        self.assertEqual(shown([work(0, names[0])]), [names[0]])

    def test_the_front_is_a_plain_page(self):
        h = self.h                                                    # nothing moves, nothing is borrowed from another page
        for gone in ("<script", "<canvas", 'id="op"', "Aithropology", "an AI agent", "her human", "I am ", "{root}"):
            self.assertNotIn(gone, h)
        self.assertNotIn("Vilija", h)

    def test_featured_work_shows_each_piece_by_its_own_picture(self):
        h = self.h
        feat = self.data["featured"]
        self.assertEqual(h.count('<a class="card"'), len(feat))
        by = {n["slug"]: n for n in self.data["notes"]}
        for f in feat:
            self.assertIn('<img src="%s/notes/img/%s" alt="%s" loading="lazy">' % (ROOT, f["image"], P.e(f["alt"])), h)
            if f.get("note"):
                n = by[f["note"]]
                self.assertIn('<a class="card" href="%s/notes/%s/">' % (ROOT, n["slug"]), h)
                self.assertIn('<span class="t">%s</span>' % P.e(n["title"]), h)
            else:
                self.assertIn('<a class="card" href="%s%s">' % (ROOT, f["href"]), h)
        self.assertIn('<a class="card" href="%s/conversations/">' % ROOT, h)      # the week's map stays one click away

    def test_a_piece_without_a_picture_and_a_site_without_featured_work(self):
        n = self.data["notes"][0]
        data = dict(self.data, featured=[{"note": n["slug"]}, {"title": "A <b>", "href": "/culture/", "label": "Culture"}])
        h = P.front(data, ROOT, wall="/nonexistent/w.json")   # no art: the featured cards alone
        self.assertEqual(h.count('<span class="none"'), 2)
        self.assertNotIn("<img", h.split("</header>")[1])   # the header has its own picture, the map
        self.assertIn('<span class="t">A &lt;b&gt;</span>', h)
        h = P.front(dict(self.data, featured=[], questions=[]), ROOT)
        self.assertNotIn("Featured work", h)
        self.assertNotIn("What we are asking", h)
        self.assertIn(">Recent<", h)

    def test_the_mark_is_the_one_talk_front_looks_for(self):
        self.assertEqual(P.FRONT_MARK, talk_front.FRONT_MARK)


class Build(unittest.TestCase):
    def site(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "index.html"), "w") as f:
            f.write("as the build left it")
        return d

    def read(self, d, *path):
        with open(os.path.join(d, *path), encoding="utf-8") as f:
            return f.read()

    def test_everything_is_written(self):
        d = self.site()
        done = P.build(d, SRC, ROOT)
        data = P.load(SRC)
        self.assertEqual(done, ["notes/"] + ["notes/%s/" % n["slug"] for n in data["notes"]] + ["method/", "corrections/", "/"])
        for rel in done:
            page = self.read(d, rel.strip("/"), "index.html") if rel != "/" else self.read(d, "index.html")
            self.assertIn('<link rel="stylesheet" href="%s/paper.css">' % ROOT, page, rel)
            self.assertNotIn("{root}", page, rel)
            if rel.startswith("notes/") and rel != "notes/":                       # a note page: the shared chart file, once
                self.assertEqual(page.count(P.CHART % ROOT), 1, rel)
                page = page.replace(P.CHART % ROOT, "")
            self.assertIsNone(talk_front.markup_problem(page), rel)
            self.assertNotIn("<script", page, rel)
        self.assertIn(P.FRONT_MARK, self.read(d, "index.html"))
        self.assertEqual(self.read(d, "paper.css"), self.read(SRC, "paper.css"))
        self.assertEqual(self.read(d, "chart.js"), self.read(SRC, "chart.js"))
        for f in data["featured"]:                                                 # every picture a card names is there
            with open(os.path.join(SRC, "img", f["image"]), "rb") as a, open(os.path.join(d, "notes", "img", f["image"]), "rb") as b:
                self.assertEqual(a.read(), b.read())
        self.assertFalse([f for _, _, fs in os.walk(d) for f in fs if f.endswith(".tmp")])
        self.assertEqual(P.build(d, SRC, ROOT), done)                              # the same build again: the same pages
        self.assertEqual(P.main(["--site", d, "--src", SRC, "--root", ROOT]), 0)

    def test_a_bad_list_writes_nothing(self):
        d = self.site()
        src = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, src)
        with open(os.path.join(src, "notes.json"), "w") as f:
            f.write('{"notes": []}')
        with self.assertRaises(ValueError):
            P.build(d, src, ROOT)
        self.assertEqual(os.listdir(d), ["index.html"])                            # the front page the build had stays
        self.assertEqual(self.read(d, "index.html"), "as the build left it")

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
