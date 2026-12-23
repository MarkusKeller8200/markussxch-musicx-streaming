"""Read MPEG-1 Layer III timings from Xing/Info, VBRI or CBR frames."""
from pathlib import Path
from music_library import syncsafe


def length_ms(path):
    with Path(path).open("rb") as file:
        head = file.read(10)
        offset = 10 + syncsafe(head[6:10]) if head[:3] == b"ID3" else 0
        file.seek(offset)
        buf = file.read(65536)
        for i in range(len(buf)-2000):
            if buf[i] != 255 or buf[i+1] & 254 != 250:
                continue
            rate = (44100,48000,32000,0)[(buf[i+2] >> 2) & 3]
            kbps = (0,32,40,48,56,64,80,96,112,128,160,192,224,256,320,0)[buf[i+2] >> 4]
            if not rate or not kbps:
                continue
            frame = 144000 * kbps // rate + ((buf[i+2] >> 1) & 1)
            if buf[i+frame] != 255 or buf[i+frame+1] & 254 != 250:
                continue
            for tag in (b"Info", b"Xing", b"VBRI"):
                pos = buf.find(tag, i+4, i+48)
                if pos < 0:
                    continue
                if tag == b"VBRI":
                    start = pos + 14
                elif buf[pos+7] & 1:
                    start = pos + 8
                else:
                    continue
                count = int.from_bytes(buf[start:start+4], "big")
                if count:
                    return round(count * 1152000 / rate), tag.decode()
            if buf[i+frame+2] >> 4 != buf[i+2] >> 4:
                break
            end = file.seek(0, 2)
            file.seek(-128, 2)
            if file.read(3) == b"TAG":
                end -= 128
            return round((end-offset-i) * 8 / kbps), "CBR estimate"
    raise ValueError("No supported MPEG header")
