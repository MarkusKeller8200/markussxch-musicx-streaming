"""Bootstrap the local pilot, never load a real music catalogue."""
import math
import os
from pathlib import Path
import secrets
import struct
import sys
import wave
import tempfile


def write_audio(path):
    rate = 44100
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, rate, 0, "NONE", "PCM"))
        for hz in (440, 660):
            for n in range(rate * 2):
                ramp = min(1, n / 441, (rate * 2 - n - 1) / 441)
                sample = round(2100 * ramp * math.sin(math.tau * hz * n / rate))
                out.writeframesraw(struct.pack("<hh", sample, sample))


def icecast_config(key, adaptive=False):
    if len(key) != 48 or any(c not in "0123456789abcdef" for c in key):
        raise ValueError("Invalid pilot key")
    fallback = """<mount type="normal">
    <mount-name>/musicx.mp3</mount-name>
    <fallback-mount>/smart.mp3</fallback-mount>
    <fallback-override>1</fallback-override>
  </mount>""" if adaptive else ""
    raw = os.getenv("MXT_CLIENTS", "12")
    if not (raw.isascii() and raw.isdecimal() and len(raw) <= 3 and
            not raw.startswith("0") and 2 <= int(raw) <= 512):
        raise ValueError("Invalid pilot limit")
    clients = int(raw)
    if os.getenv("MXT_RESERVE") == "4" and clients < 5:
        raise ValueError("Invalid pilot limit")
    return f"""<icecast>
  <location>Local</location><admin>radio@example.invalid</admin>
  <limits><clients>{clients}</clients><sources>{2 if adaptive else 1}</sources><burst-size>4096</burst-size></limits>
  {fallback}
  <authentication>
    <source-password>{key}</source-password>
    <relay-password>{secrets.token_hex(24)}</relay-password>
    <admin-user>admin</admin-user><admin-password>{secrets.token_hex(24)}</admin-password>
  </authentication>
  <hostname>localhost</hostname>
  <listen-socket><port>8000</port></listen-socket>
  <fileserve>0</fileserve>
  <paths>
    <basedir>/usr/share/icecast2</basedir><logdir>/tmp</logdir>
    <webroot>/usr/share/icecast2/web</webroot><adminroot>/usr/share/icecast2/admin</adminroot>
  </paths>
  <logging><accesslog>-</accesslog><errorlog>-</errorlog><loglevel>2</loglevel></logging>
</icecast>"""


if __name__ == "__main__":
    os.umask(0o077)
    if os.getenv("MXT_SOURCE_FILE"):
        os.environ["MUSICX_SOURCE"] = Path(os.environ["MXT_SOURCE_FILE"]).read_text().strip()
    if sys.argv[1] == "icecast":
        config = Path("/tmp/musicx.xml")
        config.write_text(icecast_config(os.environ.pop("MUSICX_SOURCE"), os.getenv("MUSICX_ADAPTIVE") == "1"))
        os.execl("/usr/bin/icecast2", "icecast2", "-c", str(config))
    elif sys.argv[1] == "standalone":
        rate = os.getenv("MXT_BITRATE", "192")
        if rate not in ("128", "192", "256", "320"):
            raise SystemExit("Invalid MXT_BITRATE")
        template = Path("/opt/musicx/standalone.liq").read_text()
        if template.count("bitrate=192,") != 1:
            raise SystemExit("Unexpected reserve template")
        with tempfile.NamedTemporaryFile(mode="w", suffix=".liq", delete=False) as script:
            script.write(template.replace("bitrate=192,", f"bitrate={rate},"))
        os.execlp("liquidsoap", "liquidsoap", script.name)
    elif sys.argv[1] == "liquidsoap":
        write_audio("/tmp/musicx.wav")
        os.execlp("liquidsoap", "liquidsoap", "/opt/musicx/radio.liq")
    else:
        raise SystemExit("Unknown service")
