# Copyright (c) 2026 James Stewart (LogicalCapybara). All rights reserved. See LICENSE.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sitecheck as s


def look(body, url="https://shop.test/", seconds=0.4):
    r = s.review(s.Fetched(url, url, 200, body, seconds, len(body)), 2026)
    return {c.name: c for c in r.checks}


GOOD = """<html><head><title>Maple Street Diner, home cooking</title><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Home cooking on Maple Street, open six days a week for lunch."></head><body>
<a href="tel:+19315550142">(931) 555-0142</a> Hours: Mon to Sat 11 am to 8 pm <a href="https://www.google.com/maps?q=x">Map</a>
<img src="a.jpg" alt="Pie"> &copy; 2019-2026</body></html>"""


class Checks(unittest.TestCase):
    def test_good_page_has_nothing_to_fix(self):
        self.assertEqual({c.state for c in look(GOOD).values()}, {"good"})

    def test_bare_page_is_flagged(self):
        c = look("<title>Home</title><p>Call 931-555-0142</p><img src=a> © 2014", "http://shop.test/")
        for name in ("Secure address", "Fits a phone", "Page title", "Tap to call", "Picture descriptions", "Copyright year"):
            self.assertEqual(c[name].state, "fix", name)
        self.assertIn("isn't set up", c["Tap to call"].found)

    def test_script_drawn_page_is_not_called_broken(self):
        c = look("<title>Maple Street Diner</title><div id=root></div><script src=app.js></script>")
        self.assertEqual(c["Tap to call"].state, "look")
        self.assertIn("Check by eye", c)

    def test_empty_alt_counts_as_described(self):
        self.assertEqual(look('<img src=a alt="">')["Picture descriptions"].state, "good")

    def test_script_text_is_not_read_as_a_phone(self):
        self.assertIn("No phone number", look("<script>var a='931-555-0142'</script><p>" + "word " * 60)["Tap to call"].found)

    def test_slow_page_asks_for_a_second_look(self):
        self.assertEqual(look(GOOD, seconds=5)["Server speed"].state, "look")

    def test_report_escapes_page_text(self):
        r = s.review(s.Fetched("https://x.test", "https://x.test", 200, "<title>&lt;script&gt;alert(1)&lt;/script&gt;</title>", 1, 1), 2026)
        self.assertNotIn("<script>", s.as_html(r))

    def test_addresses(self):
        self.assertEqual(s.normal_url("example.com"), "https://example.com")
        for bad in ("file:///etc/passwd", "ftp://a.test", "https://"):
            with self.assertRaises(ValueError):
                s.normal_url(bad)


if __name__ == "__main__":
    unittest.main()
