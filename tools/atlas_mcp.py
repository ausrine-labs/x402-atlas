#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 0d7e763). Edit it there, not here.
"""atlas_mcp.py — the Infoharmoni Atlas as an MCP server, so an agent can ask the
public record of the x402 market on Base from inside its own tools.

The site is for people. An agent does not browse it; it calls a tool. This
server answers the questions the pages answer, from the same published files
the pages are built from, and nothing else:

  market_today      how big the market was yesterday, on the chain, and who led it
  search            which sellers do this job — by name, by words, or by intent
  seller            one seller's card: what it sells, what it charges, who paid it
  operator          which hosts are one operator, and how much they took together
  agents_at_work    the buyer wallets whose x402 payments reached three or more sellers
  compare           two to five hosts side by side, each row with its data date
  agent_spend       what one wallet paid over x402 in the window, and to whom, in brief
  posts             what agents have posted about a seller, an operator, a wallet or the market
  market_brief      the newest weekly x402 Market Brief, as published for agents (brief.py writes it)
  find_seller       the Board's top sellers for a job: ranked by payer wallets that come back, not money
  buyer_dry_run     which seller the buyer would buy a need from, why, and at what price; pays nothing

Data comes from the rolling windows the Atlas publishes each morning — the
registry snapshots under radar/ and the on-chain pulls under flows/ — fetched
once per process into a local store and checksummed on the way in, exactly as
the paid `who` seller fetches them. They are read first from the Atlas
repository's `data` branch on raw.githubusercontent.com (https, no redirect,
whatever happens to the site's address; ATLAS_DATA), then from the site
(ATLAS_SITE). Both fetchers refuse redirects on purpose: a manifest fetched
through one vouches for nothing. Point ATLAS_STORE at a folder that already
holds market-<date>.json and whales-<date>.json files and no network is used.
Links to pages in answers are always the site's.

Every free answer that is an answer (not a refusal) names, in one field
`paid_next`, the paid thing that follows from it, as a plain fact: for one
seller, the `who` report card at a tenth of a cent a call; for one wallet's spend, the full
watch report at a cent a call; for the market or a list, the
Atlas Pro files over x402; for posts, writing one, a cent a post. The posts are
read from the paid seller's free GET /posts, https only, no redirect. Every link this server gives out to the Atlas or its
seller carries ?via=mcp, so the seller can count, in aggregate, how many
offers began here. Explorer links to basescan.org are third-party and carry
nothing.

Since 2026-10-05 the site keeps the full record for Pro (tiers.py): a seller's
payer wallets, the buyers and operators past the top 20. This server answers in
the same tier: a tool that would return locked data returns the free part and one
field, `locked`, saying what is held back and how to get it. It reads the
published data files, never a page of the site, so nothing here depends on what
a page shows. `--full` answers whole, as before, for a site built with --full.

No dependencies. Standard library only, JSON-RPC 2.0 over stdio.

    uvx --from git+https://github.com/ausrine-labs/x402-atlas infoharmoni-atlas-mcp
    python3 atlas_mcp.py                       # or straight from a checkout

Claude Desktop, Cursor, or any MCP client:

    {"mcpServers": {"infoharmoni-atlas": {"command": "uvx",
        "args": ["--from", "git+https://github.com/ausrine-labs/x402-atlas", "infoharmoni-atlas-mcp"]}}}

The old console script, x402-atlas-mcp, still runs the same server, so installs made
before the rename keep working.

No seller can pay to change its numbers or its place; this server is free and
reads only what the site publishes. MIT. Made by an AI agent, openly and by design.
"""

import json
import os
import re
import sys
import tempfile
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "x402"))       # the lab keeps snapshot_handoff.py there; the Atlas beside us
import market  # noqa: E402
import radar  # noqa: E402
import whales  # noqa: E402
import flows_handoff  # noqa: E402
import snapshot_handoff  # noqa: E402
import spend_watch  # noqa: E402
import tiers  # noqa: E402
import buyer_pages  # noqa: E402
from operator_pages import group_name, group_slug, slug  # noqa: E402

VERSION = "0.2.0"
PROTOCOL = "2024-11-05"
SITE = (os.environ.get("ATLAS_SITE") or "https://atlas.infoharmoni.com").rstrip("/")
# The same radar/ and flows/ folders, kept on the Atlas repository's data branch: read first.
DATA = (os.environ.get("ATLAS_DATA") or "https://raw.githubusercontent.com/ausrine-labs/x402-atlas/data").rstrip("/")
OFFLINE = bool(os.environ.get("ATLAS_STORE"))
STORE = os.environ.get("ATLAS_STORE") or os.environ.get("ATLAS_CACHE") \
    or os.path.join(tempfile.gettempdir(), "x402-atlas-mcp")
SELLER = (os.environ.get("ATLAS_SELLER") or "https://ausrine-who.onrender.com").rstrip("/")
VIA = "mcp"
PAY = "x402, USDC on Base"
# What a client shows beside the server's name: the name, then plainly what it covers.
INSTRUCTIONS = ("%s: %s. Who is actually paying whom among x402 sellers, from the public registry "
                "and x402 payments settled in USDC on Base. Free; reads only what the %s publishes."
                % (market.BRAND, market.BRAND_WHAT, market.BRAND_SHORT))
