"""Read timing only. SYLT lyric onsets do not prove the duration of vocals."""
import json

import music_library


def lyric_times(raw, ms):
    if len(raw)<7 or raw[0]>3 or raw[4:6]!=b"\x02\x01":
        return []
    step = 2 if raw[0] in (1,2) else 1
    pos, times, description = 6, [], True
    while pos<len(raw):
        start = pos
        while pos+step<=len(raw) and raw[pos:pos+step]!=bytes(step):
            pos += step
        empty = pos==start
        pos += step
        if description:
            description = False
            continue
        if pos+4>len(raw):
            return []
        at = int.from_bytes(raw[pos:pos+4],"big")
        pos += 4
        if at>ms or (times and at<times[-1]) or len(times)>=4096:
            return []
        if not empty:
            times.append(at)
    return times


def read(path, ms):
    times, ranges = [], None
    try:
        with path.open("rb") as file:
            for key,raw,_ in music_library.frames(file,extra=("SYLT",)):
                if not raw or len(raw)>262144:
                    continue
                if key=="SYLT" and not times:
                    times = lyric_times(raw,ms)
                if key!="TXXX" or raw[0]>3:
                    continue
                text = raw[1:].decode(("latin1","utf16","utf-16-be","utf8")[raw[0]])
                name,_,value = text.partition("\0")
                if name.upper()!="MUSICX_VOCALS_MS":
                    continue
                if ranges is not None:
                    return None
                ranges = json.loads(value.strip("\0\ufeff"))
                if not isinstance(ranges,list) or len(ranges)>512:
                    return None
                end = 0
                for pair in ranges:
                    if (not isinstance(pair,list) or len(pair)!=2 or
                            not all(type(v) is int for v in pair) or not end<=pair[0]<pair[1]<=ms):
                        return None
                    end = pair[1]
    except (OSError,ValueError,RecursionError):
        return None
    if ranges is not None:
        return {"ranges":ranges}
    return {"onsets":times} if times else None
