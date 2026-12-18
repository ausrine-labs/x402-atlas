#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 23dc592). Edit it there, not here.
"""whales.py — the agent whales: which wallets pay a lot, for what, and which
sellers are actually paid on-chain.

The registry says what each seller reports about itself. The chain says who
paid whom (chain_flows.py, solana_flows.py). This rolls those payments up both
ways and puts the on-chain figure next to the registry's, labelled.

    whales.py report --flows flows-2026-09-23.json [more days or chains ...]
                     [--snapshot radar-store/market-2026-09-23.json]
                     [--top 15] [--out whales-2026-09-23.json]

    buyers   every paying wallet: USDC, payments, how many sellers, what kinds
    agents   the buyers that paid three or more sellers — a wallet that shops
             around is an agent at work; a wallet that paid one seller once is
             more often a person buying a gift card
    sellers  who actually got paid, next to what the registry says about them

Two windows are compared, never confused: on-chain figures cover the pulled
hours; the registry's counts are its own rolling 30 days. Both are shown per
day so they can sit side by side. Standard library only. MIT.
"""

import argparse
import collections
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import market  # noqa: E402

EXPLORER = {"Base": "https://basescan.org/address/", "Solana": "https://solscan.io/account/"}


def chain_of_wallet(w):
    """The chain an address is written for: 0x is Base (EVM), anything else is Solana (base58).
    Base58 is case-sensitive, so a Solana address is never lowercased, here or anywhere."""
    return "Base" if str(w).startswith("0x") else "Solana"


def explorer(w):
    """The public explorer page for a wallet, on its own chain."""
    return EXPLORER[chain_of_wallet(w)] + w


def short(w):
    return w[:6] + "…" + w[-4:] if len(w) > 14 else w


def load_flows(paths):
    """Merge pulls (days, chains, windows) into one edge list. The window is the time covered:
    two chains pulled for the same day are one 24 h window, not 48 (until 2026-10-09 the hours
    were summed over files, and a Base + Solana day halved every per-day figure); two days of
    one chain are 48; the four six-hour windows of one chain's day add up to 24 (Codex). A
    pull is known by its date, chain and since/until; the same pull given twice is read once,
    edges and hours alike. A wallet keeps the chain it was first seen on."""
    edges, sellers, chain_of, dates = [], {}, {}, []
    seen = set()
    covered = collections.defaultdict(float)         # (date, chain) -> hours of that chain's distinct pulls
    for p in paths:
        with open(p) as f:
            fl = json.load(f)
        chain = {"solana": "Solana"}.get(fl.get("chain", ""), "Base")
        d = fl.get("date", "?")
        key = (d, chain, fl.get("since"), fl.get("until"))
        if key in seen:
            print("whales: %s repeats a pull already read (%s, %s); read once" % (p, d, chain), file=sys.stderr)
            continue
        seen.add(key)
        covered[(d, chain)] += fl.get("hours", 0) or 0
        dates.append(d)
        for w, hs in fl["sellers"].items():
            sellers.setdefault(w, hs)
            chain_of.setdefault(w, chain)
        for e in fl["edges"]:
            chain_of.setdefault(e["from"], chain)
            chain_of.setdefault(e["to"], chain)
            edges.append(e)
    hours_of = collections.defaultdict(float)        # date -> the longest any chain covered it
    for (d, _chain), h in covered.items():
        hours_of[d] = max(hours_of[d], h)
    return edges, sellers, chain_of, sum(hours_of.values()), sorted(set(dates))


def chains_pulled(paths):
    """The chains the pulls cover, from the files themselves: a chain read and found quiet is
    still a chain read. Not inferred from the payments, which leave a quiet chain out."""
    out = set()
    for p in paths:
        with open(p) as f:
            out.add({"solana": "Solana"}.get(json.load(f).get("chain", ""), "Base"))
    return sorted(out)


def load_snapshot(path):
    if not path:
        return {}
    return json.load(open(path))["sellers"]


def host_of(wallet, sellers, snap):
    """A wallet paid several hosts: name it by the busiest one the registry knows."""
    hs = sellers.get(wallet) or []
    if not hs:
        return None
    return max(hs, key=lambda h: snap.get(h, {}).get("calls", 0))