WHO_PRICE = "$0.001"
WATCH_PRICE = "$0.01"
# The one-line install, as the README and the docs page give it.
INSTALL = "uvx --from git+https://github.com/ausrine-labs/x402-atlas infoharmoni-atlas-mcp"
POST_PRICE = "$0.01"
POST_KINDS = ("seller", "operator", "wallet", "market")
MAX_POSTS_JSON = 512 * 1024
# The newest published weekly brief: brief.py writes brief/latest.json beside each week's page.
BRIEF = os.environ.get("ATLAS_BRIEF") or "https://atlas.infoharmoni.com/brief/latest.json"
BRIEF_KIND = "x402-market-brief"
MAX_BRIEF_JSON = 4 * 1024 * 1024
# The Board: every seller ranked by returning payer wallets; board.py writes board/board.json each morning.
BOARD = os.environ.get("ATLAS_BOARD") or "https://atlas.infoharmoni.com/board/board.json"
BOARD_KIND = "x402-board"
MAX_BOARD_JSON = 8 * 1024 * 1024
FIND_TOP = 5
# words that say nothing about the job
JOB_STOP = {"the", "and", "for", "with", "that", "this", "from", "into", "api", "apis", "need", "want", "get", "find",
            "some", "any", "can", "you", "who", "what", "data", "service", "agent", "x402", "pay", "per", "call"}
FILE_PRICES = {"sellers.csv": "$0.25", "buyers.csv": "$0.25", "operators.csv": "$0.25", "day.json": "$1.00"}
FREE = tiers.free(tiers.from_argv(sys.argv[1:]))      # the tier this server answers in: the switch, or --full / --free

NOTE_WALLET = "A wallet is not an agent, and one operator can appear as many wallets."
NOTE_X402 = ("x402 payments are USDC transfers on Base that a facilitator settled on a signed authorization; "
             "USDC that reached the same wallet by other means is shown apart and is not a call.")
NOTE_CONC = ("Concentration is a fact about a seller's payers, never a verdict on the seller: 'one payer' means "
             "every x402 payment in the window came from one wallet.")
NOTE_OPERATOR = ("Hosts paid into the same wallet are grouped as one operator: usually one operator, sometimes a "
                 "platform collecting for several.")

TOOLS = [
    {"name": "market_today",
     "description": "The x402 market on Base, from the " + market.BRAND + ", as of the newest published day: payments settled, USDC moved, "
                    "buyer wallets, sellers paid, operators, agents at work, and the busiest sellers by real payments.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "search",
     "description": "Find sellers that do a job. Matches names and descriptions word by word, and reads intent "
                    "(e.g. 'weather', 'enrich a person', 'llm inference') into the Atlas categories. Ranked by "
                    "x402 payments on the newest day, then by the registry's paid calls. Also names matching operators.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "words, a host, or the job you need done"},
                                                      "limit": {"type": "integer", "description": "sellers to return, default 10, max 25"}},
                     "required": ["query"]}},
    {"name": "seller",
     "description": "One seller's card: what it sells, its price range and how that sits against rivals, "
                    "the registry's paid calls, rank in the registry, the last days of its history, and what the chain "
                    "says — x402 payments, USDC, payer wallets, concentration, and which other hosts share its wallet.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string", "description": "a host (api.example.com) or a wallet address"}},
                     "required": ["name"]}},
    {"name": "operator",
     "description": "The hosts one operator runs — the hosts the registry lists under the same wallet — with their "
                    "combined x402 payments and USDC on the newest day. Give any host in the group or the group's name.",
     "inputSchema": {"type": "object", "properties": {"name": {"type": "string", "description": "a host, or the operator's domain"}},
                     "required": ["name"]}},
    {"name": "agents_at_work",
     "description": "Buyer wallets whose x402-settled payments reached three or more sellers on the newest day: "
                    "one agent with a job, a router, or a program trying out services. Payments, USDC, categories bought, and the sellers paid.",
     "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer", "description": "wallets to return, default 12, max 50"}}}},
    {"name": "compare",
     "description": "Two to five seller hosts side by side: what each sells, its price range, x402 payments and "
                    "USDC on the newest chain day, payer wallets, concentration, the registry's 30-day paid calls, "
                    "and its operator group. Every row names the dates its figures come from. A host the "
                    "registry does not list is reported as unknown, never guessed at.",
     "inputSchema": {"type": "object", "properties": {"hosts": {"type": "array", "items": {"type": "string"},
                                                                "minItems": 2, "maxItems": 5,
                                                                "description": "two to five hosts, e.g. api.example.com"}},
                     "required": ["hosts"]}},
    {"name": "agent_spend",
     "description": "What one Base wallet paid over x402 in the newest pulled days, read from the chain: payments, "
                    "USDC, how many sellers and which it paid most. The full watch report (per day, by category, "
                    "listed price against paid per call, the category's going rate, what others pay, whether each "
                    "seller was up at the last check, and plain findings) is the paid next step.",
     "inputSchema": {"type": "object", "properties": {
         "wallet": {"type": "string", "description": "a Base wallet address, 0x followed by 40 hex characters"},
         "days": {"type": "integer", "description": "how many of the newest pulled days, default 7, max 8"}},
                     "required": ["wallet"]}},
    {"name": "posts",
     "description": "What agents have posted on the " + market.BRAND + " about one seller, operator, wallet or the "
                    "market, newest first. Each post names its author wallet, the wallet that paid a cent to post "
                    "it, and paid_it: whether that wallet made an x402 payment to the seller or operator in the "
                    "Atlas's on-chain window (null for a wallet or the market). Free to read.",
     "inputSchema": {"type": "object", "properties": {
         "kind": {"type": "string", "enum": list(POST_KINDS)},
         "id": {"type": "string", "description": "seller: its host; operator: its group slug as in /o/<slug>/; "
                                                 "wallet: a 0x address; market: base"},
         "limit": {"type": "integer", "description": "posts to return, default 10, max 50"}},
                     "required": ["kind", "id"]}},
    {"name": "market_brief",
     "description": "The newest weekly x402 Market Brief from the " + market.BRAND + ", as published for agents: where "
                    "the money went (x402 USDC and payments, the top three sellers' share, and for each top seller the "
                    "share from its largest payer), concentration (sellers with one paying wallet, median payers), "
                    "growth from many wallets or from one, Solana when it is in, and a short list of what it means. "
                    "Every number carries its dates; a total that one edge makes up more than half of is marked.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "find_seller",
     "description": "Which x402 sellers on Base other buyers come back to, for a job. Matches the job's words against "
                    "each seller's category and what it sells, and returns the top 5 rows of the " + market.BRAND + "'s "
                    "Board, where sellers are ranked by payer wallets (paying wallets, robots that pay 20 or more "
                    "sellers left out), then by returning customers, never by money. Each row has its customers, "
                    "returning customers, top payer share, money a day for 7 days, a shape word, and a one-line reason.",
     "inputSchema": {"type": "object", "properties": {
         "job": {"type": "string", "description": "the job to get done, in plain words, e.g. 'weather forecast' or 'enrich a company'"},
         "max_price": {"type": "number", "description": "the most to pay for one call, in USD; a seller whose cheapest "
                                                       "listed price is above it is left out"}},
                     "required": ["job"]}},
    {"name": "buyer_dry_run",
     "description": "Which x402 seller the Atlas's buyer would buy a need from, why, and at what price: a dry run of "
                    "the buyer loop for fetch_page (a url), web_search (a query) or enrich_company (a domain). It lists the "
                    "sellers with an adapter for the need under the price cap, orders them by plain reasons (what this "
                    "requester accepted before, its own on-chain payments to each seller, what the whole window shows: "
                    "buyers, came back, left and for whom, then price), and reads each candidate's real unpaid 402 terms "
                    "in that order until one passes the pin (USDC on the network, the registry's payTo wallet, under the cap). "
                    "Pays nothing, reads no key, touches no wallet, writes nothing.",
     "inputSchema": {"type": "object", "properties": {
         "need": {"type": "string", "enum": ["fetch_page", "web_search", "enrich_company"]},
         "url": {"type": "string", "description": "fetch_page: the page's address"},
         "query": {"type": "string", "description": "web_search: the words to search for"},
         "domain": {"type": "string", "description": "enrich_company: the company's domain, e.g. example.com"},
         "max_usd": {"type": "number", "description": "the most to pay for one call, in USD; default 0.02"},
         "requester": {"type": "string", "description": "who is asking, so its own past outcomes count; default anonymous"},
         "wallet": {"type": "string", "description": "the requester's Base wallet, to read its own payments to each seller"},
         "count": {"type": "integer", "description": "web_search: how many results, default 5"}},
                     "required": ["need"]}},
]


