#!/usr/bin/env python3
"""Turn data-raw/ws/*.json (from fetch_wetherspoon.py) into site/data/pubs.json.

Keeps what the game needs: name, coordinates, address (revealed after the
guess), up to 4 photos and the pint price of every draught on the bar.
"""
import glob
import json
import os
import statistics
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data-raw", "ws")
OUT = os.path.join(ROOT, "site", "data", "pubs.json")
IMG_BASE = "https://www.jdwetherspoon.com/wp-content/uploads/"


def norm(s):
    return " ".join((s or "").replace("’", "'").replace("‘", "'").replace("–", "-").split())


def main():
    pubs, fetched = [], []
    for path in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        with open(path) as f:
            r = json.load(f)
        if r.get("lat") is None or r.get("lng") is None or not r.get("draught"):
            continue
        if not (49.8 < r["lat"] < 61 and -8.8 < r["lng"] < 2):  # bad coordinates
            print("  skipping (coords outside UK):", r.get("name"), r["lat"], r["lng"])
            continue
        pints = {}
        for d in r["draught"]:
            name = norm(d["name"])
            if name and d.get("pint") and 0.5 < d["pint"] < 20 and name not in pints:
                pints[name] = round(d["pint"], 2)
        if not pints:
            continue
        imgs = []
        for u in r.get("images") or []:
            if u.startswith(IMG_BASE) and len(imgs) < 4:
                imgs.append(u[len(IMG_BASE):])
        a = r.get("address") or {}
        pubs.append({
            "id": r["ref"],
            "name": norm(r["name"]),
            "lat": round(r["lat"], 5),
            "lng": round(r["lng"], 5),
            "street": norm(a.get("line1")),
            "area": norm(a.get("line2")) if norm(a.get("line2")) not in (norm(a.get("town")), "") else "",
            "town": norm(a.get("town")),
            "county": norm(a.get("county")),
            "postcode": norm(a.get("postcode")),
            "nation": r.get("country"),
            "hotel": r.get("type") == "pub_hotel",
            "img": imgs,
            "pints": pints,
        })
        fetched.append(r["fetchedAt"][:10])

    pubs.sort(key=lambda p: p["id"])
    data = {
        "source": "J D Wetherspoon app (live menu prices)",
        "fetched": max(fetched) if fetched else None,
        "fetchedFrom": min(fetched) if fetched else None,
        "imgBase": IMG_BASE,
        "pubs": pubs,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

    print(f"{len(pubs)} pubs -> {OUT} ({os.path.getsize(OUT) // 1024} KB)")
    print("nations:", dict(Counter(p["nation"] for p in pubs)))
    avail = Counter(b for p in pubs for b in p["pints"])
    print("most widely poured (pubs, min/median/max):")
    for b, n in avail.most_common(25):
        ps = [p["pints"][b] for p in pubs if b in p["pints"]]
        print(f"  {n:4d}  {b:32s} £{min(ps):.2f} / £{statistics.median(ps):.2f} / £{max(ps):.2f}")


if __name__ == "__main__":
    main()
