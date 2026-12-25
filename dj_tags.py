"""Read optional TagStudioSX grids and Serato markers without changing files."""
import base64
import re
import struct
import music_library


def cues(data, outros=None, fixed=None):
    if not data.startswith(b"\x01\x01"):
        return []
    encoded = data[2:].partition(b"\0")[0]
    raw = base64.b64decode(encoded + b"===")
    if not raw.startswith(b"\x01\x01"):
        return []
    offset = 2
    points = []
    while offset < len(raw) and len(points) < 64:
        end = raw.find(b"\0", offset)
        if end <= offset or end + 5 > len(raw):
            break
        size = int.from_bytes(raw[end+1:end+5], "big")
        body = raw[end+5:end+5+size]
        if len(body) != size:
            break
        if raw[offset:end] == b"CUE" and size >= 6:
            position = int.from_bytes(body[2:6], "big")
            points.append(position)
            label = body[12:].partition(b"\0")[0].decode("utf8",errors="replace").strip().casefold()
            # Only unambiguous energy annotations are advisory. A second,
            # unlabelled/manual marker at the same position takes precedence.
            if fixed is not None and not re.fullmatch(r"energy +(?:[1-9]|10)",label):
                fixed.add(position)
            if outros is not None and label in ("outro","outro cue","mix out","mix-out","mixout"):
                outros.append(position)
        offset = end + 5 + size
    return sorted(set(points))


def read(path, ms):
    grid, serato, marks = None, None, set()
    grid_count = 0
    fixed = set()
    outros = []
    with path.open("rb") as source:
        for key, raw, _ in music_library.frames(source):
            if not raw or len(raw) > 1024**2:
                continue
            try:
                if key == "TXXX" and raw[0] < 4:
                    text = raw[1:].decode(("latin1","utf16","utf-16-be","utf8")[raw[0]])
                    name, _, value = text.partition("\0")
                    if name.upper() == "TAGSTUDIO_BEATGRID":
                        grid_count += 1
                        fields = value.strip("\0\ufeff").split(";")
                        pairs = [p.strip().split("=", 1) for p in fields if "=" in p]
                        parts = dict(pairs)
                        bpm, first = float(parts["bpm"]), float(parts["first"])
                        if 40 <= bpm <= 300 and 0 <= first < min(60, ms/1000):
                            grid = dict(bpm=bpm, first=first, source="TagStudioSX")
                            # Explicit 4/4 confirmation, relative to this exact first beat.
                            shift = parts.get("confirmed_shift")
                            if (len(parts) == len(pairs) == len(fields) and
                                    parts.get("downbeat_v") == "1" and parts.get("meter") == "4/4" and
                                    shift in ("0", "1", "2", "3") and
                                    first + int(shift)*60/bpm < ms/1000 and
                                    .60 <= float(parts.get("conf", "1")) <= 1):
                                grid["confirmed_shift"] = int(shift)
                if key == "GEOB" and raw[0] in (0, 3):
                    _, _, desc, data = raw[1:].split(b"\0", 3)
                    if desc == b"Serato Markers2":
                        marks.update(p for p in cues(data,outros,fixed) if p < ms)
                    if desc == b"Serato BeatGrid" and data.startswith(b"\x01\x00"):
                        n = int.from_bytes(data[2:6], "big")
                        if 1 <= n <= 10000 and len(data) >= 6+8*n:
                            first = struct.unpack_from(">f", data, 6)[0]
                            bpm = struct.unpack_from(">f", data, 2+8*n)[0]
                            if 40 <= bpm <= 300 and -60 < first < ms/1000:
                                serato = dict(bpm=round(bpm,3), first=round(first,4), source="Serato")
            except (ValueError, KeyError, struct.error):
                continue
    if grid and grid_count != 1:
        grid.pop("confirmed_shift", None)
    return dict(grid=serato or grid, cues=sorted(marks), energy_cues=sorted(marks-fixed),
                outro_ms=min((p for p in outros if 12000 <= p < ms),default=None))
