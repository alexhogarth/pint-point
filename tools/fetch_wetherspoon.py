#!/usr/bin/env python3
"""Fetch live pint prices for every open UK Wetherspoon pub.

Source: the JD Wetherspoon order-and-pay app API (the same data the app shows
at the bar). Per pub we keep name, address, coordinates, photos and the
pint price of every draught beer/stout/cider on the main drinks menu.

Resumable: one JSON file per pub in data-raw/ws/<venueRef>.json; pubs that
already have a file are skipped. Polite: ~1 request/second, gzip.

Usage: python3 tools/fetch_wetherspoon.py [--limit N] [--refresh]
  --refresh  re-fetch pubs that already have a file (to update prices)
"""
import gzip
import json
import os
import random
import sys
import time
import urllib.request
from datetime import datetime, timezone

API = "https://ca.jdw-apps.net/api/v0.1"
# Static public token baked into the Wetherspoon app.
TOKEN = "1|SFS9MMnn5deflq0BMcUTSijwSMBB4mc7NSG2rOhqb2765466"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
UK_COUNTRIES = {"England", "Scotland", "Wales", "Northern Ireland"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data-raw", "ws")


def get(path, tries=4):
    for attempt in range(tries):
        time.sleep(random.uniform(0.8, 1.3))
        req = urllib.request.Request(API + path, headers={
            "Authorization": "Bearer " + TOKEN,
            "User-Agent": UA,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        })
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body)
        except Exception as e:  # network blip / 5xx / 429: back off and retry
            wait = 5 * (attempt + 1) ** 2
            print(f"  ! {path}: {e} (retry in {wait}s)", flush=True)
            time.sleep(wait)
    raise RuntimeError("giving up on " + path)


def pint_price(item):
    for opt in (item.get("options", {}).get("portion", {}).get("options") or []):
        if (opt.get("label") or "").strip().lower() == "pint":
            v = opt.get("value", {}).get("price", {}).get("value")
            if v:
                return float(v)
    return None


def draughts(menu):
    """Every draught product sold by the pint on the drinks menu."""
    out, seen = [], set()
    for cat in menu.get("data", {}).get("categories", []):
        cname = (cat.get("name") or "").strip()
        if "draught" not in cname.lower() and "real ale" not in cname.lower():
            continue
        for grp in cat.get("itemGroups", []):
            gname = (grp.get("name") or "").strip()
            if gname.lower() in ("bottled cider", "craft cans", "coming soon"):
                continue
            for it in grp.get("items", []):
                if it.get("itemType") != "product" or it.get("id") in seen:
                    continue
                price = pint_price(it)
                if price is None:
                    continue
                seen.add(it.get("id"))
                out.append({
                    "name": (it.get("name") or "").strip(),
                    "category": cname,
                    "group": gname,
                    "pint": price,
                    "outOfStock": bool(it.get("isOutOfStock")),
                })
    return out


def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    os.makedirs(OUT, exist_ok=True)
    venues = get("/venues")["data"]
    venues = [v for v in venues
              if v.get("status") == "open" and not v.get("isClosed")
              and (v.get("address") or {}).get("country", {}).get("name") in UK_COUNTRIES]
    print(f"{len(venues)} open UK venues", flush=True)
    done = 0
    for i, v in enumerate(venues):
        ref = v["venueRef"]
        path = os.path.join(OUT, f"{ref}.json")
        if os.path.exists(path) and "--refresh" not in sys.argv:
            continue
        if limit is not None and done >= limit:
            break
        try:
            det = get(f"/{v['franchise']}/venues/{ref}")["data"]
            areas = det.get("salesAreas") or []
            prices = []
            menu_name = None
            if areas:
                menus = get(f"/{v['franchise']}/venues/{ref}/sales-areas/{areas[0]['id']}/menus")["data"]
                drinks = next((m for m in menus if (m.get("name") or "").strip().lower() == "drinks"), None)
                if drinks:
                    menu_name = drinks["name"]
                    menu = get(f"/{v['franchise']}/venues/{ref}/sales-areas/{areas[0]['id']}/menus/{drinks['id']}")
                    prices = draughts(menu)
            addr = det.get("address") or v.get("address") or {}
            rec = {
                "source": "wetherspoon-app",
                "ref": ref,
                "name": det.get("name") or v.get("name"),
                "type": det.get("type"),
                "address": {k: addr.get(k) for k in ("line1", "line2", "line3", "town", "county", "postcode")},
                "country": addr.get("country", {}).get("name"),
                "lat": addr.get("location", {}).get("latitude"),
                "lng": addr.get("location", {}).get("longitude"),
                "images": det.get("displayImages") or [],
                "facilities": det.get("facilities") or [],
                "menu": menu_name,
                "draught": prices,
                "fetchedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            with open(path + ".tmp", "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            os.replace(path + ".tmp", path)
            done += 1
            print(f"[{i + 1}/{len(venues)}] {rec['name']} ({addr.get('town')}): {len(prices)} draughts", flush=True)
        except Exception as e:
            print(f"[{i + 1}/{len(venues)}] FAILED {ref} {v.get('name')}: {e}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