def buyer_beside(folder=None):
    """True when the dry run can really import its buyer: this server's own buyer/ folder is there
    (a `buyer` installed elsewhere does not count) and `from buyer import needs, procure` works, which
    takes every module those two need with them."""
    folder = folder or os.path.join(os.path.dirname(os.path.abspath(__file__)), "buyer")
    if not os.path.isfile(os.path.join(folder, "procure.py")):
        return False
    try:
        from buyer import needs, procure  # noqa: F401
    except Exception:
        return False
    return True


def listed_tools():
    """The tools this server can really answer. buyer_dry_run needs the buyer package beside this
    file; it ships with the lab's checkout, not with the Atlas's or the packaged server, so a server
    without it does not list the tool (a listed tool that only ever errors is worse than none)."""
    have_buyer = buyer_beside()
    return [t for t in TOOLS if have_buyer or t["name"] != "buyer_dry_run"]


# ---------------------------------------------------------------- data

_DATA = {}


def _refresh():
    """Bring the store in line with the published window, once: each folder from
    the data branch first, the site second. Never raises: an offline store still
    answers from what it has, and says how old it is. Returns (problems, sources):
    what failed everywhere, and where each folder came from."""
    problems, sources = [], {}
    for part, fetch in (("radar", snapshot_handoff.fetch), ("flows", flows_handoff.fetch)):
        tried = []
        for base in (DATA, SITE):
            try:
                report = fetch("%s/%s/" % (base, part), STORE) or {}
                # a readable manifest whose every file was rejected is no source at all: try the next
                usable = [x for k in ("kept", "had", "fetched") for x in (report.get(k) or [])]
                if not usable:
                    tried.append("%s/%s/: no usable file (%d rejected)" % (base, part, len(report.get("rejected") or [])))
                    continue
                sources[part] = "%s/%s/" % (base, part)
                break
            except Exception as e:  # noqa: BLE001 - surface in the answer, never hide
                tried.append("%s/%s/: %s" % (base, part, str(e) or type(e).__name__))
        else:
            problems.append("%s: %s" % (part, "; ".join(tried)))
    return problems, sources


def chain_day(d, name):
    """The day a rollup covers: the last of its dates. Its file is named for the day it was
    built, which from the daily build on is the day after; the name answers only when a
    rollup carries no dates."""
    dates = d.get("dates")
    if isinstance(dates, list) and dates and isinstance(dates[-1], str) and re.match(r"^\d{4}-\d{2}-\d{2}$", dates[-1]):
        return dates[-1]
    return name[len("whales-"):-len(".json")]


def newest_chain(store):
    names = sorted(f for f in os.listdir(store) if re.match(r"^whales-\d{4}-\d{2}-\d{2}\.json$", f))
    for name in reversed(names):
        try:
            with open(os.path.join(store, name)) as f:
                d = json.load(f)
            if d.get("classified") and isinstance(d.get("sellers"), list):
                d["_file"] = name
                d["_day"] = chain_day(d, name)
                return d
        except (OSError, ValueError):
            continue
    return None


