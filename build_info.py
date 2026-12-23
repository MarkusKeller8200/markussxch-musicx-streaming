"""Build the offline help panel from the installed distribution."""
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    try:
        return (ROOT / path).read_text("utf-8").strip()
    except OSError:
        return ""


def git(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=3,
                                       stderr=subprocess.DEVNULL).decode().strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


def metadata():
    version = read("VERSION")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?", version):
        version = ""
    commit = tag = ""
    dirty = False
    if (ROOT / ".git").exists():
        commit = git("rev-parse", "HEAD")
        dirty = bool(git("status", "--porcelain"))
        if not dirty and version and git("tag", "--points-at", "HEAD", "--list", "v"+version):
            tag = "v"+version
    elif read("BUILD.json"):
        stamp = json.loads(read("BUILD.json"))
        if stamp.get("version") == version:
            commit, tag, dirty = (stamp.get(k) for k in ("commit", "tag", "dirty"))
    if not re.fullmatch("[0-9a-f]{40}", commit or ""):
        tag = commit = ""
    if dirty or tag != "v"+version:
        tag = ""
    stage = ("Lokal geändert" if dirty else "Entwicklung" if not tag else
             "Vorabversion" if "-" in version else "Stabil")
    return dict(version=version, commit=commit, tag=tag, dirty=dirty,
                label=f"{version or 'Version unbekannt'} · {stage} · {commit[:10] or 'Build unbekannt'}")


def notes(text):
    for block in re.split(r"(?m)^## ", text)[1:]:
        head = re.match(r"\[([0-9][\w.-]*)\]\s+[–-]\s+(\d{4}-\d\d-\d\d)", block)
        if head:
            short = re.search(r"(?ms)^### In Kürze\s*\n(.*?)(?=^### |\Z)", block)
            yield (*head.groups(), short[1].strip() if short else "")


def panel():
    m = metadata()
    meta = json.loads(read("project.json") or "{}")
    base = meta.get("repository", "")
    ref = m["tag"] or m["commit"]
    links = [("Projektseite", meta.get("project")), ("Repository", base)]
    if base:
        prefix = base + "/blob/" + (ref or "main") + "/"
        links += [("Mitwirken", prefix+"CONTRIBUTING.md"), ("API v1", prefix+"docs/API.md"),
                  ("Technische Änderungen", prefix+"CHANGELOG.md"), ("Fehler oder Idee melden", base+"/issues/new/choose")]
        if ref:
            links.append(("Quellstand" if not m["dirty"] else "Ausgangsstand", base+"/tree/"+ref))
        if m["tag"]:
            links.append(("Release", base+"/releases/tag/"+m["tag"]))
    html = ['<h2>Über MusiCXtream</h2>', '<p>'+escape(m["label"])+'</p>',
            '<p>Entwickelt von '+escape(meta.get("developer", "unbekannt"))+
            '. Für den Sender ist die jeweilige Betreiberin oder der jeweilige Betreiber verantwortlich.</p>']
    if not ref:
        html.append("<p>Der genaue Quellstand ist für diese Kopie nicht belegt.</p>")
    html.append('<p>'+' · '.join(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{title} ↗</a>'
                                 for title, url in links if url and url.startswith("https://"))+'</p>')
    html.append("<h2>Was ist neu?</h2>")
    entries = list(notes(read("CHANGELOG.md")))
    current = next((i for i,r in enumerate(entries) if r[0]==m["version"]), None)
    if current is None:
        html.append("<p>Für diesen Stand liegen keine veröffentlichten Hinweise vor.</p>")
    for version, date, body in entries[current:]:
        opened = " open" if version == m["version"] else ""
        html.append(f"<details{opened}><summary>{escape(version)} · {date}</summary><p>"+
                    escape(body or "Keine Kurzfassung vorhanden.")+"</p></details>")
    html.append("<h2>Softwarelizenzen</h2>")
    for item in json.loads(read("docs/third-party.json") or "{}").get("items", []):
        html.append("<div>"+escape(item["name"]+" · "+item["license"])+"</div>")
    for title, path in [("GPL · Programm", "LICENSE"), ("Space Grotesk · Schrift", "site/SpaceGrotesk-OFL.txt")]:
        html.append("<details><summary>"+title+"</summary><pre>"+escape(read(path) or "Lizenzdatei fehlt.")+"</pre></details>")
    symbol = '<i data-icon="code" aria-hidden="true"></i>'
    return "\n".join(html).replace("<h2>", "<h2>"+symbol)


def render(template):
    return re.sub(r"<!-- build-info -->.*?<!-- /build-info -->",
                  lambda _: "<!-- build-info -->"+panel()+"<!-- /build-info -->", template, flags=re.S)


if __name__ == "__main__":
    if "--check" in sys.argv:
        entries = list(notes(read("CHANGELOG.md")))
        if not entries or any(not row[2] for row in entries) or read("VERSION") not in {r[0] for r in entries}:
            raise SystemExit("Versionshinweis oder «In Kürze» fehlt")
    elif "--stamp" in sys.argv:
        (ROOT/"BUILD.json").write_text(json.dumps(metadata()), encoding="utf8")
    else:
        print(panel())
