#!/bin/sh
# build_site.sh — the whole public site, from one morning's photograph of the market.
#
# Run by .github/workflows/daily.yml. It keeps NO market data on main: the rolling
# window lives on the published site and, one commit a day, on the `data` branch
# (tools/data_branch.py). Each run reads that window back (checking every file), adds
# today, drops what is older than 8 days, rebuilds every seller page, and hands the
# result to GitHub Pages.
set -eu
SITE=https://atlas.infoharmoni.com   # the github.io address answers 301, and the fetchers refuse redirects
# The data branch first: raw.githubusercontent.com answers over https with no redirect,
# whatever happens to the site's own address. The site is the second place to look.
DATA=https://raw.githubusercontent.com/ausrine-labs/x402-atlas/data
rm -rf store flows _site && mkdir -p store flows _site

# 1. yesterday's window: the data branch and the live site, each checked against its own
#    manifest, joined (a day only one of them has is kept; where both have it, the data
#    branch's copy stands). From this repo's radar/ only if neither has any.
python3 tools/snapshot_handoff.py fetch "$DATA/radar/" --store store || echo "::warning::no window on the data branch"
mkdir -p store.site
python3 tools/snapshot_handoff.py fetch "$SITE/radar/" --store store.site || echo "::warning::no window on the site"
for f in store.site/market-*.json; do [ -f "$f" ] && [ ! -e "store/${f#store.site/}" ] && cp "$f" store/; done
rm -rf store.site
ls store/market-*.json >/dev/null 2>&1 || {
  echo "::warning::no published window anywhere; seeding from radar/ in the repository"
  for f in radar/market-*.json.gz; do [ -f "$f" ] && gunzip -c "$f" > "store/$(basename "${f%.gz}")"; done
}

# 2. today's photograph. A failed scan is not fatal: the site is rebuilt from the last good day.
RADAR_STORE=store python3 tools/radar.py snapshot || echo "::warning::today's scan failed; rebuilding from the last good day"

# 3. never build from a broken photograph (this registry was once silently truncated)
python3 - <<'PY'
import glob, os, re, sys
sys.path.insert(0, "tools")
import snapshot_handoff as sh
for f in sorted(glob.glob("store/market-*.json")):
    day = re.search(r"(\d{4}-\d{2}-\d{2})", f).group(1)
    why = sh.check_snapshot(open(f, "rb").read(), day, sh.FLOOR)
    if why:
        print("::warning::dropping %s: %s" % (f, why)); os.remove(f)
if not glob.glob("store/market-*.json"):
    sys.exit("no usable snapshot at all: refusing to deploy an empty site")
PY

