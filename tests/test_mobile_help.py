"""Exercise offline help inside a fresh, phone-sized browser document."""
from html import escape
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import build_info
import station_info

CHROME = shutil.which("google-chrome") or shutil.which("chromium")


class PublicHelpTest(unittest.TestCase):
    def test_no_private_links_in_public_help(self):
        with patch.object(station_info, "settings", return_value={}):
            page = station_info.page().decode()
        for expected in ("Radio hören", "Ausgabegerät", "Angabe offen", "Datenschutz", "Quellcode"):
            self.assertIn(expected, page)
        for private in ("#admin", "/api/", "Start-MusiCX", "station.json", "<script", "<img"):
            self.assertNotIn(private, page)

    @unittest.skipUnless(CHROME, "Chrome or Chromium unavailable")
    def test_mobile_offline(self):
        read = build_info.read
        with patch.object(build_info, "git", return_value=""):
            markup = build_info.render(read("dashboard/index.html"))
        js = read("dashboard/ui.js")
        help_code = js[js.rindex(';(()=>{\n const dialog=document.getElementById("helpDialog")'):]
        # Keep all requests local. Exercise the installed markup, stylesheet and dialog events.
        fragment = markup[markup.index('<button id="quickHelp"'):markup.index("</dialog>")+9]
        report = markup[markup.index('<button type="button" data-open-help="installation"'):
                        markup.index('<div id="versions"')]
        self.assertTrue(help_code.startswith(";(()=>{"))
        app = ('<!doctype html><meta charset="utf-8"><style>'+read("dashboard/ui.css")+
               '</style><body><aside>'+fragment+'</aside>'+report+'<script>'+help_code+'</script>')
        with patch.object(station_info, "settings", return_value={"contact": "a"*250}):
            public = station_info.page().decode().replace(
                '<link rel="stylesheet" href="/station.css">', '<style>'+read("site/station.css")+'</style>')
        script = """
        window.onload=()=>{
          const box=document.querySelector('#app'), doc=box.contentDocument;
          const get=id=>doc.getElementById(id);
          const expect=(value,label)=>{if(!value)throw Error(label)};
          try{
            const dialog=get('helpDialog');
            doc.querySelector('[data-open-help="installation"]').click();
            expect(dialog.open && dialog.innerText.includes('Start-MusiCX.cmd'),'guide');
            expect(dialog.scrollWidth<=dialog.clientWidth+1,'guide overflow');
            get('helpClose').click();
            const initial=box.contentWindow.location.href;
            let pauses=0;
            box.contentWindow.HTMLMediaElement.prototype.pause=()=>{pauses++};
            get('quickHelp').click();
            get('helpQuery').value='Puffer';get('helpQuery').dispatchEvent(new Event('input'));
            expect(dialog.querySelector('details[open]'),'search');
            get('helpClose').click();
            expect(!dialog.open && box.contentWindow.location.href===initial && !pauses,'return');
            doc.querySelector('[data-open-help="feedback"]').click();
            get('helpActual').value='x'.repeat(7000);
            get('helpPrepare').click();
            expect(get('helpPreview').value.includes('x'.repeat(7000)),'report');
            expect(dialog.scrollWidth<=dialog.clientWidth+1,'report overflow');
            const page=document.querySelector('#public').contentDocument;
            expect(page.documentElement.scrollWidth<=360,'public overflow');
            document.body.dataset.result='passed';
          }catch(e){document.body.dataset.result='failed-'+e.message}
        };
        """
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fixture = root / "check.html"
            fixture.write_text('<!doctype html><meta charset="utf-8"><body>'+
                               ''.join('<iframe width="360" height="740" id="'+name+'" srcdoc="'+
                                       escape(content)+'"></iframe>' for name, content in
                                       [("app", app), ("public", public)])+
                               '<script>'+script+'</script>', encoding="utf8")
            result = subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-first-run",
                                     "--disable-background-networking", "--user-data-dir="+str(root/"profile"),
                                     "--dump-dom", fixture.as_uri()], capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[:300])
            print("MusiCX mobile browser test 360x740", flush=True)
            self.assertTrue(b'data-result="passed"' in result.stdout, result.stdout[:260])