def operators(sellers):
    """Hosts that share a payTo wallet are one operator: the registry lists openverbs
    under 91 hosts on one wallet. Union-find over the host–wallet graph.
    Returns {host: {"id", "hosts": [...], "wallets": n}}; a host with its own wallet
    is an operator of one."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for w, hs in sellers.items():
        for h in hs:
            parent[find(("h", h))] = find(("w", w))
    groups = collections.defaultdict(lambda: {"hosts": set(), "wallets": set()})
    for w, hs in sellers.items():
        g = groups[find(("w", w))]
        g["wallets"].add(w)
        g["hosts"].update(hs)
    out = {}
    for i, g in enumerate(sorted(groups.values(), key=lambda g: (-len(g["hosts"]), min(g["hosts"])))):
        for h in g["hosts"]:
            out[h] = {"id": i, "hosts": sorted(g["hosts"]), "wallets": len(g["wallets"])}
    return out


def concentration(payers, payments):
    """A plain word for how a seller's x402 payments are spread over payer wallets, and
    the evidence beside it. "one payer": every payment from one wallet. "concentrated":
    ten or more payments and the busiest three wallets sent 80% or more. "spread":
    anything else. It is a fact about the payers, never a verdict on the seller."""
    if not payments:
        return None, None, None
    top = payers.most_common(3)
    top3 = round(100.0 * sum(v for _, v in top) / payments)
    if len(payers) == 1:
        word = "one payer"
    elif payments >= 10 and top3 >= 80:
        word = "concentrated"
    else:
        word = "spread"
    return word, top3, [{"wallet": w, "short": short(w), "payments": v} for w, v in top]


def rollup(edges, sellers, chain_of, hours, snap):
    per_day = (hours / 24.0) if hours else None
    ops = operators(sellers)
    buyers = {}
    sold = {}
    for e in edges:
        f, t = e["from"], e["to"]
        host = host_of(t, sellers, snap) or short(t)
        sells = snap.get(host, {}).get("sells", "")
        category = market.cat(sells + " " + host)[0] if (sells or host) else "other"
        nx, ux = e.get("n_x402", 0), e.get("usdc_x402", 0.0)
        b = buyers.setdefault(f, {"wallet": f, "chain": chain_of.get(f, "Base"), "usdc": 0.0, "payments": 0,
                                  "usdc_x402": 0.0, "payments_x402": 0, "sellers": {}, "sellers_x402": set(),
                                  "categories": collections.Counter(), "categories_x402": collections.Counter()})
        b["usdc"] += e["usdc"]
        b["payments"] += e["n"]
        b["usdc_x402"] += ux
        b["payments_x402"] += nx
        if nx:
            b["sellers_x402"].add(host)
        s = b["sellers"].setdefault(host, {"host": host, "payments": 0, "usdc": 0.0, "payments_x402": 0,
                                           "usdc_x402": 0.0, "category": category})
        s["payments"] += e["n"]
        s["usdc"] += e["usdc"]
        s["payments_x402"] += nx
        s["usdc_x402"] += ux
        b["categories"][category] += e["n"]
        if nx:
            b["categories_x402"][category] += nx
        r = sold.setdefault(host, {"host": host, "wallets": set(), "chain": chain_of.get(t, "Base"), "usdc": 0.0,
                                   "payments": 0, "usdc_x402": 0.0, "payments_x402": 0, "buyers": set(),
                                   "payers_x402": collections.Counter(), "category": category, "sells": sells[:140]})
        r["wallets"].add(t)
        r["usdc"] += e["usdc"]
        r["payments"] += e["n"]
        r["usdc_x402"] += ux
        r["payments_x402"] += nx
        r["buyers"].add(f)
        if nx:
            r["payers_x402"][f] += nx
        # one host can be paid on two chains; each chain's figures are kept apart so a reader
        # can count x402 where that chain's pull told it apart, and every transfer where not
        c = r.setdefault("by_chain", {}).setdefault(chain_of.get(t, "Base"), {"payments": 0, "usdc": 0.0,
                                                                              "payments_x402": 0, "usdc_x402": 0.0})
        c["payments"] += e["n"]
        c["usdc"] += e["usdc"]
        c["payments_x402"] += nx
        c["usdc_x402"] += ux
    classified = any("n_x402" in e for e in edges)
    # the same figures per chain: Base and Solana are counted differently (see the notes), so
    # a reader can keep them apart
    by_chain = {}
    for e in edges:
        c = by_chain.setdefault(chain_of.get(e["to"]) or chain_of.get(e["from"], "Base"),
                                {"payments": 0, "usdc": 0.0, "payments_x402": 0, "usdc_x402": 0.0, "buyers": set(), "payees": set()})
        c["payments"] += e["n"]
        c["usdc"] += e["usdc"]
        c["payments_x402"] += e.get("n_x402", 0)
        c["usdc_x402"] += e.get("usdc_x402", 0.0)
        c["buyers"].add(e["from"])
        c["payees"].add(e["to"])
    # a pull tells x402 apart per chain: Base does, an older or Solana pull may not
    classified_chains = sorted({chain_of.get(e["to"]) or chain_of.get(e["from"], "Base") for e in edges if "n_x402" in e})

    out_buyers = []
    for b in buyers.values():
        ss = sorted(b["sellers"].values(), key=lambda s: (-s["usdc"], -s["payments"]))
        out_buyers.append({
            "wallet": b["wallet"], "short": short(b["wallet"]), "chain": b["chain"],
            "explorer": EXPLORER.get(b["chain"], "") + b["wallet"],
            "usdc": round(b["usdc"], 2), "payments": b["payments"], "sellers_paid": len(ss),
            "usdc_x402": round(b["usdc_x402"], 2), "payments_x402": b["payments_x402"],
            "sellers_paid_x402": len(b["sellers_x402"]),
            "avg_payment_usdc": round(b["usdc"] / b["payments"], 4) if b["payments"] else 0,
            "categories": [c for c, _ in b["categories"].most_common()],
            # counted over every seller, before the list below is cut to eight
            "categories_x402": [c for c, _ in b["categories_x402"].most_common()],
            "sellers": [dict(s, usdc=round(s["usdc"], 2), usdc_x402=round(s["usdc_x402"], 2)) for s in ss[:8]],
        })
    out_buyers.sort(key=lambda b: (-b["usdc"], -b["payments"]))
    # an agent at work is a wallet whose x402-settled payments reached three or more sellers;
    # before the pull learned to tell them apart, any three sellers counted
    agent_sellers = (lambda b: b["sellers_paid_x402"]) if classified else (lambda b: b["sellers_paid"])

    out_sellers = []
    for r in sold.values():
        me = snap.get(r["host"], {})
        calls30 = me.get("calls")
        word, top3, top_payers = concentration(r["payers_x402"], r["payments_x402"])
        op = ops.get(r["host"], {"hosts": [r["host"]], "wallets": len(r["wallets"])})
        out_sellers.append({
            "host": r["host"], "chain": r["chain"], "wallets": sorted(r["wallets"]), "category": r["category"],
            "sells": r["sells"],
            "on_chain_usdc": round(r["usdc"], 2), "on_chain_payments": r["payments"],
            "on_chain_usdc_x402": round(r["usdc_x402"], 2), "on_chain_payments_x402": r["payments_x402"],
            # exact, for sub-cent sellers: two $0.001 calls round to 0.0 above but are 2000 here
            "on_chain_usdc_x402_micros": int(round(r["usdc_x402"] * 1e6)),
            "on_chain_buyer_wallets": len(r["buyers"]),
            "by_chain": {k: dict(v, usdc=round(v["usdc"], 2), usdc_x402=round(v["usdc_x402"], 2))
                         for k, v in sorted(r.get("by_chain", {}).items())},
            "x402_payer_wallets": len(r["payers_x402"]),
            "x402_top3_share": top3, "x402_top_payers": top_payers, "concentration": word,
            "operator_hosts": len(op["hosts"]), "operator_wallets": op["wallets"],
            "operator_other_hosts": [h for h in op["hosts"] if h != r["host"]][:12],
            "on_chain_payments_per_day": round(r["payments"] / per_day, 1) if per_day else None,
            "self_reported_calls_30d": calls30,
            "self_reported_calls_per_day": round(calls30 / 30.0, 1) if calls30 is not None else None,
            "self_reported_payers_30d": me.get("payers"),
        })
    out_sellers.sort(key=lambda s: (-s["on_chain_usdc"], -s["on_chain_payments"]))

    return {
        "hours": hours,
        "classified": classified,
        "classified_chains": classified_chains,
        # every host whose wallet the registry lists under other hosts too, paid or not
        "operators": {h: {"group": o["id"], "hosts": len(o["hosts"]), "others": [x for x in o["hosts"] if x != h][:12]}
                      for h, o in ops.items() if len(o["hosts"]) > 1},
        # the groups themselves, whole: the operator pages are built from these
        "groups": sorted(({"id": o["id"], "hosts": o["hosts"], "wallets": o["wallets"]}
                          for o in {o["id"]: o for o in ops.values() if len(o["hosts"]) > 1}.values()),
                         key=lambda g: (-len(g["hosts"]), g["hosts"][0])),
        "totals": {"payments": sum(e["n"] for e in edges), "usdc": round(sum(e["usdc"] for e in edges), 2),
                   "payments_x402": sum(e.get("n_x402", 0) for e in edges),
                   "usdc_x402": round(sum(e.get("usdc_x402", 0.0) for e in edges), 2),
                   "buyer_wallets": len(buyers),
                   "buyer_wallets_x402": sum(1 for b in out_buyers if b["payments_x402"]),
                   "sellers_paid": len(sold), "sellers_known": len(sellers),
                   "operators_known": len({o["id"] for o in ops.values()}),
                   "operators_paid": len({ops[h]["id"] for h in sold if h in ops}),
                   "sellers_one_payer": sum(1 for s in out_sellers if s["concentration"] == "one payer"),
                   "sellers_concentrated": sum(1 for s in out_sellers if s["concentration"] == "concentrated"),
                   "agents_3plus": sum(1 for b in out_buyers if agent_sellers(b) >= 3),
                   "by_chain": {k: {"payments": v["payments"], "usdc": round(v["usdc"], 2),
                                    "payments_x402": v["payments_x402"], "usdc_x402": round(v["usdc_x402"], 2),
                                    "buyer_wallets": len(v["buyers"]), "payee_wallets": len(v["payees"])}
                                for k, v in sorted(by_chain.items())}},
        "buyers": out_buyers,
        "agents": sorted([b for b in out_buyers if agent_sellers(b) >= 3],
                         key=lambda b: (-b["payments_x402"], -b["payments"], -b["usdc"])),
        "sellers": out_sellers,
        "notes": [
            "On-chain figures are real USDC transfers to seller wallets the public x402 registry names, "
            "over the pulled hours only. A seller whose wallet is not in the registry is invisible here.",
            "x402-settled means the transfer's transaction used an EIP-3009 authorization: a facilitator "
            "settled a payment the buyer signed. A plain transfer to the same wallet is money that arrived "
            "some other way — a person paying a merchant, a treasury move — and is counted, but not as x402."
            if classified else
            "This pull did not yet tell x402-settled payments from other transfers to the same wallets.",
            "Registry figures are the registry's own rolling 30-day counts, as it reports them; we have not checked them. The two windows differ; "
            "both are shown per day so they can be compared, and neither is adjusted to match the other.",
            "A wallet is not an agent. One operator can appear as many wallets; a wallet paying several "
            "sellers may be one agent with a job, a router, or a program trying out services.",
            "Concentration is a fact about a seller's payers, never a verdict on the seller: \"one payer\" "
            "means every x402 payment in the window came from one wallet; \"concentrated\" means ten or more "
            "payments and the busiest three wallets sent 80% or more. The wallets are named beside it.",
            "Hosts paid into the same wallet are grouped as one operator: usually that is one operator, "
            "sometimes a platform collecting for several. The registry's seller count is a count of hosts.",
            "Payments to a wallet shared by several hosts are credited to the busiest host the registry knows.",
        ] + ([
            "The two chains are counted differently. Base counts payments into wallets the public registry lists, "
            "and tells x402 from other transfers by the authorization. Solana counts every payment a known payment "
            "processor settled, listed or not: the processor pays the fee, so the payment is found whoever the payee "
            "is, and an unlisted payee shows as its short wallet. A Solana figure is therefore the whole of what "
            "those processors settled that day; a Base figure is what reached listed sellers."
        ] if "Solana" in by_chain else []),
    }


def report(d, dates, top):
    t = d["totals"]
    print("── AGENT WHALES · %s · %.0f h on-chain ──" % (", ".join(dates), d["hours"]))
    print("   %s payments · $%s USDC reached %d sellers' wallets from %d buyer wallets (of %d sellers with a known wallet)"
          % ("{:,}".format(t["payments"]), "{:,.2f}".format(t["usdc"]), t["sellers_paid"], t["buyer_wallets"],
             t["sellers_known"]))
    if d.get("classified"):
        print("   x402-settled: %s payments · $%s · %d buyer wallets. The rest reached the same wallets some other way."
              % ("{:,}".format(t["payments_x402"]), "{:,.2f}".format(t["usdc_x402"]), t["buyer_wallets_x402"]))
    print("   %d wallets paid three or more sellers%s" % (t["agents_3plus"], " over x402" if d.get("classified") else ""))
    print("   %d hosts with a known wallet are %d wallet groups (hosts paid into the same wallet). Of the sellers paid: "
          "%d took every x402 payment from one wallet, %d are concentrated (top three wallets sent 80%%+)."
          % (t["sellers_known"], t["operators_known"], t["sellers_one_payer"], t["sellers_concentrated"]))

    print("\n  CONCENTRATION  (sellers by x402 payments: how many wallets paid, and how much the busiest three sent)")
    print("    %-30s %7s %7s %6s  %-12s %s" % ("seller", "x402", "payers", "top3", "", "operator"))
    for s in sorted(d["sellers"], key=lambda s: -s["on_chain_payments_x402"])[:top]:
        if not s["on_chain_payments_x402"]:
            break
        print("    %-30s %7d %7d %5d%%  %-12s %s"
              % (s["host"][:30], s["on_chain_payments_x402"], s["x402_payer_wallets"], s["x402_top3_share"],
                 s["concentration"], ("one of %d hosts paid into one wallet" % s["operator_hosts"]) if s["operator_hosts"] > 1 else ""))

    print("\n  AGENTS AT WORK  (paid 3+ sellers, by x402 payments)")
    for b in d["agents"][:top]:
        print("    %-13s %6d payments  $%9.2f  %2d sellers  %s"
              % (b["short"], b["payments_x402"] or b["payments"], b["usdc_x402"] or b["usdc"],
                 b["sellers_paid_x402"] or b["sellers_paid"], ", ".join(s["host"][:22] for s in b["sellers"][:3])))
        print("    %-13s %s" % ("", " · ".join(b["categories"][:3])))

    print("\n  BIGGEST SPENDERS  (by USDC that reached a seller's wallet; x402 share beside it)")
    for b in d["buyers"][:top]:
        print("    %-13s $%9.2f  x402 $%8.2f  %5d payments  %2d sellers  → %s"
              % (b["short"], b["usdc"], b["usdc_x402"], b["payments"], b["sellers_paid"],
                 ", ".join(s["host"][:24] for s in b["sellers"][:2])))

    print("\n  SELLERS, PAID ON-CHAIN  (per day: on-chain over the pulled hours vs the registry's over 30 days)")
    print("    %-30s %10s %10s %7s %6s   %9s %9s  %s" % ("seller", "usdc", "x402 usdc", "pays", "buyers", "chain/day", "reg/day", "sells"))
    for s in d["sellers"][:top]:
        print("    %-30s %10.2f %10.2f %7d %6d   %9s %9s  %s"
              % (s["host"][:30], s["on_chain_usdc"], s["on_chain_usdc_x402"], s["on_chain_payments"], s["on_chain_buyer_wallets"],
                 "%.1f" % s["on_chain_payments_per_day"] if s["on_chain_payments_per_day"] is not None else "—",
                 "%.1f" % s["self_reported_calls_per_day"] if s["self_reported_calls_per_day"] is not None else "—",
                 s["sells"][:36]))
    for n in d["notes"]:
        print("\n   " + n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report", help="roll the pulled payments up by buyer and by seller")
    r.add_argument("--flows", nargs="+", required=True, help="chain_flows.py / solana_flows.py output, any number")
    r.add_argument("--snapshot", help="radar-store/market-<date>.json, for names, categories and the registry's counts")
    r.add_argument("--top", type=int, default=15)
    r.add_argument("--out", help="write the full rollup as JSON")
    a = ap.parse_args()

    edges, sellers, chain_of, hours, dates = load_flows(a.flows)
    snap = load_snapshot(a.snapshot)
    d = rollup(edges, sellers, chain_of, hours, snap)
    d["dates"] = dates
    d["chains"] = chains_pulled(a.flows)              # what was read, quiet or not (seller_pages.load_chain)
    d["as_of"] = date.today().isoformat()
    report(d, dates, a.top)
    if a.out:
        json.dump(d, open(a.out, "w"), indent=1)
        print("\nwrote", a.out)


if __name__ == "__main__":
    main()