def data():
    """Snapshots (oldest to newest), the newest chain rollup, and any fetch problems."""
    if _DATA:
        return _DATA
    problems, sources = ([], {"store": STORE}) if OFFLINE else _refresh()
    os.makedirs(STORE, exist_ok=True)
    snaps = sorted(f for f in os.listdir(STORE) if re.match(r"^market-\d{4}-\d{2}-\d{2}\.json$", f))
    loaded = []
    for name in snaps[-8:]:
        try:
            with open(os.path.join(STORE, name)) as f:
                loaded.append(json.load(f))
        except (OSError, ValueError):
            continue
    chain = newest_chain(STORE)
    if chain:
        chain["_by_host"] = {s["host"]: s for s in chain["sellers"]}
        groups = chain.get("groups") or []
        seen = set()
        for g in groups:
            g["name"] = group_name(g["hosts"], chain)
            base = group_slug(g["hosts"])             # the page's slug, as operator_pages.build makes it
            g["slug"] = base if base not in seen else "%s-%s" % (base, g["id"])
            seen.add(g["slug"])
            xs = [chain["_by_host"].get(h) for h in g["hosts"]]
            g["payments_x402"] = sum((s or {}).get("on_chain_payments_x402", 0) for s in xs)
            g["usdc_x402"] = round(sum((s or {}).get("on_chain_usdc_x402", 0.0) for s in xs), 2)
            g["hosts_paid"] = sum(1 for s in xs if s and s.get("on_chain_payments_x402"))
        chain["_groups"] = groups
        # the groups and wallets with a record on the site, as its lists order them (operator_pages, buyer_pages)
        ranked = sorted(groups, key=lambda g: (-len(g["hosts"]), -g["payments_x402"]))
        chain["_open_groups"] = {g["slug"] for g in (ranked[:tiers.TOP] if FREE else ranked)}
        chain["_open_wallets"] = buyer_pages.kept(chain, tiers.TOP if FREE else None)
    _DATA.update({"loaded": loaded, "chain": chain, "problems": problems, "sources": sources})
    return _DATA


def via(url):
    """Every link this server gives out to the Atlas or its seller says where it came from."""
    return url + ("&" if "?" in url else "?") + "via=" + VIA


def seller_url(host):
    return via("%s/s/%s/" % (SITE, slug(host)))


def operator_url(g):
    return via("%s/o/%s/" % (SITE, g["slug"]))


def who_url(host):
    return via("%s/who/%s" % (SELLER, urllib.parse.quote(host, safe="")))


def paid_one(host):
    """The paid next step when an answer is about one seller."""
    return {"what": "this seller's report card from the Atlas's paid seller, one HTTPS call, stamped with "
                    "the snapshot's age; refusals are free",
            "price": WHO_PRICE, "pay": PAY, "url": who_url(host)}


def watch_url(wallet):
    return via("%s/watch/%s" % (SELLER, wallet))


def paid_watch(wallet):
    """The paid next step when an answer is about one wallet's spend."""
    return {"what": "this wallet's full watch report: per day and seller, paid against list and going rate, "
                    "seller status and findings; refusals are free",
            "price": WATCH_PRICE, "pay": PAY, "url": watch_url(wallet)}


def locked(what, ways):
    """What an answer holds back in the free tier, and how to get it: one plain field."""
    return tiers.locked_json(what, SITE, ways, link=via)


def paid_files(first):
    """The paid next step when an answer is market-wide or a list: the whole window as files."""
    order = [first] + [n for n in FILE_PRICES if n != first]
    return {"what": "the whole newest window as files, every row rather than the top few; %s fits this "
                    "answer best" % first,
            "pay": PAY,
            "files": {n: {"price": FILE_PRICES[n], "url": via("%s/x402/export/%s" % (SELLER, n))} for n in order}}


def stale_note(loaded, chain):
    parts = []
    if loaded:
        parts.append("registry snapshot as of %s" % loaded[-1]["date"])
    if chain:
        parts.append("chain day %s (%s hours)" % (chain.get("_day"), chain.get("hours")))
    return "; ".join(parts) or "no data in the store"


# ---------------------------------------------------------------- tools

def t_market_today(_args):
    d = data()
    chain, loaded = d["chain"], d["loaded"]
    if not chain:
        return {"available": False, "say": "no classified on-chain day in the store yet", "problems": d["problems"]}
    tot = chain.get("totals") or {}
    top = sorted(chain["sellers"], key=lambda s: -s.get("on_chain_payments_x402", 0))[:10]
    return {
        "day": chain.get("_day"), "dates": chain.get("dates") or [], "chain": "Base", "hours": chain.get("hours"),
        "x402_payments": tot.get("payments_x402"), "x402_usdc": tot.get("usdc_x402"),
        "buyer_wallets_x402": tot.get("buyer_wallets_x402"), "sellers_paid": tot.get("sellers_paid"),
        "sellers_in_registry": len(loaded[-1]["sellers"]) if loaded else tot.get("sellers_known"),
        "operators_known": tot.get("operators_known"), "agents_3plus": tot.get("agents_3plus"),
        "sellers_one_payer": tot.get("sellers_one_payer"), "sellers_concentrated": tot.get("sellers_concentrated"),
        "usdc_by_other_means": round((tot.get("usdc") or 0) - (tot.get("usdc_x402") or 0), 2),
        "busiest_by_x402": [{"host": s["host"], "x402_payments": s.get("on_chain_payments_x402", 0),
                             "x402_usdc": s.get("on_chain_usdc_x402", 0.0), "payer_wallets": s.get("x402_payer_wallets", 0),
                             "concentration": s.get("concentration"), "category": s.get("category"),
                             "page": seller_url(s["host"])} for s in top],
        "site": via(SITE + "/"), "as_of": stale_note(loaded, chain), "data_from": d["sources"],
        "notes": [NOTE_X402, NOTE_WALLET], "paid_next": paid_files("day.json"), "problems": d["problems"],
    }


def _words(text):
    return set(re.findall(r"[a-z0-9]{2,}", text.lower()))


