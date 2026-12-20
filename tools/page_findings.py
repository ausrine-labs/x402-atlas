#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 012ed64). Edit it there, not here.
"""page_findings.py — what each record page shows about agents: the Board, sellers, buyers, operators, prices, hosting, rails.

The same form and the same rule as pay_findings.py: (claim, evidence, reading, limit), worked out when the page is built, and
None on a day the numbers do not support the claim. `days` is pay_findings.load(): [(day, [(wallet, seller, payments, usdc)])].

A trying wallet paid pay_findings.BROAD sellers or more in the window. It is left out where a page counts customers. No
smallest amount is asked of a customer here: the Board's one-cent floor hides sellers that charge less than a cent.
Standard library only.
"""

import collections
import os
import random
import statistics

import atlas_style
import pay_findings as pf

num, word, pct = pf.num, pf.word, lambda a, b: round(100 * a / b)
MANY = 20                   # an operator with this many addresses or more
CROWDS = 10                 # the sellers with the most customers


def html(*found):
    """The findings that hold, ready for a page; nothing when none does."""
    got = [f for f in found if f]
    return ('<section class="fp-seen" id="findings"><h2>Findings</h2>%s</section>' % "".join(atlas_style.finding(*f) for f in got)
            if got else "")


def days_of(paths):
    """The window of day files, from the paths a build step was given."""
    folders = {os.path.dirname(os.path.abspath(p)) for p in paths or []}
    return pf.load(folders.pop()) if len(folders) == 1 else []


def customers(days):
    """{seller wallet: {payer wallet: the days it paid}}, trying wallets left out."""
    paid, out = collections.defaultdict(set), collections.defaultdict(lambda: collections.defaultdict(set))
    for _day, es in days:
        for w, s, _n, _u in es:
            paid[w].add(s)
    for day, es in days:
        for w, s, _n, _u in es:
            if len(paid[w]) < pf.BROAD:
                out[s][w].add(day)
    return out


def addresses(sellers):
    """{payTo wallet: the listed addresses paid into it}, Base wallets only: the days hold no other."""
    out = collections.defaultdict(set)
    for host, s in sellers.items():
        for w in s.get("wallets") or []:
            if str(w).startswith("0x"):
                out[w.lower()].add(host)
    return out


# ── the Board ────────────────────────────────────────────────────────────

def paid_first(r):
    """Why a traced seller is not in the comparison. The counts are the trace's, with its own dates."""
    t = r["traced"]
    return (" We left out %s, which %s wallets paid this week. We traced its payers from %s to %s: the seller had first sent $%.2f to %s of "
            "the %s wallets. Those payments returned its own money."
            % (r["host"], num(r["customers"]), atlas_style.long_date(t["from"]), atlas_style.long_date(t["to"]), t["usdc_each"],
               num(t["paid_first"]), num(t["payers"])))


def crowds(rows):
    """Does a seller with many customers see them again? The ten largest, seller by seller. rows: the Board's, all of them.

    A seller traced as having paid its payers first (board.TRACED) has no such customers: it is left out, and the text says so."""
    largest = sorted(rows, key=lambda r: (-r["customers"], r["host"]))
    top = [r for r in largest if not r.get("traced")][:CROWDS]
    if len(rows) < 100 or len(top) < CROWDS or top[-1]["customers"] < 30:
        return None
    out = [r for r in largest[:largest.index(top[-1])] if r.get("traced")]       # every one passed over on the way to ten
    rate = lambda r: r["returning"] / r["customers"]
    low, high = min(top, key=lambda r: (rate(r), -r["customers"])), max(top, key=lambda r: (rate(r), r["customers"]))
    if rate(low) > 0.1 or rate(high) < 0.6:
        return None
    same = sum(r["returning"] for r in top) / sum(r["customers"] for r in top)
    few = sum(1 for r in top if rate(r) < 0.1)
    return ("The number of paying wallets says little about whether they come back.",
            "We took the %s sellers with the most paying wallets this week. If they returned at the same rate everywhere, each would see about %d%% of "
            "them again. Instead it runs from %s to %d%%. %s had %s paying wallets, and %s paid again on another day. %s had %s, and %s did.%s"
            % (word(CROWDS), round(100 * same), "under 1%" if rate(low) < 0.01 else "%d%%" % round(100 * rate(low)), round(100 * rate(high)),
               low["host"], num(low["customers"]), word(low["returning"]), high["host"], num(high["customers"]), num(high["returning"]),
               (" At %s of the %s, fewer than one in ten returned." % (word(few), word(CROWDS)) if few > 1 else "") + "".join(map(paid_first, out))),
            "A crowd and a customer base are different things. Many wallets can be created for one use. This is why the list below is "
            "ordered by return, not by size or money.",
            "The window is seven days, so a slower habit would not show. Some purchases, such as a gift card, are not weekly. A buyer "
            "that uses a new wallet each time looks like a new customer, and wallets that always return may belong to one operator.")


