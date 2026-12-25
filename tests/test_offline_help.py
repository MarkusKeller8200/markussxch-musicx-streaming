import re
import unittest
from unittest.mock import patch

import build_info


class OfflineHelpTest(unittest.TestCase):
    def test_installed_help_is_local(self):
        template = build_info.read("dashboard/index.html")
        with patch.object(build_info, "git", return_value=""):
            page = build_info.render(template)
        panel = page.split('<dialog id="helpDialog"', 1)[1].split("</dialog>", 1)[0]
        self.assertIn("Start-MusiCX.cmd", panel)
        self.assertIn("radio config -q", panel)
        self.assertNotIn("<!-- installation-guide -->", panel)
        self.assertNotIn("<!-- version-label -->", panel)
        self.assertNotIn("src=", panel)
        self.assertIn("/security/advisories/new", panel)
        self.assertIn("/issues/new/choose", panel)
        topics = " ".join(re.findall('data-help="([^"]+)"', panel)).split()
        for key in ["plan", "studio", "autodj", "stream", "system", "library", "week", "sets"]:
            self.assertIn(key, topics)
            self.assertIn('href="#' + key + '"', page)
        for target in re.findall('data-open-help="([^"]+)"', page):
            self.assertIn(target, topics)
        self.assertTrue((build_info.ROOT / "docs/INSTALLATION.md").is_file())
