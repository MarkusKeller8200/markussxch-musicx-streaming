"""Regression checks for the product mark and dashboard headings."""
import re
import unittest
from pathlib import Path

import dashboard
import player

ROOT = Path(__file__).resolve().parents[1]


class BrandingTests(unittest.TestCase):
    def test_local_font(self):
        for root, assets in [(dashboard.ROOT, dashboard.FILES), (player.ROOT, player.ASSETS)]:
            name, mime = assets["/SpaceGrotesk.ttf"]
            self.assertEqual(mime, "font/ttf")
            self.assertEqual((root / name).resolve(), ROOT / "site/SpaceGrotesk.ttf")
            self.assertEqual((root / name).read_bytes()[:4], bytes([0, 1, 0, 0]))

    def test_wordmark(self):
        mark = '<span class="mxt"><span>M</span>usi<span>C</span><span>X</span>tream</span>'
        for path in ("dashboard/index.html", "site/player.html", "site/index.html", "site/core/index.html"):
            with self.subTest(path=path):
                html = (ROOT / path).read_text(encoding="utf-8")
                self.assertIn(mark, html)
                self.assertIn("<title>MusiCXtream", html)

    def test_icons(self):
        html = (ROOT / "dashboard/index.html").read_text(encoding="utf-8")
        script = (ROOT / "dashboard/ui.js").read_text(encoding="utf-8")
        for title in re.findall(r"<h2\b[^>]*>(.*?)</h2>", html, re.S):
            self.assertIn("data-icon=", title)
        for name in set(re.findall(r'data-icon="([^"]+)"', html)):
            self.assertRegex(script, rf'\b{re.escape(name)}:\s*"M')
        for field in ("queueTitle", "libraryTotals", "weekSetInfo", "heading"):
            self.assertIn(f'<span id="{field}">', html)
