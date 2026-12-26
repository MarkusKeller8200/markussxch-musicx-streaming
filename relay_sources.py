"""Operator-owned list for planning only. No URL is opened by the dashboard."""
from datetime import date
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit


def approved(path=None):
    if path is None:
        path = os.environ.get("MXT_RELAY_FILE")
    if not path:
        return []
    file = Path(path)
    if file.stat().st_size > 65536:
        raise ValueError("catalog too large")
    rows = json.loads(file.read_bytes())
    if not isinstance(rows,list) or len(rows)>100:
        raise ValueError("invalid source list")
    seen = set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"name","url","until"} or not all(
                isinstance(v,str) for v in row.values()):
            raise ValueError("invalid source")
        name,url,until = row["name"],row["url"],row["until"]
        if not 1<=len(name.strip())<=70 or date.fromisoformat(until).isoformat()!=until:
            raise ValueError("invalid approval")
        if url in seen or len(url)>500 or not re.fullmatch(
                r"https://[a-z0-9.-]+(?:/[a-zA-Z0-9_./~-]*)?",url):
            raise ValueError("expected a public HTTPS URL without credentials or parameters")
        host = urlsplit(url).hostname
        if (not host or "." not in host or host.endswith((".local",".localhost",".internal"))
                or not host.split(".")[-1].isalpha() or any(not part for part in host.split("."))):
            raise ValueError("invalid host")
        seen.add(url)
    return rows