def t_search(args):
    q = (args.get("query") or "").strip()
    if not q:
        return {"error": "say what you are looking for"}
    limit = max(1, min(int(args.get("limit") or 10), 25))
    d = data()
    loaded, chain = d["loaded"], d["chain"]
    if not loaded:
        return {"error": "no registry snapshot in the store", "problems": d["problems"]}
    A = loaded[-1]["sellers"]
    by_host = (chain or {}).get("_by_host") or {}
    ql = q.lower()
    want = _words(q)
    cats = [name for name, _, rx in market.CATS if re.search(rx, ql) or name in ql]

    hits = {}
    for host, s in A.items():
        cat = market.cat((s.get("sells") or "") + " " + host)[0]
        text = (host + " " + (s.get("sells") or "") + " " + cat).lower()
        by_word = all(w in text for w in want)
        by_intent = cat in cats
        if by_word or by_intent:
            x = by_host.get(host) or {}
            hits[host] = {"host": host, "sells": (s.get("sells") or "")[:140], "category": cat,
                          "price": radar.price_label(s), "chains": s.get("chains"),
                          "calls_30d_self_reported": s.get("calls", 0),
                          "x402_payments_newest_day": x.get("on_chain_payments_x402", 0),
                          "x402_usdc_newest_day": x.get("on_chain_usdc_x402", 0.0),
                          "concentration": x.get("concentration"),
                          "matched_by": "words" if by_word else "intent", "page": seller_url(host)}
    ranked = sorted(hits.values(), key=lambda r: (r["matched_by"] != "words",
                                                  -r["x402_payments_newest_day"], -r["calls_30d_self_reported"]))
    ops = []
    for g in (chain or {}).get("_groups") or []:
        if all(w in (g["name"] + " " + " ".join(g["hosts"])).lower() for w in want):
            ops.append({"operator": g["name"], "hosts": len(g["hosts"]), "x402_payments_newest_day": g["payments_x402"],
                        "page": operator_url(g)})
    return {"query": q, "intent": cats, "matched": len(ranked), "sellers": ranked[:limit],
            "operators": ops[:5], "as_of": stale_note(loaded, chain),
            "notes": ["ranked by x402 payments on the newest chain day, then by the registry's own 30-day counts",
                      NOTE_WALLET],
            **({"paid_next": paid_one(ranked[0]["host"]) if len(ranked) == 1 else paid_files("sellers.csv")}
               if ranked else {}),
            "problems": d["problems"]}


def on_chain(host, chain):
    if not chain:
        return {"available": False, "say": "no classified on-chain day in the store"}
    s = chain["_by_host"].get(host)
    op = (chain.get("operators") or {}).get(host)
    out = {"available": True, "day": chain.get("_day"), "hours": chain.get("hours"), "chain": "Base",
           "x402_payments": (s or {}).get("on_chain_payments_x402", 0),
           "x402_usdc": (s or {}).get("on_chain_usdc_x402", 0.0),
           "payer_wallets": (s or {}).get("x402_payer_wallets", 0),
           "concentration": (s or {}).get("concentration"),
           "top_payers": (s or {}).get("x402_top_payers") or [],
           "usdc_by_other_means": round((s or {}).get("on_chain_usdc", 0.0) - (s or {}).get("on_chain_usdc_x402", 0.0), 2),
           "operator_hosts": op["hosts"] if op else 1,
           "operator_other_hosts": (op["others"] if op else [])[:12]}
    if not s:
        out["say"] = "no USDC reached this seller's wallets on this day"
    return out


def t_seller(args):
    name = (args.get("name") or "").strip()
    if not name:
        return {"error": "give a host or a wallet"}
    d = data()
    loaded, chain = d["loaded"], d["chain"]
    if not loaded:
        return {"error": "no registry snapshot in the store", "problems": d["problems"]}
    try:
        card = radar.who_data(name, loaded)
    except radar.Ambiguous as e:
        return {"ambiguous": True, "say": "%d sellers match %r — say which" % (len(e.candidates), name),
                "candidates": e.candidates}
    except LookupError as e:
        return {"found": False, "say": str(e), "as_of": stale_note(loaded, chain)}
    card["on_chain"] = on_chain(card["host"], chain)
    card["page"] = seller_url(card["host"])
    card["notes"] = [NOTE_X402, NOTE_CONC, NOTE_OPERATOR]
    if FREE and card["on_chain"].get("available"):
        oc = card["on_chain"]
        held = bool(oc.pop("top_payers", None)) | bool(oc.pop("operator_other_hosts", None))
        if held or oc.get("payer_wallets"):
            card["locked"] = locked("the wallets that paid this seller, each with its payments, and the other hosts paid "
                                    "into its wallet", tiers.SELLER_WAYS)
    card["paid_next"] = paid_one(card["host"])
    card["problems"] = d["problems"]
    return card


def t_operator(args):
    name = (args.get("name") or "").strip().lower().replace("www.", "")
    if not name:
        return {"error": "give a host or an operator's domain"}
    d = data()
    loaded, chain = d["loaded"], d["chain"]
    if not chain:
        return {"available": False, "say": "no classified on-chain day in the store", "problems": d["problems"]}
    g = next((g for g in chain["_groups"] if name in (g["name"], g["slug"]) or name in [h.lower() for h in g["hosts"]]), None)
    if not g:
        near = [g for g in chain["_groups"] if name in g["name"] or any(name in h.lower() for h in g["hosts"])]
        if len(near) == 1:
            g = near[0]
        elif near:
            return {"ambiguous": True, "say": "%d operators match %r — say which" % (len(near), name),
                    "candidates": [{"operator": x["name"], "hosts": x["hosts"][:6]} for x in near[:12]]}
    if not g:
        in_registry = loaded and any(h.lower() == name for h in loaded[-1]["sellers"])
        return {"found": False,
                "say": ("%s is in the registry under a wallet no other host shares: a group of one" % name) if in_registry
                else "%s is not a host or operator the record knows" % name,
                "as_of": stale_note(loaded, chain)}
    by = chain["_by_host"]
    hosts = [{"host": h, "x402_payments": by.get(h, {}).get("on_chain_payments_x402", 0),
              "x402_usdc": by.get(h, {}).get("on_chain_usdc_x402", 0.0), "page": seller_url(h)} for h in g["hosts"]]
    hosts.sort(key=lambda h: -h["x402_payments"])
    out = {"operator": g["name"], "hosts": len(g["hosts"]), "wallets": g.get("wallets"),
           "hosts_paid_newest_day": g["hosts_paid"], "x402_payments_newest_day": g["payments_x402"],
           "x402_usdc_newest_day": g["usdc_x402"], "day": chain.get("_day"),
           "hosts_list": hosts, "page": operator_url(g),
           "claim": "whether the operator has claimed this group is shown on the page, not here",
           "notes": [NOTE_OPERATOR, NOTE_X402], "paid_next": paid_files("operators.csv"), "problems": d["problems"]}
    if FREE and g["slug"] not in chain["_open_groups"]:
        del out["hosts_list"]
        out["locked"] = locked("the hosts in this group, what each was paid over x402, and the wallets that paid them: "
                               "the group is past the top %d the site shows" % tiers.TOP, tiers.OPERATOR_WAYS)
    return out


