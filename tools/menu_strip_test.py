#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 57f6739). Edit it there, not here.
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
        self.assertNotIn("aria-current", s[s.index("<header"):])       # the payments record has no word in the menu to mark
        self.assertNotIn(">Payments<", s)
        self.assertNotIn("Market brief", s)                            # old pages keep their address, not a place in the menu

    def test_the_culture_page_is_marked_and_has_no_row_of_its_own(self):
        s = m.strip(ROOT, "/culture/")
        self.assertIn('/culture/" aria-current="true">Culture', s)
        self.assertEqual(s[s.index("<header"):].count("aria-current"), 1)
        self.assertEqual(s.count("<div>"), 1)                           # one row: the menu
        self.assertLess(s.index(">Notes<"), s.index(">Conversations<"))  # the site leads with what we write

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

    def test_the_culture_page_keeps_its_own_light_colors(self):
        page = "<head></head><body><main>x</main></body>"
        for root in (ROOT, ROOT + "/"):
            new = m.add(page, root, "/culture/")
            self.assertIn(m.MARK, new)
            self.assertNotIn("color-scheme:dark", new)
        self.assertIn("color-scheme:dark", m.add(page, ROOT, "/guide/"))

    def test_only_the_standalone_pages(self):
        with tempfile.TemporaryDirectory() as d:
            for p in ("brief/index.html", "brief/2026-10-10/index.html", "watch/index.html", "board/index.html",
                      "notes/index.html", "notes/a-piece/index.html", "culture/index.html"):
                os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
                with open(os.path.join(d, p), "w") as f:
                    f.write("<body><p>x</p></body>")
            self.assertEqual(m.run(d, ROOT), ["brief/index.html", "brief/2026-10-10/index.html", "watch/index.html", "culture/index.html"])
            self.assertEqual(m.run(d, ROOT), [])
            for p in ("board/index.html", "notes/index.html", "notes/a-piece/index.html"):       # the notes bring their own menu
                with open(os.path.join(d, p)) as f:
                    self.assertEqual(f.read(), "<body><p>x</p></body>")


if __name__ == "__main__":
    unittest.main()
