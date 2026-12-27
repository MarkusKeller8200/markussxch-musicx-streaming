"""Bounded 44.1 kHz stereo s16le handover. Source adapters must enforce read deadlines."""
import struct


RATE = 44100
BLOCK = RATE//10*4


def audible(data):
    return any(abs(v[0])>128 for v in struct.iter_unpack("<h",data))


def transition(intro, source, outro, frames, cancelled=lambda:False, report=lambda reason:None, before_intro=lambda:True, live=False, overlay=None):
    """Yield announcement, bounded live audio and return. Never announce an absent source."""
    for clip in (intro,outro):
        if not isinstance(clip,bytes) or not 0<len(clip)<=120*RATE*4 or len(clip)%4 or not audible(clip):
            raise ValueError("two audible local jingles required")
    if type(frames) is not int or not 0<frames<=86400*RATE or intro==outro:
        raise ValueError("invalid duration or duplicate jingle")
    if cancelled():
        report("cancelled_before_start")
        return
    try:
        iterator = iter(source)
        first = next(iterator)
    except (StopIteration,OSError,ValueError):
        report("unavailable")
        return
    def valid(data):
        return isinstance(data,bytes) and 0<len(data)<=BLOCK and len(data)%4==0
    if not valid(first) or not audible(first):
        report("no_signal")
        return
    if cancelled() or not before_intro():
        report("cancelled_before_start")
        return
    for offset in range(0,len(intro),BLOCK):
        part = intro[offset:offset+BLOCK]
        yield overlay(part,offset,len(intro),False) if overlay else part
    left = frames*4
    silence = 0
    reason = "completed"
    data = first
    if live and cancelled():
        reason = "cancelled"
        left = 0
    elif live:
        # The preflight sample predates the announcement. Resume at the live edge.
        try:
            data = next(iterator)
        except (StopIteration,OSError,ValueError):
            reason = "interrupted"
            left = 0
    while left:
        if cancelled():
            reason = "cancelled"
            break
        if not valid(data):
            reason = "invalid_audio"
            break
        block = data[:left]
        silence = 0 if audible(block) else silence+len(block)
        if silence>=2*RATE*4:
            reason = "silence"
            break
        yield block
        left -= len(block)
        if left and cancelled():
            reason = "cancelled"
            break
        if left:
            try:
                data = next(iterator)
            except (StopIteration,OSError,ValueError):
                reason = "interrupted"
                break
    for offset in range(0,len(outro),BLOCK):
        part = outro[offset:offset+BLOCK]
        yield overlay(part,offset,len(outro),True) if overlay else part
    report(reason)