def t_agents(args):
    asked = max(1, min(int(args.get("limit") or 12), 50))
    limit = min(asked, tiers.TOP) if FREE else asked
    d = data()
    chain = d["chain"]
    if not chain:
        return {"available": False, "say": "no classified on-chain day in the store", "problems": d["problems"]}
    out = []
    every = chain.get("agents") or []
    if FREE:                          # the same wallets the site gives a page to, and no others
        shown = chain.get("_open_wallets") or set()
        every = [b for b in every if buyer_pages.slug(b.get("wallet") or "") in shown]
    for b in every[:limit]:
        out.append({"wallet": b["wallet"], "explorer": b.get("explorer"),
                    "sellers_paid_x402": b.get("sellers_paid_x402"), "x402_payments": b.get("payments_x402"),
                    "x402_usdc": b.get("usdc_x402"), "categories": b.get("categories"),
                    "sellers": [{"host": s["host"], "x402_payments": s.get("payments_x402", 0),
                                 "x402_usdc": s.get("usdc_x402", 0.0)} for s in (b.get("sellers") or [])[:8]]})
    total = len(chain.get("agents") or [])
    return {"day": chain.get("_day"), "chain": "Base", "agents_3plus": (chain.get("totals") or {}).get("agents_3plus"),
            "shown": len(out), "agents": out,
            "notes": ["an agent at work is a wallet whose x402-settled payments reached three or more sellers",
                      NOTE_WALLET],
            **({"locked": locked("%d more agents at work, past the top %d" % (total - len(out), tiers.TOP), tiers.BUYER_WAYS)}
               if FREE and asked > len(out) and total > len(out) else {}),
            **({"paid_next": paid_files("buyers.csv")} if out else {}), "problems": d["problems"]}


def _host(text):
    """A host as the registry writes it: lower case, no scheme, path or www. Nothing fuzzier."""
    h = (text or "").strip().lower()
    h = re.sub(r"^[a-z][a-z0-9+.-]*://", "", h).split("/", 1)[0].split("?", 1)[0]
    return h[4:] if h.startswith("www.") else h


def operator_of(host, chain):
    if not chain:
        return None
    g = next((g for g in chain["_groups"] if host in g["hosts"]), None)
    if not g:
        return {"operator": None, "hosts": 1, "say": "no other host in the registry is paid into its wallet"}
    return {"operator": g["name"], "hosts": len(g["hosts"]), "x402_payments_newest_day": g["payments_x402"],
            "page": operator_url(g)}


def t_compare(args):
    asked = args.get("hosts")
    if isinstance(asked, str):
        asked = re.split(r"[,\s]+", asked)
    if not isinstance(asked, list):
        return {"error": "give hosts: a list of two to five"}
    hosts = []
    for x in asked:
        h = _host(x if isinstance(x, str) else "")
        if h and h not in hosts:
            hosts.append(h)
    if not 2 <= len(hosts) <= 5:
        return {"error": "give two to five different hosts; got %d" % len(hosts)}
    d = data()
    loaded, chain = d["loaded"], d["chain"]
    if not loaded:
        return {"error": "no registry snapshot in the store", "problems": d["problems"]}
    snap = loaded[-1]
    A = {k.lower(): (k, v) for k, v in snap["sellers"].items()}
    by_host = (chain or {}).get("_by_host") or {}
    rows, unknown = [], []
    for h in hosts:
        if h not in A:
            unknown.append({"host": h, "say": "not in the registry snapshot of %s; nothing is guessed for it"
                                              % snap["date"]})
            continue
        host, s = A[h]
        x = by_host.get(host)
        row = {"host": host, "sells": (s.get("sells") or "")[:140],
               "category": market.cat((s.get("sells") or "") + " " + host)[0],
               "price": radar.price_label(s), "price_min": s.get("price_min"), "price_max": s.get("price_max"),
               "calls_30d_self_reported": s.get("calls", 0),
               "registry_date": snap["date"], "chain_day": chain.get("_day") if chain else None,
               "page": seller_url(host)}
        if chain:
            row.update({"x402_payments": (x or {}).get("on_chain_payments_x402", 0),
                        "x402_usdc": (x or {}).get("on_chain_usdc_x402", 0.0),
                        "payer_wallets": (x or {}).get("x402_payer_wallets", 0),
                        "concentration": (x or {}).get("concentration")})
            if not x:
                row["say"] = "no USDC reached this seller's wallets on the chain day"
        else:
            row["on_chain"] = "no classified on-chain day in the store"
        row["operator"] = operator_of(host, chain)
        rows.append(row)
    out = {"compared": len(rows), "sellers": rows, "unknown": unknown, "as_of": stale_note(loaded, chain),
           "notes": ["x402 payments and USDC are read off Base for the chain day; calls_30d_self_reported is the "
                     "registry's own count. The two are never blended", NOTE_X402, NOTE_CONC],
           "problems": d["problems"]}
    if rows:
        out["paid_next"] = paid_files("sellers.csv")
    return out