# ── sellers ──────────────────────────────────────────────────────────────

def kept(days, sellers):
    """How many listed sellers are paid, by whom, and how many see a customer twice."""
    listed, cust = addresses(sellers), customers(days)
    if len(days) < 6 or len(listed) < 500:
        return None
    paid = {s for _d, es in days for _w, s, _n, _u in es}
    a = sum(1 for w in listed if w in paid)
    b = sum(1 for w in listed if cust.get(w))
    c = sum(1 for w in listed if any(len(d) > 1 for d in cust.get(w, {}).values()))
    if not (a > 1.5 * b and b > 1.5 * c and c / len(listed) < 0.3):
        return None
    return ("Most listed sellers get paid. Few keep a customer.",
            "The addresses below are paid into %s wallets on Base. Over %s days, %s of them (%d%%) received a payment. Without the "
            "wallets that pay %d or more sellers, it is %s (%d%%). %s (%d%%) had a customer who paid on a second day."
            % (num(len(listed)), word(len(days)), num(a), pct(a, len(listed)), pf.BROAD, num(b), pct(b, len(listed)),
               num(c), pct(c, len(listed))),
            "Being listed is enough to be tried, because some programs call everything on the list. It is not enough to be used. The "
            "number of sellers paid is therefore a poor measure of how many have a business.",
            "One wallet can collect for several sellers. The public list may leave out sellers, and sellers paid only on other "
            "chains are not counted. Some sellers may be on the list because they were paid, and not the other way round.")


# ── buyers ───────────────────────────────────────────────────────────────

def few_buy(days):
    """How much of a day's buying is done by its ten busiest wallets."""
    got = []
    for day, es in days:
        n = collections.Counter()
        for w, _s, k, _u in es:
            n[w] += k
        got.append((day, sum(v for _w, v in n.most_common(10)) / sum(n.values()), len(n), statistics.median(n.values())))
    if not got or min(x[1] for x in got) < 0.15 or got[-1][2] < 500:
        return None
    day, share, wallets, mid = got[-1]
    low, high = min(x[1] for x in got), max(x[1] for x in got)
    return ("A few wallets make much of the payments.",
            "On %s, ten of the %s paying wallets made %d%% of the payments. The middle wallet made %s.%s"
            % (pf.day_words(day), num(wallets), round(100 * share), "one payment" if mid == 1 else "%s payments" % word(int(mid)),
               " Over the %s days we have, the ten busiest made between %d%% and %d%%." % (word(len(got)), round(100 * low), round(100 * high))
               if len(got) >= 3 else ""),
            "The daily total depends heavily on a few very active wallets. It can rise or fall by a large amount while "
            "nearly all buyers do the same as the day before.",
            "One operator may run several of the busy wallets, which would make the concentration higher than this.")


def baskets(es, kind):
    """The different sets of sellers bought together by wallets paying 2 to BROAD - 1 sellers; wallets with the same set count once."""
    by = collections.defaultdict(set)
    for w, s, _n, _u in es:
        if s in kind:
            by[w].add(s)
    return sorted({tuple(sorted(ss)) for ss in by.values() if 2 <= len(ss) < pf.BROAD})


def alike(links, kind):
    """Of all pairs of sellers bought by the same wallet, the share in one category."""
    by, same, pairs = collections.defaultdict(list), 0, 0
    for w, s in links:
        by[w].append(kind[s])
    for cs in by.values():
        pairs += len(cs) * (len(cs) - 1)
        same += sum(v * (v - 1) for v in collections.Counter(cs).values())
    return same / pairs if pairs else 0


