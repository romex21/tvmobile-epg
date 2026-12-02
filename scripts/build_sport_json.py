#!/usr/bin/env python3
"""
Construieste un ghid JSON (sport.json sau epg.json) din guide.xml (format XMLTV).

- Pentru fiecare canal din lista de canale (sport_channels.json / epg_channels.json)
  alege sursa cu cele mai multe emisiuni.
- Pastreaza doar emisiunile care nu s-au terminat, pe urmatoarele --hours ore (implicit 72).
- Daca un canal nu are date noi (sursa a picat), pastreaza datele lui din ghidul
  publicat anterior (previous.json), ca aplicatia sa arate ultimele date.

Foloseste doar biblioteca standard Python 3.
"""
import argparse
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

WINDOW_SECONDS = 72 * 3600  # se poate schimba cu --hours
XMLTV_TIME = re.compile(r"^(\d{14})\s*([+-]\d{4})?")


def parse_xmltv_time(value):
    """'20261202190000 +0200' -> secunde epoch (UTC). None daca formatul e invalid."""
    match = XMLTV_TIME.match((value or "").strip())
    if not match:
        return None
    stamp, offset = match.groups()
    dt = datetime.strptime(stamp, "%Y%m%d%H%M%S")
    if offset:
        sign = 1 if offset[0] == "+" else -1
        delta = timedelta(hours=int(offset[1:3]), minutes=int(offset[3:5]))
        dt = dt.replace(tzinfo=timezone(sign * delta))
    else:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def read_guide(path):
    """Returneaza {id_sursa: [ {s, e, t, g}, ... ]} din guide.xml."""
    by_source = {}
    if not path or not os.path.exists(path) or os.path.getsize(path) == 0:
        print(f"guide.xml lipseste sau e gol: {path}")
        return by_source
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        print(f"guide.xml nu poate fi citit: {error}")
        return by_source

    for programme in root.iter("programme"):
        source = programme.get("channel")
        start = parse_xmltv_time(programme.get("start"))
        stop = parse_xmltv_time(programme.get("stop"))
        title = clean(programme.findtext("title"))
        if not source or start is None or stop is None or stop <= start or not title:
            continue
        genre = clean(programme.findtext("category"))
        by_source.setdefault(source, []).append({"s": start, "e": stop, "t": title, "g": genre})
    return by_source


def in_window(programmes, now):
    """Doar emisiunile neterminate din fereastra aleasa, sortate, fara dubluri."""
    seen = set()
    result = []
    for p in sorted(programmes, key=lambda x: (x["s"], x["t"])):
        if p["e"] <= now or p["s"] >= now + WINDOW_SECONDS:
            continue
        key = (p["s"], p["t"].lower())
        if key in seen:
            continue
        seen.add(key)
        result.append(p)
    return result


def read_previous(path):
    """Ghidul publicat anterior: {id_canal: [programe]} si momentul actualizarii."""
    if not path or not os.path.exists(path):
        return {}, None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}, None
    previous = {}
    for p in data.get("programmes", []):
        channel = p.get("c")
        if channel and all(k in p for k in ("s", "e", "t")):
            previous.setdefault(channel, []).append(
                {"s": p["s"], "e": p["e"], "t": p["t"], "g": p.get("g", "")}
            )
    return previous, data.get("updated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", required=True, help="guide.xml descarcat de iptv-org/epg")
    parser.add_argument("--channels", required=True, help="sport_channels.json")
    parser.add_argument("--previous", help="sport.json publicat anterior (optional)")
    parser.add_argument("--out", required=True, help="unde se scrie ghidul JSON")
    parser.add_argument("--hours", type=int, default=72, help="cate ore de program se pastreaza (implicit 72)")
    args = parser.parse_args()

    global WINDOW_SECONDS
    WINDOW_SECONDS = args.hours * 3600

    now = int(time.time())
    with open(args.channels, encoding="utf-8") as handle:
        channels = json.load(handle)["channels"]

    by_source = read_guide(args.guide)
    previous, previous_updated = read_previous(args.previous)

    out_channels = []
    out_programmes = []
    fresh_channels = 0

    for channel in channels:
        out_channels.append({"id": channel["id"], "name": channel["name"], "group": channel["group"]})

        # Sursa cu cele mai multe emisiuni; la egalitate castiga ordinea din "sources"
        best = []
        best_source = None
        for source in channel["sources"]:
            candidate = in_window(by_source.get(source, []), now)
            if len(candidate) > len(best):
                best, best_source = candidate, source

        if best:
            fresh_channels += 1
            note = f"{len(best)} emisiuni din {best_source}"
        else:
            best = in_window(previous.get(channel["id"], []), now)
            note = f"fara date noi, pastrez {len(best)} emisiuni din ghidul anterior"
        print(f"  {channel['name']}: {note}")

        for p in best:
            item = {"c": channel["id"], "s": p["s"], "e": p["e"], "t": p["t"]}
            if p.get("g"):
                item["g"] = p["g"]
            out_programmes.append(item)

    # "updated" = cand au venit ultima data date noi (0 = niciodata)
    updated = now if fresh_channels else (previous_updated or 0)

    if not out_programmes and previous_updated is None:
        print("Nu exista nicio emisiune si nici un ghid anterior.")

    result = {
        "version": 1,
        "updated": updated,
        "channels": out_channels,
        "programmes": sorted(out_programmes, key=lambda p: (p["s"], p["c"])),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, separators=(",", ":"))

    print(f"Scris {args.out}: {len(out_programmes)} emisiuni, {fresh_channels}/{len(channels)} canale cu date noi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