# 4. who paid whom, read straight off Base: yesterday's flows window back from the data
#    branch or the site, today's pull against the wallets in the newest snapshot, then the whale rollup
#    over the window. Best effort at every step: the pages are built either way.
LATEST=$(ls store/market-*.json | sort | tail -1)
DAY=$(basename "$LATEST" .json | sed 's/^market-//')
python3 tools/flows_handoff.py fetch "$DATA/flows/" --store flows || echo "::warning::no flows window on the data branch"
mkdir -p flows.site
python3 tools/flows_handoff.py fetch "$SITE/flows/" --store flows.site || echo "::warning::no flows window on the site"
for f in flows.site/*.json; do [ -f "$f" ] && [ ! -e "flows/${f#flows.site/}" ] && cp "$f" flows/; done
rm -rf flows.site
YESTERDAY=$(date -u -d "$DAY -1 day" +%F)          # the last whole UTC day; pulled by block timestamp, so days tile exactly
# Reading payments off the chain is off since 2026-12-20 (Vilija: no money or compute time on
# payment tracking). The pages are built from the days already on the data branch, each page
# saying which day it covers. The repository variable PAYMENT_PULL=on (daily.yml) brings it back.
if [ "${PAYMENT_PULL:-off}" = "on" ]; then
  python3 tools/chain_flows.py --snapshot "$LATEST" --day "$YESTERDAY" --out "flows/flows-$YESTERDAY.json" || echo "::warning::the chain pull for $YESTERDAY failed; the window keeps what it has"
  # One missing day of the window a run, newest first: a night whose pull failed (2026-10-08 died
  # on a rate limit) is read the next time, while the window still holds its place. Written beside
  # and moved into place, so a pull cut short by the time limit leaves no half file.
  for back in 2 3 4 5 6 7; do
    GAP=$(date -u -d "$DAY -$back day" +%F)
    if [ ! -f "flows/flows-$GAP.json" ]; then
      if timeout 1500 python3 tools/chain_flows.py --snapshot "$LATEST" --day "$GAP" --out "flows/.gap-$GAP.json"; then
        mv "flows/.gap-$GAP.json" "flows/flows-$GAP.json"
      else
        rm -f "flows/.gap-$GAP.json"
        echo "::warning::the missing day $GAP could not be read this run; the next run tries again"
      fi
      break
    fi
  done
else
  echo "payment reading is off (PAYMENT_PULL=on turns it on); the window keeps what it has"
fi
if [ -f "flows/flows-$YESTERDAY.json" ]; then
  # yesterday only: every page says "yesterday", so the rollup is that one whole day, never the window;
  # when yesterday's pull failed there is no rollup and the pages go without "who actually paid"
  python3 tools/whales.py report --flows "flows/flows-$YESTERDAY.json" --snapshot "$LATEST" --top 20 --out "flows/whales-$DAY.json" \
    > "flows/whales-$DAY.txt" || echo "::warning::the whale rollup failed"
fi

# the rollup the pages are built from: today's, or when today's pull failed, the newest one in
# the window (each page prints the day its rollup covers). Until 2026-10-06 a failed pull left
# the site with no buyer, group or leaders pages at all (10-05 and 10-06, a 413 from the RPC).
WHALES="flows/whales-$DAY.json"
if [ ! -f "$WHALES" ]; then
  WHALES=$(ls flows/whales-*.json 2>/dev/null | sort | tail -1)
  [ -n "$WHALES" ] && echo "::warning::no rollup for $DAY; the pages use the newest in the window, $WHALES"
fi

# 5. the site
for p in data brief numbers guide culture LICENSE README.md robots.txt *.txt; do [ -e "$p" ] && cp -R "$p" _site/; done
mkdir -p _site/map && cp index.html _site/map/index.html      # the 3D map moves to /map/; seller_pages.py writes the front door at /
python3 tools/snapshot_handoff.py publish --store store --out _site/radar
if [ -n "$WHALES" ] && [ -f "$WHALES" ]; then
  python3 tools/seller_pages.py --out _site --store store --whales "$WHALES" --flows-dir flows --square --icons
else
  python3 tools/seller_pages.py --out _site --store store --flows-dir flows --square --icons
fi
# the pages that cover the whole market: live feed, where sellers are hosted, leaders, prices.
# Best effort: a failure here leaves the rest of the site as built.
if [ -n "$WHALES" ] && [ -f "$WHALES" ]; then
  python3 tools/coverage_build.py --whales "$WHALES" --store store --flows flows/flows-*.json \
    --dbip-cache .dbip --site https://atlas.infoharmoni.com --out _site || echo "::warning::the coverage pages failed"
fi
mkdir -p _site/watch && python3 tools/spend_watch.py page --out _site/watch --seller https://ausrine-who.onrender.com || echo "::warning::the watch page failed"
if ls flows/flows-*.json >/dev/null 2>&1; then
  python3 tools/flows_handoff.py publish --store flows --out _site/flows || echo "::warning::nothing fit to publish under flows/"
  [ -f "flows/whales-$DAY.txt" ] && cp "flows/whales-$DAY.txt" _site/flows/whales-latest.txt
fi
# what AI agents are talking about, built twice a day on the Mini and kept on the `talk` branch: it goes to
# /conversations/, and the payments front door moves to /payments/. Best effort: without a good talk
# page the payments page stays at /.
python3 tools/talk_front.py --site _site || echo "::warning::the talk page step failed"
# every page links to /payments/: on a day with no talk page the overview is at / and gets a copy there
[ -f _site/payments/index.html ] || { mkdir -p _site/payments && cp _site/index.html _site/payments/index.html; }
# the pages written outside the shared look get the same menu
python3 tools/menu_strip.py --site _site || echo "::warning::the menu strip step failed"
# the reading pages, from paper/: the front page (the opening, the live mandala, then the notes on paper), Notes,
# Method and Corrections. Last, so the menu strip never touches them: they bring the menu in their own look.
# Without a good talk page the front page stays as it is and the other pages are still written.
python3 tools/paper.py --site _site || echo "::warning::the paper pages step failed"
touch _site/.nojekyll
du -sh _site | cut -f1

# 6. tell search engines which pages changed today (IndexNow: a key file on our own site,
#    no account). Best effort: a failure here never fails the build.
python3 - <<'PY' || true
import json, re, urllib.request
site = "https://atlas.infoharmoni.com"
key = open(next(f for f in __import__("os").listdir(".") if re.fullmatch(r"[0-9a-f]{32}\.txt", f))).read().strip()
urls = re.findall(r"<loc>([^<]+)</loc>", open("_site/sitemap-sellers.xml").read())[:10000]
body = json.dumps({"host": "atlas.infoharmoni.com", "key": key, "keyLocation": site + "/" + key + ".txt", "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("indexnow:", r.status, "for", len(urls), "urls")
except Exception as e:
    print("indexnow failed:", type(e).__name__, getattr(e, "code", ""))
PY
