"""Summarise local pilot logs without copying titles, identifiers or file paths."""
import argparse
import json
from pathlib import Path
import math


def number(value):
    if type(value) not in (float,int) or not math.isfinite(value) or value<0:
        raise ValueError("invalid measurement")
    return value


def evaluate(lines, profile=None):
    first = final = None
    cpu, free, reserve, sender, ram = [],[],[],[],[]
    io = {}
    cores = []
    timestamps = []
    warnings = set()
    samples = 0
    complete_io = True
    mixes = []
    for line in lines:
        row = json.loads(line)
        if not isinstance(row,dict) or final is not None:
            raise ValueError("mixed measurements")
        if first is None:
            if row.get("start") is not True:
                raise ValueError("missing start")
            first=row
            continue
        if row.get("start"):
            raise ValueError("duplicate start")
        if row.get("completed") is True:
            final=row
        if row.get("failed") or "silence_start_seconds" in row:
            warnings.add("Audio prüfen")
        if row.get("station_missing") or row.get("metadata_error") or row.get("live") is False:
            warnings.add("Statuslücke")
        if "free_percent" in row:
            samples+=1
            if "time" in row:
                timestamps.append(number(row["time"]))
            cores.extend(number(v) for k,v in row["cpu"].items() if k.startswith("cpu") and k[3:].isdigit())
            free.append(number(row["free_percent"]))
            if "cpu" in row["cpu"]:
                cpu.append(number(row["cpu"]["cpu"]))
            if row.get("available_kib") is not None:
                ram.append(number(row["available_kib"]))
            for key in ("read_kib","write_kib","rx_bytes","tx_bytes"):
                if key in row.get("io",{}):
                    io[key]=io.get(key,0)+number(row["io"][key])
                else:
                    complete_io = False
        if "reserve_ms" in row:
            reserve.append(number(row["reserve_ms"]))
            sender.append(number(row["sender_free"]))
            if row.get("mix_at") is not None and number(row["mix_at"])>=1000*first["time"]:
                mixes.append(number(row["mix_ms"]))
    if not first or not final or first.get("standalone") is not True or not samples:
        raise ValueError("incomplete standalone run")
    if (first["clients"]!=final["clients"] or first["seconds"]!=final["seconds"]
            or number(final["time"])-number(first["time"])<number(first["seconds"])-1):
        raise ValueError("inconsistent run")
    if len(reserve)!=samples+1 or len(cpu)!=samples or len(ram)!=samples or not complete_io:
        warnings.add("Messwerte fehlen")
    if profile:
        if profile not in ("nas72","vps48"):
            raise ValueError("unknown profile")
        hours = 72 if profile=="nas72" else 48
        if number(first["seconds"]) < hours*3600 or final["time"]-first["time"] < hours*3600:
            warnings.add(f"Lauf kürzer als {hours} h")
        if profile=="nas72" and number(first["clients"])<10:
            warnings.add("Weniger als 10 Hörer")
        if not mixes:
            warnings.add("Keine Renderzeiten")
        if not cores:
            warnings.add("Keine Einzelkernwerte")
    times=[first["time"],*timestamps,final["time"]]
    if len(timestamps)!=samples or any(not 0<=b-a<=20 for a,b in zip(times,times[1:])):
        warnings.add("Messlücke")
    if not reserve or reserve[0]<48*3600000:
        warnings.add("Startreserve unter 48 h")
    p95=sorted(cpu)[math.ceil(.95*len(cpu))-1] if cpu else None
    if p95 is not None and p95>75:
        warnings.add("CPU-Reserve")
    if min(free+sender)<20:
        warnings.add("Speicherplatz")
    if (final["audio_ok"] is not True or final["gaps"] or number(final["slowest_kbit_s"])<172.8):
        warnings.add("Audio prüfen")
    return dict(clients=number(final["clients"]),seconds=number(final["seconds"]),
                cpu_p95=p95,free=min(free+sender),slow=number(final["slowest_kbit_s"]),
                hours=round(reserve[0]/3600000,2) if reserve else None,
                tb=number(final["projected_tb_30_days"]),ram_mib=min(ram)//1024 if ram else None,
                cpu_max=max(cpu,default=None),core_max=max(cores,default=None),
                io=io,mix_max=max(mixes,default=None),warnings=sorted(warnings))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("logs",nargs="+",type=Path)
    parser.add_argument("--profile",choices=["nas72","vps48"],help="Dauer und Mindestlast zusätzlich prüfen")
    args=parser.parse_args()
    print("| Lauf | Hörer | Sekunden | CPU p95 % | CPU max. % | Kern max. % | Lesen KiB | Schreiben KiB | RAM frei MiB (min.) | Platz frei % (min.) | Startpuffer h | kbit/s (min.) | Mix max. ms | TB/30 Tage | Befund |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    failed=False
    for index,path in enumerate(args.logs,1):
        try:
            with path.open(encoding="utf8") as f:
                r=evaluate(f,args.profile)
            failed |= bool(r["warnings"])
            values=[index]+[r[k] for k in ("clients","seconds","cpu_p95","cpu_max","core_max","ram_mib","free","hours","slow","mix_max","tb")]
            values[6:6]=[r["io"].get("read_kib"),r["io"].get("write_kib")]
            print("| "+" | ".join("–" if x is None else str(x) for x in values)+" | "+
                  (", ".join(r["warnings"]) or "Messwerte unauffällig")+" |")
        except (OSError,ValueError,KeyError,TypeError,OverflowError):
            print(f"| {index} | – | – | – | – | – | – | – | – | – | – | – | – | – | Messung unvollständig |")
            failed=True
    print("\nKurztests belegen keinen Dauerbetrieb. Mixfristen, OOM und externe Erreichbarkeit separat beurteilen.")
    if args.profile:
        print("Hosttrennung, 48 h ohne Core und Arbeitsrechner sowie Backup-Last separat belegen.")
    return int(failed)


if __name__=="__main__":
    raise SystemExit(main())
