#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit a4b4359). Edit it there, not here.
"""pay_findings.py — what the week's payments show about how agents behave.

Each finding is (claim, evidence, reading, limit), worked out from the published day files (flows-<day>.json) and stated only
when its own comparison holds: on the latest day, and on every other day in the window. Where a pattern could come from
chance, the same payments are dealt out at random and the result is given beside the real number. No wallet is named.
Standard library only.
"""

import collections
import datetime
import json
import os
import random
import re

WINDOW = 8                  # days
BROAD = 20                  # a wallet that pays this many sellers in a day is trying services out, or buying for many
GROUP, REPEAT = 20, 10      # wallets in step: this many with the same purchases, of this many payments or more
# what the two sellers that lead most days list for sale, for a reader who does not know them
LISTS = {"api.bitrefill.com": "gift cards", "console.ax1.vc": "checks on crypto tokens", "ax1-new.vercel.app": "checks on crypto tokens"}
WORDS = "zero one two three four five six seven eight nine ten".split()


def word(n):
    return WORDS[n] if 0 <= n < len(WORDS) else "{:,}".format(n)


def num(n):
    return "{:,}".format(n)


def day_words(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s" % (d.day, d.strftime("%B"))


def load(flows_dir, last=None):
    """[(day, [(wallet, seller, payments, usdc)])], oldest first: up to WINDOW days ending on `last`. A file that cannot
    be read is left out."""
    out = []
    try:
        names = sorted(os.listdir(flows_dir))
    except (OSError, TypeError):
        return out
    days = [m.group(1) for m in (re.fullmatch(r"flows-(\d{4}-\d{2}-\d{2})\.json", f) for f in names) if m]
    end = last or (days[-1] if days else None)
    for day in days:
        try:
            if not 0 <= (datetime.date.fromisoformat(end) - datetime.date.fromisoformat(day)).days < WINDOW:
                continue
            with open(os.path.join(flows_dir, "flows-%s.json" % day), encoding="utf-8") as f:
                edges = [(e["from"], e["to"], int(e["n_x402"]), float(e["usdc_x402"])) for e in json.load(f)["edges"]
                         if e.get("n_x402")]
        except (OSError, ValueError, TypeError, KeyError):
            continue
        if edges:
            out.append((day, edges))
    return out


def named(host):
    return "%s (%s)" % (host, LISTS[host]) if host in LISTS else host


def mean(xs):
    return sum(xs) / len(xs)


def held(n):
    return " The same held on all %s days we have." % word(n) if n >= 3 else ""


def only_broad(links):
    """(sellers whose every payer is a broad wallet, sellers paid, broad wallets)"""
    wide = collections.Counter(w for w, _s in links)
    broad = {w for w, n in wide.items() if n >= BROAD}
    payers = collections.defaultdict(set)
    for w, s in links:
        payers[s].add(w)
    return sum(1 for p in payers.values() if p <= broad), len(payers), len(broad)


def rewired(links, rnd, rounds=10):
    """The same links dealt again: every wallet keeps its number of sellers, every seller its number of payers."""
    out, have = [list(x) for x in links], set(links)
    for _ in range(rounds * len(out)):
        a, b = out[rnd.randrange(len(out))], out[rnd.randrange(len(out))]
        if (a[0], b[1]) in have or (b[0], a[1]) in have:
            continue
        have -= {tuple(a), tuple(b)}
        a[1], b[1] = b[1], a[1]
        have |= {tuple(a), tuple(b)}
    return [tuple(x) for x in out]


def trying(days):
    """Sellers whose only payers are wallets that pay many sellers."""
    day, got = days[-1][0], []
    for _day, es in days:
        links = [(w, s) for w, s, _n, _u in es]
        rnd = random.Random(7)
        got.append(only_broad(links) + (mean([only_broad(rewired(links, rnd))[0] for _ in range(3)]),))
    if not all(broad and real > 1.15 * chance for real, _all, broad, chance in got):
        return None
    real, sellers, broad, chance = got[-1]
    if sellers < 100 or real / sellers < 0.3:
        return None
    share = real / sellers
    much = "Most" if share > 0.55 else "About half" if share > 0.45 else "Many"
    return ("%s of the sellers paid that day were paid only by a few wallets that try many services." % much,
            "On %s, %s wallets each paid %d or more sellers. For %s of the %s sellers paid that day, they were the only payers. "
            "If the same payments were spread among sellers at random, it would be about %s.%s"
            % (day_words(day), word(broad), BROAD, num(real), num(sellers), num(round(chance)), held(len(days))),
            "Much of what looks like demand is sampling: a program calls many services to see what they return. A first payment "
            "says little about whether a service is wanted. A second payment from the same wallet says more.",
            "We infer sampling from how many sellers a wallet pays. Some of these wallets may be routers that buy for many users. A "
            "seller here is one receiving wallet.")


def in_step(edges):
    """(wallets whose day is identical to GROUP - 1 others' across two or more sellers, the largest such group, its purchases)"""
    bought = collections.defaultdict(list)
    for w, s, n, usd in edges:
        bought[w].append((s, n, round(usd, 4)))
    groups = collections.Counter(tuple(sorted(v)) for v in bought.values())
    big = [(n, p) for p, n in groups.items() if n >= GROUP and len(p) > 1 and sum(x[1] for x in p) >= REPEAT]
    top = max(big, default=(0, ()))
    return sum(n for n, _p in big), top[0], top[1]


def redealt(edges, rnd):
    """The same purchases with each seller's amounts dealt again among its own payers."""
    by, out = collections.defaultdict(list), []
    for w, s, n, usd in edges:
        by[s].append((w, n, usd))
    for s, rows in by.items():
        amounts = [(n, usd) for _w, n, usd in rows]
        rnd.shuffle(amounts)
        out += [(r[0], s) + a for r, a in zip(rows, amounts)]
    return out


def together(days):
    """Groups of wallets with identical purchases."""
    day, got = days[-1][0], []
    for _day, es in days:
        rnd = random.Random(7)
        got.append(in_step(es) + (mean([in_step(redealt(es, rnd))[0] for _ in range(5)]),))
    if not all(real >= GROUP and real > 1.3 * chance for real, _g, _p, chance in got):
        return None
    real, group, bought, chance = got[-1]
    if len({n for _s, n, _u in bought}) == 1:
        what = "%d payments to each of the same %s sellers" % (bought[0][1], word(len(bought)))
    else:
        what = "the same number of payments to the same %s sellers" % word(len(bought))
    if group == real:
        who = ("On %s, %s wallets made identical purchases: %s." % (day_words(day), num(real), what))
    else:
        who = ("On %s, %s wallets belonged to groups of %d or more with identical purchases across two or more sellers. In the "
               "largest group, %s wallets each made %s." % (day_words(day), num(real), GROUP, num(group), what))
    return ("Groups of wallets act as one buyer.",
            "%s If each seller’s payments were dealt at random among its own payers, about %s wallets would match this way.%s"
            % (who, num(round(chance)), held(len(days))),
            "One operator or one program probably runs each group. A count of paying wallets is therefore not a count of "
            "independent agents, and the true number is probably lower.",
            "The chain shows what the wallets did, not who runs them. Groups that vary their purchases would not be found this way.")


def apart(days, names):
    """The seller with the most money and the seller with the most payments are not the same one."""
    day, shares = days[-1][0], []
    for _day, es in days:
        usd, n = collections.Counter(), collections.Counter()
        for _w, s, k, u in es:
            usd[s] += u
            n[s] += k
        total, count = sum(usd.values()), sum(n.values())
        if not total:
            return None
        (a, a_usd), (b, b_n) = usd.most_common(1)[0], n.most_common(1)[0]
        shares.append((a, a_usd / total, n[a], b, b_n / count, usd[b] / total))
    a, a_usd, a_n, b, b_n, b_usd = shares[-1]
    if a == b or a_usd < 0.25 or b_n < 0.25 or a not in names or b not in names:
        return None
    same = ""
    if len(shares) >= 3 and all(x[0] == a for x in shares):
        low, high = min(x[1] for x in shares), max(x[1] for x in shares)
        same = (" The first led by money on all %s days, with %d%% to %d%% of the total."
                % (word(len(shares)), round(100 * low), round(100 * high)))
    return ("The money and the activity are in different places.",
            "On %s, %s received %d%% of the money in %s payments, while %s received %d%% of the payments and %d%% of the money.%s"
            % (day_words(day), named(names[a]), round(100 * a_usd), num(a_n), named(names[b]), round(100 * b_n), round(100 * b_usd), same),
            "Neither total describes a typical agent. A small number of large purchases sets the first, and programs that call "
            "one service all day set the second. A change in either total may be a change at one seller.",
            "This is one payment method on one chain, and only sellers whose wallet is in the public registry.")


def returning(days):
    """Most wallets appear on one day; those that return mostly stay with one seller."""
    if len(days) < 6:
        return None
    seen, sellers = collections.defaultdict(set), collections.defaultdict(set)
    n, usd = collections.Counter(), collections.Counter()
    for day, es in days:
        for w, s, k, u in es:
            seen[w].add(day)
            sellers[w].add(s)
            n[w] += k
            usd[w] += u
    back = [w for w in seen if len(seen[w]) > 1]
    once, one = 1 - len(back) / len(seen), sum(1 for w in back if len(sellers[w]) == 1)
    if len(seen) < 500 or len(back) < 100 or once < 0.6 or one / len(back) < 0.5 or not sum(usd.values()):
        return None
    return ("Most wallets pay on one day only. Those that return tend to stay with one seller.",
            "Over %s days, %s wallets paid, and %d%% of them paid on a single day. The %s that returned made %d%% of the payments, "
            "with %d%% of the money. Of these, %s (%d%%) paid only one seller in the whole period."
            % (word(len(days)), num(len(seen)), round(100 * once), num(len(back)),
               round(100 * sum(n[w] for w in back) / sum(n.values())),
               round(100 * sum(usd[w] for w in back) / sum(usd.values())), num(one), round(100 * one / len(back))),
            "Where use is regular, it looks like a fixed routine with one service. We see little sign of agents comparing "
            "suppliers and moving between them.",
            "A wallet seen once may return later, and one agent can use a new wallet for each purchase.")


def findings(days, names):
    """The findings that hold, in reading order. names: {seller wallet: the host shown for it}."""
    if not days:
        return []
    return [f for f in (trying(days), together(days), apart(days, names), returning(days)) if f]
