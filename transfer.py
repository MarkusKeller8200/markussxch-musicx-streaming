"""Private, resumable Core transfer. Core dispatch serialises mutations."""
from contextlib import closing
import base64
import json
import os
import shutil
import time
from station_api import MAX, digest, encode

BLOCK = 512 * 1024


def receive(core, sha, job):
    size = job["size"]
    if type(size) is not int or not 0 < size <= MAX:
        raise ValueError()
    dest = core.root / (sha + ".mp3")
    part = dest.with_suffix(".part")
    if dest.exists():
        if dest.stat().st_size != size:
            return 409, b"{}"
        reply = dict(offset=size, duration_ms=core.radio.duration(sha))
        with closing(core.db()) as db:
            uid = sha[:24]
            row = db.execute("SELECT data FROM tracks WHERE id=?", (uid,)).fetchone()
            if row:
                track = json.loads(row[0])
                version = db.execute("SELECT data FROM analyses WHERE track=? AND version=?",
                                     (uid,"audio-1")).fetchone()
                if version:
                    track["analysis"] = json.loads(version[0])
                reply["track_checksum"] = digest(encode(track))
        return 200, encode(reply)
    offset = part.stat().st_size if part.exists() else 0
    if offset > size or part.is_symlink():
        return 409, b"{}"
    if shutil.disk_usage(core.root).free < size-offset+MAX:
        raise OSError("disk reserve")
    if "chunk" in job:
        if job["offset"] != offset:
            return 409, b"{}"
        block = base64.b64decode(job["chunk"], validate=True)
        if len(block) != min(size-offset, BLOCK) or not block or digest(block) != job["checksum"]:
            raise ValueError()
        with part.open("ab") as stream:
            stream.write(block)
            stream.flush()
            os.fsync(stream.fileno())
        offset += len(block)
    if offset == size:
        if digest(part.read_bytes()) != sha:
            part.replace(dest.with_suffix(".invalid"))
            raise ValueError()
        part.replace(dest)
        try:
            ms = core.radio.duration(sha)
        except Exception:
            dest.replace(dest.with_suffix(".invalid"))
            raise
        return 200, encode(dict(offset=size, duration_ms=ms))
    return 200, encode(dict(offset=offset))


def upload(fetch, sha, data, progress):
    path = "/v1/uploads/" + sha
    size = len(data)
    rate = int(os.getenv("MXT_KIB_S", "0")) * 1024
    if rate < 0:
        raise ValueError("invalid bandwidth")
    def post(**fields):
        return json.loads(fetch("POST", path, encode(dict(size=size, **fields)), "worker"))
    reply = post()
    while reply["offset"] < size:
        pos = reply["offset"]
        if pos < 0:
            raise ValueError("invalid offset")
        block = data[pos:pos+BLOCK]
        start = time.monotonic()
        reply = post(offset=pos, checksum=digest(block), chunk=base64.b64encode(block).decode())
        if reply["offset"] != pos+len(block):
            raise ValueError("unexpected offset")
        progress(size-reply["offset"])
        if rate:
            time.sleep(max(0, len(block)/rate-(time.monotonic()-start)))
    if reply["offset"] != size:
        raise ValueError("file size mismatch")
    return reply