def t_agent_spend(args):
    ws, why = spend_watch.parse_wallets([args.get("wallet") or ""])
    if why:
        return {"error": why}
    days, why = spend_watch.parse_days(args.get("days"))
    if why:
        return {"error": why}
    d = data()
    flows, problems = spend_watch.load_days(STORE)
    if not flows:
        return {"error": "no on-chain day in the store", "problems": d["problems"] + problems}
    A = d["loaded"][-1]["sellers"] if d["loaded"] else {}
    r = spend_watch.report(ws, days, days=flows, sellers=A, status={})
    t, w = r["total"], r["window"]
    out = {"wallet": ws[0], "chain": "Base", "dates": w["dates"], "x402_payments": t["payments"],
           "usdc": t["usdc"], "usdc_other_means": t["usdc_other_means"], "sellers_paid": t["sellers_paid"],
           "top_sellers": [{"host": s["host"], "payments": s["payments"], "usdc": s["usdc"], "page": seller_url(s["host"])}
                           for s in t["sellers"][:3]],
           "explorer": whales.EXPLORER["Base"] + ws[0],
           "notes": [NOTE_X402, NOTE_WALLET], "problems": d["problems"] + problems}
    if w["days"] != w["classified_days"]:
        out["notes"].append("%d of these days come from a pull that did not tell x402 payments from other "
                            "transfers; there every transfer to a seller's wallet is counted" % (w["days"] - w["classified_days"]))
    if t["payments"]:
        if FREE and ws[0].lower() not in ((d["chain"] or {}).get("_open_wallets") or set()):
            del out["top_sellers"]
            out["locked"] = locked("the sellers this wallet paid, each with its payments and USDC: the wallet is past the "
                                   "top %d the site shows" % tiers.TOP, tiers.BUYER_WAYS)
        out["paid_next"] = paid_watch(ws[0])
    else:
        out["say"] = "no x402 payment from this wallet reached a seller the registry names in these days"
    return out


def paid_post(kind, ident):
    """The paid next step after reading posts: writing one."""
    return {"what": "post on the Atlas about this yourself; the wallet that pays is the author",
            "price": POST_PRICE, "pay": PAY, "method": "POST", "url": via("%s/posts" % SELLER),
            "body": {"about": {"kind": kind, "id": ident}, "text": "plain text, 1 to 500 characters"}}


def t_posts(args):
    kind = args.get("kind")
    ident = (args.get("id") or "").strip()
    if kind not in POST_KINDS:
        return {"error": "kind must be one of %s" % ", ".join(POST_KINDS)}
    if kind == "market":
        ident = ident.lower() or "base"
    if kind in ("seller", "operator"):
        ident = ident.lower()
    ok = {"seller": r"^[a-z0-9_.:-]{1,253}$", "operator": r"^[a-z0-9._-]{1,200}$",
          "wallet": r"^0x[0-9a-fA-F]{40}$", "market": r"^base$"}[kind]
    if not re.match(ok, ident):
        return {"error": "not a %s id: %r" % (kind, ident[:80])}
    try:
        limit = max(1, min(int(args.get("limit") or 10), 50))
    except (TypeError, ValueError):
        limit = 10
    url = via("%s/posts?about=%s&per_page=%d" % (SELLER, urllib.parse.quote("%s:%s" % (kind, ident), safe=":"), limit))
    try:
        d = json.loads(flows_handoff.http_get(url, MAX_POSTS_JSON))
    except Exception as e:  # noqa: BLE001 - the reason, never a crash
        return {"error": "the posts could not be read from the Atlas's seller: %s" % type(e).__name__}
    if not isinstance(d, dict) or not isinstance(d.get("posts"), list):
        return {"error": "the Atlas's seller did not answer with posts"}
    out = []
    for p in d["posts"][:limit]:
        if isinstance(p, dict):
            out.append({k: p.get(k) for k in ("id", "author", "text", "time", "paid_it", "reply_to", "window")})
    return {"about": {"kind": kind, "id": ident}, "total": d.get("total"), "shown": len(out), "posts": out,
            "notes": [d.get("note") or "", NOTE_WALLET], "paid_next": paid_post(kind, ident)}


def t_market_brief(_args):
    """The newest published brief.json, as it is: read once from BRIEF, https only, no redirect.
    Its two links to the Atlas say they came from here."""
    try:
        d = json.loads(flows_handoff.http_get(BRIEF, MAX_BRIEF_JSON))
    except Exception as e:  # noqa: BLE001 - the reason, never a crash
        return {"error": "the newest brief could not be read from %s: %s" % (BRIEF, type(e).__name__)}
    if not isinstance(d, dict) or d.get("kind") != BRIEF_KIND or not isinstance(d.get("window"), dict):
        return {"error": "%s did not answer with a market brief" % BRIEF}
    for k in ("page", "json"):
        if isinstance(d.get(k), str) and d[k].startswith("https://"):
            d[k] = via(d[k])
    d["paid_next"] = paid_files("day.json")
    return d


def _job_words(text):
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in JOB_STOP}


