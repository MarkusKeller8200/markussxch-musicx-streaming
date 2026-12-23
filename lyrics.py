"""Bounded ID3 lyrics for the local dashboard only."""
import music_library


def parse(key, raw):
    if not 5 <= len(raw) <= 262144 or raw[0]>3:
        return None
    timed = key=="SYLT"
    if timed and raw[4:6]!=b"\x02\x01":
        return None
    pos = 6 if timed else 4
    width = 2 if raw[0] in (1,2) else 1
    encoding = ["latin1","utf-16-le","utf-16-be","utf8"][raw[0]]

    def field(final=False):
        nonlocal pos,encoding
        start = pos
        if final:
            pos = len(raw)
        else:
            while raw[pos:pos+width]!=bytes(width):
                pos += width
                if pos>=len(raw):
                    raise ValueError("missing terminator")
        data = raw[start:pos]
        pos += width
        if raw[0]==1 and data.startswith((b"\xff\xfe",b"\xfe\xff")):
            encoding = "utf-16-le" if data[0]==255 else "utf-16-be"
        return data.decode(encoding).strip("\ufeff\0").replace("\r\n","\n").replace("\r","\n")

    field()
    if not timed:
        text = field(True).strip()
        return {"text":text} if text else None
    lines = []
    while pos<len(raw):
        text = field()
        if pos+4>len(raw) or len(lines)>=4096:
            return None
        ms = int.from_bytes(raw[pos:pos+4],"big")
        pos += 4
        if ms>86400000 or (lines and ms<lines[-1][0]):
            return None
        lines.append([ms,text])
    return {"lines":lines} if any(t.strip() for _,t in lines) else None


def read(source):
    plain = None
    try:
        for key,raw,_ in music_library.frames(source,extra=("SYLT","USLT")):
            if key not in ("SYLT","USLT"):
                continue
            try:
                item = parse(key,raw)
            except ValueError:
                continue
            if item and key=="SYLT":
                return item
            plain = plain or item
    except ValueError:
        pass
    return plain or {}