def mixture(days, kind):
    """Wallets that use several sellers: do they keep to one kind of service? kind: {seller wallet: category}."""
    got = []
    for _day, es in days:
        sets, rnd = baskets(es, kind), random.Random(7)
        if len(sets) < 40:
            return None
        links = [(i, s) for i, ss in enumerate(sets) for s in ss]
        got.append((len(sets), alike(links, kind), pf.mean([alike(pf.rewired(links, rnd), kind) for _ in range(10)])))
    if len(got) < 3 or any(abs(real - chance) > 0.06 for _n, real, chance in got):
        return None
    n, real, chance = got[-1]
    gap = max(abs(r - c) for _n, r, c in got)
    return ("Wallets that use several services show little sign of a specialty.",
            "We took every pair of sellers paid by the same wallet on %s. %d%% of the pairs were in the same category. If the same "
            "purchases were spread at random, it would be about %d%%. On all %s days the two differed by %d points or less."
            % (pf.day_words(days[-1][0]), round(100 * real), round(100 * chance), word(len(got)), -(-100 * gap // 1)),
            "We expected wallets with a job to buy related services, and did not find it. Either most of these wallets are still "
            "trying things out, or one task draws on very different services.",
            "Categories come from each seller’s own short description and are broad. Wallets with the same set of sellers are counted "
            "once, so this rests on %s different sets that day." % num(n))


# ── operators ────────────────────────────────────────────────────────────

def spread(days, sellers):
    """Operators with very many addresses, and how many customers those addresses bring."""
    listed, cust = addresses(sellers), customers(days)
    big = [w for w, hs in listed.items() if len(hs) >= MANY]
    total, all_c = sum(len(h) for h in listed.values()), sum(len(cust.get(w, {})) for w in listed)
    held, got = sum(len(listed[w]) for w in big), sum(len(cust.get(w, {})) for w in big)
    if len(big) < 3 or not all_c or held / total < 0.1 or got / all_c > 0.25 * held / total:
        return None
    share = 100 * got / all_c
    return ("The operators with the most addresses have few customers.",
            "%s wallets each collect for %d or more addresses. Together they hold %s addresses, %d%% of the list. Over %s days they had "
            "%s customers, %s of the total. If every address drew customers equally, it would be %d%%."
            % (word(len(big)).capitalize(), MANY, num(held), pct(held, total), word(len(days)), num(got),
               "less than 1%" if share < 1 else "%d%%" % round(share), pct(held, total)),
            "Creating an address costs an agent almost nothing, so the length of the list mostly measures how many were created. "
            "Growth in the number of listed sellers is not growth in trade.",
            "A customer here is a wallet that paid the operator and paid fewer than %d sellers in all. A wallet that collects for "
            "many addresses can be a platform serving separate businesses." % pf.BROAD)


# ── prices ───────────────────────────────────────────────────────────────

def money(x):
    return "$%s" % (("%.4f" % x).rstrip("0").rstrip(".") if x < 1 else "{:,.2f}".format(x))


def listing(xs):
    return ", ".join(xs[:-1]) + " or " + xs[-1]


def round_prices(sellers, category):
    """Most sellers choose one of five prices, in every category. category(host, row) -> its name."""
    prices, by = collections.Counter(), collections.defaultdict(list)
    for host, s in sellers.items():
        if s.get("price_med"):
            prices[float(s["price_med"])] += 1
            by[category(host, s)].append(float(s["price_med"]))
    total = sum(prices.values())
    five = [p for p, _n in prices.most_common(5)]
    if total < 500 or len(prices) < 20:
        return None
    each = [sum(p in five for p in ps) / len(ps) for ps in by.values() if len(ps) >= 30]
    share = sum(prices[p] for p in five) / total
    if share < 0.55 or len(each) < 3 or min(each) < 0.5:
        return None
    return ("Most sellers choose one of five prices, whatever they sell.",
            "%d%% of the %s sellers with a price charge %s a call. These are five of the %s different prices in use. In every category with 30 "
            "or more sellers, the same five cover at least %d%%."
            % (round(100 * share), num(total), listing([money(p) for p in sorted(five)]), num(len(prices)), int(100 * min(each))),
            "The prices look like a convention more than a calculation. If each followed what the call costs or is worth, we would "
            "expect them to differ more between a web search and a check on a crypto token.",
            "A seller with several prices is counted at the middle one. An operator with many addresses is counted once for each.")


def price_matters(days, sellers):
    """Are sellers below the middle price paid more often than those above it? Trying wallets are left out."""
    listed, cust = addresses(sellers), customers(days)
    at = {}
    for w, hs in listed.items():
        ps = [float(sellers[h]["price_med"]) for h in hs if sellers[h].get("price_med")]
        if ps:
            at[w] = statistics.median_low(ps)
    if len(at) < 500 or len(days) < 6:
        return None
    mid = statistics.median(at.values())
    low, high = [bool(cust.get(w)) for w, p in at.items() if p < mid], [bool(cust.get(w)) for w, p in at.items() if p > mid]
    if len(low) < 100 or len(high) < 100:
        return None
    a, b = sum(low) / len(low), sum(high) / len(high)
    pool, rnd, over = sorted(low + high), random.Random(7), 0
    for _ in range(1000):
        rnd.shuffle(pool)
        x, y = pool[:len(low)], pool[len(low):]
        over += abs(sum(x) / len(x) - sum(y) / len(y)) >= abs(a - b)
    if over < 100:                                     # a gap this large is rare by chance: then this is not the finding
        return None
    return ("Cheaper sellers are no more likely to have a customer.",
            "The middle price is %s a call. Over %s days, %d%% of the sellers below it had a customer, and %d%% of those above it. When we "
            "shuffled the customers among the same sellers, a gap this large appeared in %d%% of 1,000 tries."
            % (money(mid), word(len(days)), round(100 * a), round(100 * b), round(over / 10)),
            "At these amounts price does not appear to decide whether a seller is used. That would fit buyers that pay what is asked "
            "without comparing.",
            "This asks whether a seller had any customer, not how many, and compares very different services. A seller here is one "
            "receiving wallet. Wallets that pay %d or more sellers are not counted as customers." % pf.BROAD)


# ── hosting and rails ────────────────────────────────────────────────────

def unplaced(d):
    """Most seller servers cannot be placed. d: where_hosted.where_data()."""
    hosts, hidden = d["hosts"], d["behind_cdn"]
    if not d.get("have_db") or hosts < 100 or hidden / hosts < 0.5:
        return None
    name, n = next(iter(d["cdn"].items()))
    return ("Most sellers cannot be placed in a country.",
            "%s of %s sellers (%d%%) answer from a delivery network, which shows its own address and not the server’s. %s alone "
            "fronts %s of them. We could place %s."
            % (num(hidden), num(hosts), pct(hidden, hosts), name, num(n), num(d["placed"])),
            "From outside, the agent economy has almost no visible geography. What does show is dependence: an outage or a rule "
            "change at one delivery company would reach many sellers at once.",
            "The map covers only the sellers we could place, so it does not show where most sellers are. A server’s country is often "
            "that of a cloud region, not of the people who run it.")


def unseen(rails, readable):
    """Most rails publish a figure nobody outside can check. readable: the number the Atlas reads."""
    own = sum(1 for r in rails if r["claim"]["self_reported"])
    hidden = sum(1 for r in rails if r["we_see"] == "no")
    if len(rails) < 5 or hidden / len(rails) <= 0.5:
        return None
    return ("Most of the ways agents pay cannot be counted from outside.",
            "We follow %s payment systems. %s settle where no outsider can see the payments. We read %s. For %s of the %s, the figure "
            "we show comes from the company that runs the system."
            % (word(len(rails)) if len(rails) <= 10 else num(len(rails)), word(hidden).capitalize(), word(readable), word(own),
               word(len(rails)) if len(rails) <= 10 else num(len(rails))),
            "A statement about the size of agent commerce is mostly a statement by the companies that sell it. What we can count "
            "ourselves is a small part, and we do not know whether the rest behaves the same way.",
            "We chose which systems to follow, and there are others. A figure that cannot be checked is not necessarily wrong.")