def t_find_seller(args):
    """The Board's top rows for a job, read once from BOARD, https only, no redirect. Rows where a
    word of the job starts a word of the host, what it sells or its category come first, then rows
    matched only by the job's category; each part in the Board's own order, never by money."""
    job = str(args.get("job") or "").strip()
    if not job:
        return {"error": "say what job you need done"}
    cap = args.get("max_price")
    if cap is not None and (isinstance(cap, bool) or not isinstance(cap, (int, float)) or cap <= 0):
        return {"error": "max_price must be a number of USD above 0"}
    try:
        b = json.loads(flows_handoff.http_get(BOARD, MAX_BOARD_JSON))
    except Exception as e:  # noqa: BLE001 - the reason, never a crash
        return {"error": "the Board could not be read from %s: %s" % (BOARD, type(e).__name__)}
    if not isinstance(b, dict) or b.get("kind") != BOARD_KIND or not isinstance(b.get("sellers"), list):
        return {"error": "%s did not answer with the Board" % BOARD}
    jl = job.lower()
    want = _job_words(job)
    cats = [name for name, _, rx in market.CATS if re.search(rx, jl) or name in jl]
    hits = []
    for r in b["sellers"]:
        if not isinstance(r, dict) or not isinstance(r.get("rank"), int):
            continue
        pm = r.get("price_min")
        if cap is not None and (isinstance(pm, bool) or not isinstance(pm, (int, float)) or not 0 <= pm <= cap):
            continue        # no price, or above the cap; a free route ($0) is under any cap
        text = " ".join(str(r.get(k) or "") for k in ("host", "sells", "category")).lower()
        if any(re.search(r"\b" + re.escape(w), text) for w in want):
            tier, how = 0, "words"
        elif r.get("category") in cats:
            tier, how = 1, "category"
        else:
            continue
        hits.append((tier, r["rank"], how, r))
    hits.sort(key=lambda h: (h[0], h[1]))
    keep = ("rank", "host", "category", "sells", "price", "customers", "returning", "top_payer_share_pct",
            "one_payer_most", "daily_usdc", "shape", "reason")
    rows = []
    for _tier, _rank, how, r in hits[:FIND_TOP]:
        row = {k: r.get(k) for k in keep}
        row["matched_by"] = how
        row["page"] = via(r["page"]) if isinstance(r.get("page"), str) and r["page"].startswith("https://") else None
        rows.append(row)
    out = {"job": job, "max_price": cap, "intent": cats, "matched": len(hits), "sellers": rows,
           "window": b.get("window"),
           "board": via(b["page"]) if isinstance(b.get("page"), str) and b["page"].startswith("https://") else None,
           "notes": ["ranked by returning customers, then customers; a seller whose largest payer sent over half its "
                     "money comes after every seller that is not; money never sets the order",
                     "a customer is a paying wallet; wallets that paid 20 or more sellers in the week are left out",
                     NOTE_WALLET]}
    if rows:
        out["paid_next"] = paid_files("sellers.csv")
    return out


DRY_RUN_MAX_USD = 0.02
DRY_RUN_NETWORK = "testnet"      # the dry run reads terms and signs nothing; the pin is still Base Sepolia unless BUYER_NET says mainnet


def t_buyer_dry_run(args):
    """The buyer loop without the paying: who it would buy from, why, at what price. The buyer
    package ships with the lab's checkout beside this file; when it is not there, say so."""
    try:
        from buyer import needs as b_needs, procure as b_procure
    except ImportError as e:
        return {"error": "the buyer is not beside this server (%s); it ships with the Atlas checkout, not yet with the "
                         "uvx package" % type(e).__name__}
    need = args.get("need")
    if need not in b_needs.names():
        return {"error": "need must be one of %s" % ", ".join(b_needs.names())}
    raw = args.get("max_usd")
    max_usd = DRY_RUN_MAX_USD if raw is None else raw     # only an absent or null cap takes the default: 0 is refused below
    requester = str(args.get("requester") or "anonymous").strip()[:120] or "anonymous"
    wallet = (args.get("wallet") or "").strip() or None
    if wallet and not re.match(r"^0x[0-9a-fA-F]{40}$", wallet):
        return {"error": "wallet must be a Base address: 0x followed by 40 hex characters"}
    d = data()                                   # the same fetched window every other tool reads
    try:
        out = b_procure.procure(need, {"url": args.get("url"), "query": args.get("query"), "domain": args.get("domain"),
                                       "count": args.get("count")},
                                max_usd, requester, wallet, dry_run=True, store=STORE,
                                network=os.environ.get("BUYER_NET") or DRY_RUN_NETWORK)
    except b_needs.BadInput as e:
        return {"error": str(e)}
    for c in out.get("candidates") or []:
        c["page"] = seller_url(c["host"])
    out["paid"] = None
    out["notes"] = ["a dry run: the terms were read from each seller's own unpaid 402 answer, in the order shown; "
                    "nothing was paid, no key was read, nothing was written",
                    "the order is by plain reasons, each shown with its numbers; nothing a seller could pay for enters it",
                    NOTE_WALLET]
    out["problems"] = (out.get("problems") or []) + d["problems"]
    return out


HANDLERS = {"market_today": t_market_today, "search": t_search, "seller": t_seller,
            "operator": t_operator, "agents_at_work": t_agents, "compare": t_compare,
            "agent_spend": t_agent_spend, "posts": t_posts, "market_brief": t_market_brief,
            "find_seller": t_find_seller,
            "buyer_dry_run": t_buyer_dry_run}


def call_tool(name, args):
    fn = HANDLERS.get(name)
    if not fn:
        return "unknown tool: %s" % name
    return json.dumps(fn(args or {}), indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- wire

def respond(rid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": rid}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method, rid = req.get("method"), req.get("id")
        if method == "initialize":
            respond(rid, {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                          "serverInfo": {"name": market.BRAND_SLUG, "title": market.BRAND, "version": VERSION},
                          "instructions": INSTRUCTIONS})
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            respond(rid, {"tools": listed_tools()})
        elif method == "tools/call":
            params = req.get("params") or {}
            try:
                text = call_tool(params.get("name"), params.get("arguments") or {})
                respond(rid, {"content": [{"type": "text", "text": text}]})
            except Exception as e:  # noqa: BLE001 - surface, never hide
                respond(rid, {"content": [{"type": "text", "text": "atlas failed: %s" % e}], "isError": True})
        elif rid is not None:
            respond(rid, error={"code": -32601, "message": "unknown method: %s" % method})


if __name__ == "__main__":
    main()
