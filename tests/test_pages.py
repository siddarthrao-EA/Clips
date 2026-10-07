"""Tests for clips/pages.py. Run from the repo folder:  python3 -m unittest tests.test_pages  (needs beautifulsoup4)"""
import unittest
from clips import pages

SITE = "https://x.github.io/Proj/"
HTML = {
    SITE: '<a href="page-02.html">2</a><a href="page-03.html#top">3</a><a href="page-glossary.html">g</a>'
          '<a href="https://github.com/me/Proj">gh</a><a href="#why">why</a><a href="doc.pdf">pdf</a>'
          '<a href="/Other/page-09.html">other</a><a href="mailto:a@b.c">m</a><a href="./">self</a><a href="index.html">self</a>',
    SITE + "page-02.html": '<a href="page-04.html">4</a><a href="index.html">home</a>',
    SITE + "page-03.html": "<p>none</p>",
    SITE + "page-glossary.html": "<p>none</p>",
    SITE + "page-04.html": '<a href="page-05.html">5</a>',
    SITE + "page-05.html": "",
}


def fetch(url):
    return HTML[url]


class Pages(unittest.TestCase):
    def test_follows_same_folder_two_levels(self):
        found, capped, problems = pages.discover(SITE + "#", fetch)
        self.assertEqual(found, [SITE, SITE + "page-02.html", SITE + "page-03.html", SITE + "page-glossary.html", SITE + "page-04.html"])
        self.assertFalse(capped)
        self.assertEqual(problems, [])

    def test_cap(self):
        found, capped, _ = pages.discover(SITE, fetch, max_pages=3)
        self.assertEqual(len(found), 3)
        self.assertTrue(capped)

    def test_landing_fails(self):
        found, _, problems = pages.discover(SITE, lambda u: 1 / 0)
        self.assertEqual(found, [])
        self.assertTrue(problems)

    def test_single_page(self):
        found, _, _ = pages.discover("https://x.github.io/SLUDGE/", lambda u: "<p>no links</p>")
        self.assertEqual(found, ["https://x.github.io/SLUDGE/"])
        self.assertEqual(pages.numbered(found), [(1, "https://x.github.io/SLUDGE/")])

    def test_index_html_is_the_folder(self):
        self.assertEqual(pages.normal("https://X.io/P/index.html?a=1#b"), "https://x.io/P/")

    def test_numbers(self):
        got = pages.numbered([SITE, SITE + "page-08.html", SITE + "page-glossary.html", SITE + "page-02.html", SITE + "notes.html"])
        self.assertEqual(got, [(1, SITE), (2, SITE + "page-02.html"), (8, SITE + "page-08.html"), (9, SITE + "page-glossary.html"), (10, SITE + "notes.html")])

    def test_slug(self):
        self.assertEqual(pages.slug("Fig. 1.1 — System Context"), "system-context")
        self.assertEqual(pages.slug("", "Vetter — operational"), "vetter-operational")
        self.assertEqual(pages.slug("Fig. 7.2 — Component Diagram (Proposed)"), "component-diagram-proposed")
        self.assertEqual(pages.slug("Café Überblick — Größe"), "cafe-uberblick-groe")
        self.assertEqual(pages.slug("", ""), "")
        self.assertLessEqual(len(pages.slug("A" * 50)), 30)

    def test_file_name(self):
        self.assertEqual(pages.file_name(7, {"id": "figure-01", "label": "Fig. 1 — Agent Topology", "title": "x"}), "page07_fig01_agent-topology")
        self.assertEqual(pages.file_name(1, {"id": "figure-08", "label": "", "title": ""}), "page01_fig08")


if __name__ == "__main__":
    unittest.main()
