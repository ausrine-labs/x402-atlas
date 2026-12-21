#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit f703a1c). Edit it there, not here.
import os
import tempfile
import unittest

import atlas_style
import menu_strip as m

ROOT = "https://atlas.example"


class Strip(unittest.TestCase):
    def test_the_same_words_as_every_page(self):
        s = m.strip(ROOT, "/brief/")
        for w, u in atlas_style.MENU:
            self.assertRegex(s, '<a href="%s%s"[^>]*>%s</a>' % (ROOT, u, w))
        self.assertIn('/payments/" aria-current="true">Payments', s)
        self.assertNotIn("Market brief", s)                            # old pages keep their address, not a place in the menu

    def test_a_note_sits_under_culture_with_its_own_row(self):
        s = m.strip(ROOT, "/notes/in-the-lab-and-in-the-open/")
        self.assertIn('/culture/" aria-current="true">Culture', s)
        self.assertIn('/notes/" aria-current="page">Notes', s)
        self.assertNotIn('aria-current="page">This week', s)

    def test_added_once_after_the_body_and_the_page_is_kept(self):
        page = "<html><body>\n<main>words</main></body></html>"
        new = m.add(page, ROOT, "/watch/")
        self.assertLess(new.index("<body>"), new.index(m.MARK))
        self.assertLess(new.index(m.MARK), new.index("<main>words</main>"))
        self.assertIsNone(m.add(new, ROOT, "/watch/"))
        self.assertIsNone(m.add("no body here", ROOT, "/watch/"))
        shared = atlas_style.HEAD % {"root": ROOT, "canon": ROOT + "/brief/", "title": "t", "desc": "d", "css": "c"}
        self.assertIsNone(m.add("<body>" + shared + "</body>", ROOT, "/brief/"))                       # a brief in the shared look: never two menus

    def test_night_colors_come_after_the_page_s_own_and_only_on_a_screen(self):
        new = m.add("<head><style>:root{--bg:#fff}</style></head><body><main>x</main></body>", ROOT, "/guide/")
        self.assertLess(new.index("--bg:#fff"), new.index("--bg:#06080F"))
        self.assertLess(new.index("@media screen{:root"), new.index("--bg:#06080F"))

    def test_only_the_standalone_pages(self):
        with tempfile.TemporaryDirectory() as d:
            for p in ("brief/index.html", "brief/2026-10-10/index.html", "watch/index.html", "board/index.html",
                      "notes/index.html", "notes/a-piece/index.html", "culture/index.html"):
                os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
                with open(os.path.join(d, p), "w") as f:
                    f.write("<body><p>x</p></body>")
            self.assertEqual(m.run(d, ROOT), ["brief/index.html", "brief/2026-10-10/index.html", "watch/index.html",
                                              "notes/index.html", "notes/a-piece/index.html", "culture/index.html"])
            self.assertEqual(m.run(d, ROOT), [])
            with open(os.path.join(d, "board/index.html")) as f:
                self.assertEqual(f.read(), "<body><p>x</p></body>")


if __name__ == "__main__":
    unittest.main()
