"""Compile optional local announcements into an ordinary, immutable sender plan."""
from local_playout import utc_ms


def sources(config, folder, files):
    if not isinstance(config, dict) or set(config)-{"jingle", "spots", "starts_at"}:
        raise ValueError("invalid inserts")
    jingle = config.get("jingle")
    spots = config.get("spots", [])
    if not isinstance(spots, list) or len(spots)>500 or (not spots and not jingle):
        raise ValueError("expected a jingle or up to 500 spots")
    if spots or "starts_at" in config:
        utc_ms(config.get("starts_at"))
    available = {p.relative_to(folder).as_posix() for p in files}
    names = set()
    for rule in ([jingle] if "jingle" in config else []) + spots:
        extra = {"every"} if rule is jingle else {"at","priority"}
        if not isinstance(rule, dict) or set(rule)-({"file","gain_db"}|extra):
            raise ValueError("invalid insert fields")
        name = rule.get("file")
        gain = rule.get("gain_db",-6)
        if not isinstance(name,str) or name not in available:
            raise ValueError("insert file missing from import")
        if type(gain) is not int or not -24<=gain<=0:
            raise ValueError("gain_db must be -24..0")
        if rule is jingle:
            if type(rule.get("every")) is not int or not 1<=rule["every"]<=10000:
                raise ValueError("every must be 1..10000")
        else:
            utc_ms(rule.get("at"))
            if type(rule.get("priority",0)) is not int or not 0<=rule.get("priority",0)<=100:
                raise ValueError("priority must be 0..100")
        names.add(name)
    return names


def compile_plan(sequence, media, config, start, report, target_ms=49*3600000):
    """UTC spots take precedence over periodic IDs. Resolve collisions before slicing."""
    origin = utc_ms(start)
    jingle = config.get("jingle")
    slots = []
    for index,rule in sorted(enumerate(config.get("spots",[])),
                             key=lambda x:(-x[1].get("priority",0),utc_ms(x[1]["at"]),x[0])):
        at = utc_ms(rule["at"])-origin
        end = at+media[rule["file"]]["out_ms"]
        if at<0 or at>=target_ms:
            report(index+1,"outside")
        elif any(at<b and a<end for a,b,_ in slots):
            report(index+1,"conflict")
        else:
            slots.append((at,end,rule))
    slots.sort(key=lambda s:s[0])
    entries = []
    elapsed = tracks = cursor = 0

    def append(item, kind):
        nonlocal elapsed
        if len(entries)>=10000:
            raise ValueError("too many programme entries")
        entries.append(dict(item,entry_id=kind+str(len(entries))))
        elapsed += item["out_ms"]-item["in_ms"]-item["overlap_next_ms"]

    def insert(rule, kind):
        append(dict(media[rule["file"]],overlap_next_ms=0,gain_db=rule.get("gain_db",-6)),kind)

    while elapsed<target_ms or (entries and "gain_db" in entries[-1]):
        if cursor<len(slots) and slots[cursor][0]==elapsed:
            insert(slots[cursor][2],"spot")
            cursor+=1
            continue
        item = dict(sequence[tracks%len(sequence)])
        tracks+=1
        due = jingle and tracks%jingle["every"]==0
        # Preserve uninterrupted pairs. Never mix across an insert or split an
        # incoming transition. Resume at the first frame after the cut.
        while cursor<len(slots):
            at,_,rule = slots[cursor]
            available = item["out_ms"]-item["in_ms"]
            if at>=elapsed+available:
                break
            offset = at-elapsed
            if offset>0:
                append(dict(item,out_ms=item["in_ms"]+offset,overlap_next_ms=0),"part")
                item["in_ms"]+=offset
            insert(rule,"spot")
            cursor+=1
        remaining = item["out_ms"]-item["in_ms"]
        if (due or item["overlap_next_ms"]>=remaining or
                (cursor<len(slots) and slots[cursor][0]<=elapsed+remaining+1)):
            item["overlap_next_ms"]=0
        append(item,"music")
        if due and elapsed<target_ms:
            length = media[jingle["file"]]["out_ms"]
            if cursor==len(slots) or elapsed+length<=slots[cursor][0]:
                insert(jingle,"id")
    elapsed+=entries[-1]["overlap_next_ms"]
    entries[-1]["overlap_next_ms"]=0
    return entries,elapsed
