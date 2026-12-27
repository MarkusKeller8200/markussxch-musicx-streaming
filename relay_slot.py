"""Single scheduled handover for a trusted PCM adapter. No network or UI access."""
import time
from relay_sequence import RATE, transition


def slot(start, end, intro, source, outro, *, approved, busy, report,
         cancelled=lambda: False, clock=time.monotonic, sleep=time.sleep, live=False, overlay=None):
    """Monotonic seconds. Call once per occurrence with a paced output consumer."""
    cue = start - len(intro)/(4*RATE)
    frames = round((end-start)*RATE)
    if not 0 < frames <= 86400*RATE:
        raise ValueError("invalid window")
    while clock() < cue:
        if cancelled():
            report("cancelled_before_start")
            return
        sleep(max(0, min(.1, cue-clock())))
    def blocked():
        if not approved():
            return "not_approved"
        if busy():
            return "studio_busy"
        if clock() >= start or clock() > cue+.25:
            return "missed"
        return None
    reason = blocked()
    if reason:
        report(reason)
        return
    # Recheck after the adapter's first read, before committing the announcement.
    def ready():
        nonlocal reason
        reason = blocked()
        return not reason
    def stop():
        nonlocal reason
        if not approved():
            reason = "revoked"
        elif busy():
            reason = "studio_busy"
        elif clock() >= end:
            reason = "deadline"
        return bool(reason) or cancelled()
    yield from transition(intro,source,outro,frames,stop,lambda state:report(reason or state),
                          before_intro=ready,live=live,overlay=overlay)
