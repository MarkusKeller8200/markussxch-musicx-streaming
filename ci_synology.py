"""Exercise the release file using only locally tagged images, on alternate ports."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def compose(*args):
    return subprocess.check_output(["docker", "compose", "-p", "nascheck", "-f",
                                    "docker-compose.yml", *args])


def get(path):
    with urlopen("http://127.0.0.1:19081"+path, timeout=5) as reply:
        return reply.read()


def wait(path, predicate):
    last = None
    for _ in range(125):
        try:
            last = json.loads(get(path))
            if predicate(last):
                return last
        except (URLError, TimeoutError):
            pass
        time.sleep(2)
    raise AssertionError((path, last))


def main():
    os.environ.update(MXT_MONITOR_PORT="19081", MXT_PLAYER_PORT="19082", MXT_MUSIC="./songs")
    folder = Path("songs/nested")
    folder.mkdir(parents=True)
    assert len(compose("config", "--services").splitlines()) == 7
    compose("up", "-d", "--pull", "never")
    try:
        wait("/api/status", lambda s: s.get("live") and "Pruefton" in (s.get("title") or ""))
        page = get("/")
        assert b"127.0.0.1:19082" in page and b"Musikimport" in page
        assert b"Fortschritt" in page
        assert b"api/transfer" in get("/standalone.js")
        for request, expected in [(Request("http://127.0.0.1:19081/", data=b""),405),
                                  (Request("http://127.0.0.1:19081/api/transfer", headers={"Host":"invalid.example"}),403)]:
            try:
                urlopen(request, timeout=5)
            except HTTPError as e:
                assert e.code == expected
            else:
                raise AssertionError("Unexpected access")
        (folder/"broken.mp3").write_bytes(b"invalid")
        for hz in range(550,571):
            data = compose("exec", "-T", "library", "ffmpeg", "-v", "error", "-f", "lavfi",
                           "-i", f"sine=frequency={hz}:duration=25", "-metadata", f"title=Auto{hz}",
                           "-f", "mp3", "pipe:1")
            (folder/f"{hz}.MP3").write_bytes(data)
        wait("/api/transfer", lambda s: s.get("total")==22 and s.get("done")==0)
        m = wait("/api/transfer", lambda s: s.get("phase")=="Abgeschlossen")
        assert (m["done"],m["total"],m["errors"]) == (21,21,1)
        early = json.loads(compose("exec","-T","library","cat","/private/early-v1.json"))
        assert early["n"] == 20
        assert set(m)=={"phase","done","total","remaining","errors","conflicts","at"}
        wait("/api/status", lambda s: s.get("live") and (s.get("title") or "").startswith("Auto")
             and s.get("services", {}).get("reserve_ms", 0) >= 48*3600000)
        state = json.loads(compose("exec","-T","library","cat","/private/auto-v1.json"))
        assert 0 < state["renew_after"] < 10*3600  # short tones, capped at 10,000 entries
        with urlopen("http://127.0.0.1:19082/musicx.mp3",timeout=12) as stream:
            assert len(stream.read(16384)) == 16384
        before = compose("exec","-T","library","sha256sum","/private/keys","/private/auto-v1.json")
        compose("restart","library")
        wait("/api/transfer", lambda s:s.get("phase")=="Warte auf stabile Dateien")
        wait("/api/transfer", lambda s:s.get("phase")=="Abgeschlossen")
        assert compose("exec","-T","library","sha256sum","/private/keys","/private/auto-v1.json")==before
    except Exception:
        sys.stderr.buffer.write(compose("ps","-a"))
        sys.stderr.buffer.write(compose("logs","--tail","25","library","sender","web"))
        raise


if __name__ == "__main__":
    main()
