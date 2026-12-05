# 🍺 Pint Point

**Find the pub. Price the pint.** A UK pub geography game: you get 10 real pubs, one at a time. For each one, drop a pin on the map where you think it is, then use the slider to guess what a pint costs there.

▶ **Play:** https://alexhogarth.github.io/katrina-atlas/pint-point/

## How it plays

- **10 rounds.** Each round shows the pub's name and photos, with a pun for every round. The address stays hidden until you lock in.
- **Price only:** an alternative game type. You're shown the pub's name, photos and address, and the map shows where it is. You only guess the price, so it's 10,000 points max, with separate personal bests. Works with any pint choice and with a locked region.
- **Location:** up to 1,000 points, using `1000 · e^(−km/180)`. That's about 570 points at 100 km and 330 at 200 km.
- **Price:** up to 1,000 points, using `1000 · e^(−£off/0.60)`. That's about 850 points if you're 10p out, 435 at 50p and 190 at £1.
- **Hint:** reveals the county and nation, but halves that round's location points.
- **🔒 Lock region:** draw a loop on the map (mouse or finger; two fingers or *Move map* to pan) and all 10 pubs come from inside it. You need at least 10 eligible pubs. Location scoring scales with the area's size (`scale = clamp(diagonal/4, 2 km, 180 km)`). The area is stored in the link, so challenges replay the same area.
- **Modes:** *Mixed bag* asks about a different well-known draught every round. *Guinness*, *Carling* and *Stella Artois* use the same pint every round. *No photos* is hard mode: you only get the pub's name.
- **Today's crawl:** everyone gets the same 10 pubs that day.
- **Challenge a mate:** shares a link with the same seed, so your friend plays the same pubs and sees your score to beat.
- Personal bests are saved in the browser (`localStorage`).

## Where the data comes from

Every pub is one of the 791 UK **J D Wetherspoon** pubs that serve draught, and every price is the pub's own current price. The prices come from the Wetherspoon order-and-pay app's API, which is the same data the app shows when you order at the table. That's the best per-pub source of real pint prices in the UK:

- It's set by the pubs themselves, not crowdsourced or estimated.
- It covers all four nations.
- Prices genuinely vary by pub. For example, a pint of Carling costs £2.99 in Sheffield and £4.99 at Euston.

Other sources considered:

- **[Guinndex](https://guinndex.ai):** only covers Ireland. Its UK version is a third-party database with no reuse licence.
- **Crowdsourced apps:** these have sparse coverage and no open data.
- **ONS / CGA averages:** these are regional, not per pub.

The location, address and photos (hotlinked from jdwetherspoon.com) come from the same app data. Each pub keeps the pint price of every draught on its main drinks menu.

Fan-made and not affiliated with J D Wetherspoon. Map tiles © OpenStreetMap contributors.

## Layout

```
site/                 the static game (served as a page of Katrina's Atlas)
  index.html  style.css  app.js
  data/pubs.json      built by tools/build_data.py
  vendor/leaflet/     Leaflet 1.9.4 (BSD-2)
tools/
  fetch_wetherspoon.py  polite (~1 req/s), resumable fetch into data-raw/ws/
  build_data.py         data-raw/ws/*.json -> site/data/pubs.json (+ coverage stats)
  publish_to_atlas.sh   copy site/ into Katrina's Atlas (wwwroot/pint-point/) and commit; --push to deploy
  og.html               source of site/og.png (link preview card)
```

## Refreshing prices

```bash
python3 tools/fetch_wetherspoon.py --refresh   # ~70 min for ~800 pubs
python3 tools/build_data.py
git add site/data/pubs.json && git commit -m "Refresh pint prices"
tools/publish_to_atlas.sh --push
```

## Running locally

```bash
cd site && python3 -m http.server 8000   # then open http://localhost:8000
```
