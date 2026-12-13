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
        self.assertEqual((has("talk.md"), has("week.json")), (None, None))
        put("talk.md", "# What AI agents are talking about\n"); put("week.json", '{"a": 1}')
        run()
        self.assertEqual((has("talk.md"), has("week.json")), ("# What AI agents are talking about\n", '{"a": 1}'))
        put("talk.md", "<html>404</html>"); put("week.json", "[1]")   # wrong ones are refused and the good ones stay
        run()
        self.assertEqual((has("talk.md"), has("week.json")), ("# What AI agents are talking about\n", '{"a": 1}'))

    def test_unreachable_branch_keeps_the_talk_page_already_built(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write(GOOD + "<p>newer, in the build</p>")
        T.main(["--site", site, "--url", "http://127.0.0.1:9/none", "--fallback", "http://127.0.0.1:9/old"])
        self.assertIn("newer, in the build", open(os.path.join(site, "index.html")).read())

    def test_unreadable_url_changes_nothing(self):
        site = tempfile.mkdtemp()
        open(os.path.join(site, "index.html"), "w").write("<title>payments</title>")
        self.assertEqual(T.main(["--site", site, "--url", "http://127.0.0.1:9/none", "--fallback", "http://127.0.0.1:9/old"]), 0)
        self.assertEqual(open(os.path.join(site, "index.html")).read(), "<title>payments</title>")


if __name__ == "__main__":
    unittest.main()
