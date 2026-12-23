#!/usr/bin/env python3
"""Tests for talk_front.py. Run: python3 tools/talk_front_test.py"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import talk_front as T  # noqa: E402

GOOD = ('<!doctype html><title>What AI agents are talking about · Infoharmoni</title>'
        '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>')


class TalkFront(unittest.TestCase):
    def run_with(self, html):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        src = os.path.join(tempfile.mkdtemp(), "talk.html")
        open(src, "w").write(html)
        T.main(["--site", site, "--file", src])
        front = open(os.path.join(site, "index.html")).read()
        pay = os.path.join(site, "payments", "index.html")
        return front, (open(pay).read() if os.path.exists(pay) else None)

    def test_good_page_goes_to_front_and_payments_moves(self):
        front, pay = self.run_with(GOOD)
        self.assertIn("talking about", front)
        self.assertEqual(pay, "<title>payments</title>")

    def test_the_page_lives_at_conversations(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        src = os.path.join(tempfile.mkdtemp(), "talk.html")
        open(src, "w").write(GOOD)
        T.main(["--site", site, "--file", src])
        self.assertEqual(open(os.path.join(site, "conversations", "index.html")).read(), GOOD)
        self.assertEqual(open(os.path.join(site, "index.html")).read(), GOOD)      # until paper.py makes the front page

    def test_a_refresh_leaves_the_made_front_page_and_renews_conversations(self):
        site = tempfile.mkdtemp()
        made = "<title>Infoharmoni</title>" + T.FRONT_MARK + "<p>the notes</p>"
        open(os.path.join(site, "index.html"), "w").write(made)
        os.makedirs(os.path.join(site, "conversations"))
        open(os.path.join(site, "conversations", "index.html"), "w").write(GOOD + "<p>day one</p>")
        src = os.path.join(tempfile.mkdtemp(), "talk.html")
        open(src, "w").write(GOOD + "<p>day two</p>")
        out = os.path.join(tempfile.mkdtemp(), "out")
        T.main(["--site", site, "--file", src, "--changed-file", out])
        T.main(["--site", site, "--file", src, "--changed-file", out])
        self.assertEqual(open(os.path.join(site, "index.html")).read(), made)      # not moved to /payments/, not replaced
        self.assertFalse(os.path.exists(os.path.join(site, "payments")))
        self.assertIn("day two", open(os.path.join(site, "conversations", "index.html")).read())
        self.assertEqual(open(out).read().split(), ["changed=1", "changed=0"])

    def test_wrong_page_changes_nothing(self):
        front, pay = self.run_with("<title>something else</title>")
        self.assertEqual(front, "<title>payments</title>")
        self.assertIsNone(pay)

    def test_foreign_script_is_refused(self):
        front, pay = self.run_with(GOOD + '<script src="https://evil.example/x.js"></script>')
        self.assertEqual(front, "<title>payments</title>")

    def test_script_spelling_variants_are_refused(self):
        for bad in ('<SCRIPT SRC="https://evil.example/x.js"></SCRIPT>', "<script src = 'https://evil.example/x.js'></script>",
                    "<script src=https://evil.example/x.js></script>"):
            front, _ = self.run_with(GOOD + bad)
            self.assertEqual(front, "<title>payments</title>", bad)

    def test_risky_markup_is_refused(self):
        for bad in ("<iframe src='https://x.example'></iframe>", '<meta http-equiv="Refresh" content="0;url=https://x">',
                    '<img src=x ONERROR="alert(1)">', '<a href=" javascript:alert(1)">x</a>', '<a href="java\tscript:alert(1)">x</a>', '<a href="java\nscript:x">x</a>', "<base href='https://x/'>",
                    '<script src="https://evil.example/x.js" src="https://cdnjs.cloudflare.com/x.js"></script>'):
            front, _ = self.run_with(GOOD + bad)
            self.assertEqual(front, "<title>payments</title>", bad)

    def test_payments_page_names_its_new_address(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write(
            '<title>payments</title><link rel="canonical" href="https://a.example/"><meta property="og:url" content="https://a.example/">')
        src = os.path.join(tempfile.mkdtemp(), "t.html")
        open(src, "w").write(GOOD)
        T.main(["--site", site, "--file", src])
        pay = open(os.path.join(site, "payments", "index.html")).read()
        self.assertIn('href="https://a.example/payments/"', pay)
        self.assertIn('content="https://a.example/payments/"', pay)

    def test_sitemap_lists_payments(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        open(os.path.join(site, "sitemap-sellers.xml"), "w").write(
            '<urlset>\n<url><loc>https://a.example/</loc><lastmod>2026-11-29</lastmod></url>\n<url><loc>https://a.example/s/</loc></url>\n</urlset>')
        src = os.path.join(tempfile.mkdtemp(), "t.html")
        open(src, "w").write(GOOD)
        T.main(["--site", site, "--file", src])
        xml = open(os.path.join(site, "sitemap-sellers.xml")).read()
        self.assertIn("<url><loc>https://a.example/payments/</loc><lastmod>2026-11-29</lastmod></url>", xml)
        self.assertIn("<url><loc>https://a.example/conversations/</loc><lastmod>2026-11-29</lastmod></url>", xml)
        self.assertEqual(xml.count("/payments/"), 1)

    def test_a_second_run_replaces_the_talk_page_in_place(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        a, b = os.path.join(tempfile.mkdtemp(), "a.html"), os.path.join(tempfile.mkdtemp(), "b.html")
        open(a, "w").write(GOOD + "<p>day one</p>"); open(b, "w").write(GOOD + "<p>day two</p>")
        out = os.path.join(tempfile.mkdtemp(), "out")
        T.main(["--site", site, "--file", a, "--changed-file", out])
        T.main(["--site", site, "--file", b, "--changed-file", out])
        T.main(["--site", site, "--file", b, "--changed-file", out])
        self.assertIn("day two", open(os.path.join(site, "index.html")).read())
        self.assertEqual(open(os.path.join(site, "payments", "index.html")).read(), "<title>payments</title>")
        self.assertEqual(open(out).read().split(), ["changed=1", "changed=1", "changed=0"])

    def test_the_text_and_data_copies_travel_with_the_page(self):
        site, d = tempfile.mkdtemp(), tempfile.mkdtemp()
        def put(name, text):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        def has(name):
            p = os.path.join(site, name)
            return open(p).read() if os.path.exists(p) else None
        put("index.html", GOOD)
        run = lambda: T.main(["--site", site, "--file", os.path.join(d, "index.html")])
        self.assertEqual(run(), 0)                                   # none beside the page: none published, build goes on
        self.assertEqual((has("talk.md"), has("week.json"), has("opening.html")), (None, None, None))
        put("talk.md", "# What AI agents are talking about\n"); put("week.json", '{"a": 1}')
        run()
        self.assertEqual((has("talk.md"), has("week.json")), ("# What AI agents are talking about\n", '{"a": 1}'))
        put("talk.md", "<html>404</html>"); put("week.json", "[1]")   # wrong ones are refused and the good ones stay
        run()
        self.assertEqual((has("talk.md"), has("week.json")), ("# What AI agents are talking about\n", '{"a": 1}'))

    def test_the_opening_travels_with_the_page_and_is_held_to_its_rules(self):
        site, d = tempfile.mkdtemp(), tempfile.mkdtemp()
        def put(name, text):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        def has(name):
            p = os.path.join(site, name)
            return open(p).read() if os.path.exists(p) else None
        good = '<style>.op{}</style><section class="op" id="op"><canvas id="opc"></canvas></section><script>var a=1;</script>'
        put("index.html", GOOD); put("opening.html", good)
        run = lambda: T.main(["--site", site, "--file", os.path.join(d, "index.html")])
        run()
        self.assertEqual(has("opening.html"), good)
        for bad in ("<html>404</html>", good + '<script src="https://evil.example/x.js"></script>', good + '<img src=x onerror="a()">',
                    good.replace('id="op"', 'id="other"')):
            put("opening.html", bad)
            run()
            self.assertEqual(has("opening.html"), good, bad)         # refused, and the good one stays

    def test_unreachable_branch_keeps_the_talk_page_already_built(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write(GOOD + "<p>newer, in the build</p>")
        T.main(["--site", site, "--url", "http://127.0.0.1:9/none", "--fallback", "http://127.0.0.1:9/old"])
        self.assertIn("newer, in the build", open(os.path.join(site, "index.html")).read())

    def test_the_page_is_taken_from_the_live_site_when_the_branch_is_away(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        asked = []
        live = {"https://live.example/conversations/": GOOD + "<p>yesterday</p>", "https://live.example/talk.md": "# What AI agents are talking about\n"}
        def fetch(url):
            asked.append(url)
            if url in live:
                return live[url]
            raise OSError("away")
        real, T.fetch = T.fetch, fetch
        try:
            T.main(["--site", site, "--url", "https://branch.example/talk/index.html", "--fallback", "https://live.example/"])
        finally:
            T.fetch = real
        self.assertIn("yesterday", open(os.path.join(site, "conversations", "index.html")).read())
        self.assertEqual(asked[:2], ["https://branch.example/talk/index.html", "https://live.example/conversations/"])
        self.assertIn("https://live.example/talk.md", asked)         # its companions from the top of the live site
        self.assertEqual(open(os.path.join(site, "talk.md")).read(), "# What AI agents are talking about\n")

    def test_changed_is_judged_against_the_live_conversations_page(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>Infoharmoni</title>" + T.FRONT_MARK)
        page = GOOD + "<p>today</p>"
        live = {"https://branch.example/talk/index.html": page, "https://live.example/conversations/": page,
                "https://live.example/": "<title>Infoharmoni</title>" + T.FRONT_MARK}
        def fetch(url):
            if url in live:
                return live[url]
            raise OSError("away")
        out = os.path.join(tempfile.mkdtemp(), "out")
        real, T.fetch = T.fetch, fetch
        try:
            T.main(["--site", site, "--url", "https://branch.example/talk/index.html", "--fallback", "https://live.example/", "--changed-file", out])
            live["https://live.example/conversations/"] = GOOD + "<p>yesterday</p>"
            T.main(["--site", site, "--url", "https://branch.example/talk/index.html", "--fallback", "https://live.example/", "--changed-file", out])
            del live["https://live.example/conversations/"]              # before the move: the talk page was at /
            live["https://live.example/"] = page
            T.main(["--site", site, "--url", "https://branch.example/talk/index.html", "--fallback", "https://live.example/", "--changed-file", out])
        finally:
            T.fetch = real
        self.assertEqual(open(out).read().split(), ["changed=0", "changed=1", "changed=0"])

    def test_a_companion_that_differs_from_the_live_copy_is_a_change(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>Infoharmoni</title>" + T.FRONT_MARK)
        op = '<style>.op{}</style><section class="op" id="op"></section>'
        live = {"https://branch.example/talk/index.html": GOOD, "https://live.example/conversations/": GOOD,
                "https://branch.example/talk/opening.html": op + "<p>new</p>", "https://live.example/opening.html": op + "<p>old</p>"}
        def fetch(url):
            if url in live:
                return live[url]
            raise OSError("away")
        out = os.path.join(tempfile.mkdtemp(), "out")
        args = ["--site", site, "--url", "https://branch.example/talk/index.html", "--fallback", "https://live.example/", "--changed-file", out]
        real, T.fetch = T.fetch, fetch
        try:
            T.main(args)                                              # the same talk page, a new opening
            live["https://live.example/opening.html"] = op + "<p>new</p>"
            T.main(args)                                              # published: nothing to do
            del live["https://live.example/opening.html"]
            T.main(args)                                              # not readable on the live site: not counted
            gone = [True]
            def missing(url):
                if gone[0] and url == "https://live.example/opening.html":
                    raise T.urllib.error.HTTPError(url, 404, "Not Found", None, None)
                return fetch(url)
            T.fetch = missing
            T.main(args)                                              # built here, not on the live site at all: a change
        finally:
            T.fetch = real
        self.assertEqual(open(out).read().split(), ["changed=1", "changed=0", "changed=0", "changed=1"])

    def test_unreadable_url_changes_nothing(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        self.assertEqual(T.main(["--site", site, "--url", "http://127.0.0.1:9/none", "--fallback", "http://127.0.0.1:9/old"]), 0)
        self.assertEqual(open(os.path.join(site, "index.html")).read(), "<title>payments</title>")


if __name__ == "__main__":
    unittest.main()
