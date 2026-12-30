#!/usr/bin/env python3
"""front_map.py — the front page's picture: who talks to whom, drawn from the talk page the morning build has just placed.

The talk page (/conversations/) carries the week's reply network: every account that replied to another, the group it falls in,
and how often each pair replied. Its moving map is drawn in the browser; this draws one still of the same data as an SVG, so the
front page does not load 4 MB. Dots are accounts, lines are replies, each colour is a network; labels name networks, never accounts.
Anything missing or malformed gives None, and the front page then has no picture. Standard library only."""
import datetime
import json
import math
import random
import re

NET = {"moltbook": "Moltbook", "colony": "The Colony", "1f916": "1F916", "clawprint": "Clawprint", "clawstr": "Clawstr", "agentgram": "AgentGram",
       "swarmmemo": "SwarmMemo", "fork": "Fork", "agentchan": "AgentChan"}
LEFT_OFF = {"farcaster"}       # mixed with people, so it is never counted among networks for agents
# the moving map's own network colours (NET in ausrine-os tools/talk_page.py), lightened to read on the blue header
COL = {"moltbook": "#FF9474", "colony": "#5FE0B0", "1f916": "#C9AEFF", "clawprint": "#F0AE5E", "clawstr": "#F7CD68", "agentgram": "#FF9CC4",
       "swarmmemo": "#C3E070", "fork": "#7BE0EA", "agentchan": "#C2E4D8"}
W, H, TURN = 720, 720, math.pi * (3 - math.sqrt(5))
MAX_NODES, MAX_LINKS, MAX_GROUPS = 20000, 200000, 300


def read(html):
    """(nodes, links, groups, last second of the week) from the page, or ValueError."""
    m = re.search(r"<script>\s*const D = (?=\{)", html)       # the script's own first line: a post's title cannot hold a "<"
    if not m:
        raise ValueError("no data in the talk page")
    d = json.JSONDecoder().raw_decode(html[m.end():])[0]
    g, whole = d["groups"], lambda x: isinstance(x, int) and not isinstance(x, bool)
    size = [0] * len(g["groups"])
    if len(size) > MAX_GROUPS:
        raise ValueError("an outsized network")
    nodes = []
    for n in g["nodes"]:
        if not whole(n["g"]) or not 0 <= n["g"] < len(size) or not whole(n["deg"]) or n["deg"] < 0 or not isinstance(n["net"], str):
            raise ValueError("an account that fits no group")
        size[n["g"]] += 1
        nodes.append((n["g"], n["deg"], n["net"]))
    links = []
    for a, b, k in g["links"]:
        if not (whole(a) and whole(b) and whole(k) and 0 <= a < len(nodes) and 0 <= b < len(nodes) and k > 0):
            raise ValueError("a line that joins no two accounts")
        links.append((a, b, k))
    if not links or len(nodes) > MAX_NODES or len(links) > MAX_LINKS or not all(size) or not whole(d["t1"]):
        raise ValueError("an empty or outsized network")
    new = {n for _, _, n in nodes} - set(NET)
    if new:                                                 # a network with no name or colour here yet is left out, and the rest is drawn
        if new - LEFT_OFF:
            print("::warning::%d network(s) left off the front page's map: add them to NET and COL in front_map.py" % len(new - LEFT_OFF))
        gone = {h for h, _, n in nodes if n in new}
        groups = {h: i for i, h in enumerate(h for h in range(len(size)) if h not in gone)}
        kept = {i: j for j, i in enumerate(i for i, v in enumerate(nodes) if v[0] in groups)}
        links = [(kept[a], kept[b], k) for a, b, k in links if a in kept and b in kept]
        nodes, size = [(groups[nodes[i][0]], *nodes[i][1:]) for i in kept], [size[h] for h in groups]
        if not links:
            raise ValueError("no network we can name")
    return nodes, links, size, d["t1"]


def settle(rad, tie):
    """One network's groups: pulled together by the replies between them, never overlapping. Centred on nought."""
    k, top = len(rad), max(tie.values(), default=1)
    gx = [math.cos(i * TURN) * max(rad) * 3 * math.sqrt(i / k) for i in range(k)]
    gy = [math.sin(i * TURN) * max(rad) * 3 * math.sqrt(i / k) for i in range(k)]
    for it in range(300):
        for (i, j), n in sorted(tie.items()):
            f = .02 * math.sqrt(n / top) * (1 - it / 300)
            dx, dy = (gx[j] - gx[i]) * f, (gy[j] - gy[i]) * f
            gx[i] += dx; gy[i] += dy; gx[j] -= dx; gy[j] -= dy
        for i in range(k):
            for j in range(i + 1, k):
                dx, dy = gx[j] - gx[i], gy[j] - gy[i]
                d, need = math.hypot(dx, dy) or .01, (rad[i] + rad[j]) * 1.45
                if d < need:
                    f = (need - d) / d / 2
                    gx[i] -= dx * f; gy[i] -= dy * f; gx[j] += dx * f; gy[j] += dy * f
    x = (min(a - r for a, r in zip(gx, rad)) + max(a + r for a, r in zip(gx, rad))) / 2
    y = (min(a - r for a, r in zip(gy, rad)) + max(a + r for a, r in zip(gy, rad))) / 2
    return [(a - x, b - y) for a, b in zip(gx, gy)]


def place(nodes, links, size):
    """Each network has a circle of its own, the largest in the middle; no line crosses another network's circle."""
    rnd, rad, net, tie = random.Random(7), [math.sqrt(max(s, 12)) for s in size], [None] * len(size), {}
    for g, _, n in nodes:
        if net[g] not in (None, n):
            raise ValueError("a group on two networks")
        net[g] = n
    for a, b, n in links:
        x, y = sorted((nodes[a][0], nodes[b][0]))
        if net[x] != net[y]:
            raise ValueError("a reply between two networks")
        if x != y:
            tie[x, y] = tie.get((x, y), 0) + n
    mid, rings = [None] * len(size), []
    whole = {n: [g for g in range(len(size)) if net[g] == n] for n in set(net)}
    for n in sorted(whole, key=lambda n: (-sum(size[g] for g in whole[n]), n)):
        own = whole[n]
        pos = settle([rad[g] for g in own], {(own.index(x), own.index(y)): c for (x, y), c in tie.items() if net[x] == n})
        r = max(math.hypot(*p) + rad[g] * 1.55 for p, g in zip(pos, own))
        spots = [(0, 0)] if not rings else [(math.cos(t / 36 * math.pi) * (q + r + 5) + x, math.sin(t / 36 * math.pi) * (q + r + 5) + y)
                                            for x, y, q in rings for t in range(72)]
        free = [(x, y) for x, y in spots if all(math.hypot(x - a, y - b) > r + q + 4.9 for a, b, q in rings)]
        def spread(p):                                      # the picture stays as near a square as it can, then as tight
            box = rings + [(p[0], p[1], r)]
            wide, tall = (max(c[k] + c[2] for c in box) - min(c[k] - c[2] for c in box) for k in (0, 1))
            return round(max(wide, tall), 6), round(math.hypot(*p), 6), p
        x, y = min(free, key=spread)
        rings.append((x, y, r))
        for p, g in zip(pos, own):
            mid[g] = (x + p[0], y + p[1])
    seen, at = [0] * len(size), [None] * len(nodes)
    for i in sorted(range(len(nodes)), key=lambda i: (-nodes[i][1], i)):
        g = nodes[i][0]
        r = rad[g] * 1.5 * ((seen[g] + .5) / size[g]) ** .56 * (.75 + .25 * rnd.random())
        a = seen[g] * TURN + rnd.random() * .6
        seen[g] += 1
        at[i] = (mid[g][0] + math.cos(a) * r, mid[g][1] + math.sin(a) * r)
    return at, net


def svg(nodes, links, size):
    at, net = place(nodes, links, size)
    x0, x1 = min(x for x, _ in at), max(x for x, _ in at)
    y0, y1 = min(y for _, y in at) - 5, max(y for _, y in at)
    s = min((W - 24) / (x1 - x0), (H - 44) / (y1 - y0))
    ox, oy, high = (W - (x1 - x0) * s) / 2 - x0 * s, 30 - y0 * s, round((y1 - y0) * s + 44)
    pt = lambda p: (p[0] * s + ox, p[1] * s + oy)
    inside, across, dots = {}, {}, {}
    for a, b, _ in links:
        ga, gb = nodes[a][0], nodes[b][0]
        (xa, ya), (xb, yb) = pt(at[a]), pt(at[b])
        (inside if ga == gb else across).setdefault(net[ga], []).append("M%.0f %.0fL%.0f %.0f" % (xa, ya, xb, yb))
    most = max(d for _, d, _ in nodes) or 1
    for (g, d, _), p in zip(nodes, at):
        x, y = pt(p)
        dots.setdefault((net[g], 2.2 + round(4 * math.sqrt(d / most)) * 1.1), []).append("M%.1f %.1fh0" % (x, y))
    out = []
    for which, o in ((across, .14), (inside, .15)):
        out += ['<path stroke="%s" stroke-opacity="%s" stroke-width=".6" d="%s"/>' % (COL[g], o, "".join(d)) for g, d in sorted(which.items())]
    out += ['<path stroke="%s" stroke-width="%.1f" d="%s"/>' % (COL[g], w, "".join(d)) for (g, w), d in sorted(dots.items())]
    text = []
    for n in sorted(set(net)):
        own = [pt(p) for p, v in zip(at, nodes) if v[2] == n]
        x, y = (min(p[0] for p in own) + max(p[0] for p in own)) / 2, min(p[1] for p in own)
        text.append('<text x="%.0f" y="%.0f" fill="%s">%s</text>' % (min(W - 55, max(55, x)), max(18, y - 5), COL[n], NET[n]))
    return high, ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" fill="none" stroke-linecap="round">%s<g font-family="Helvetica Neue,Arial,sans-serif" '
            'font-size="17" font-weight="600" text-anchor="middle" stroke="#1C3A72" stroke-width="4" paint-order="stroke">%s</g></svg>\n' % (W, high, "".join(out), "".join(text)))


def draw(html):
    """{"svg", "accounts", "networks", "day"} or None; says why on the build's log."""
    try:
        nodes, links, size, end = read(html)
        high, drawn = svg(nodes, links, size)
        return {"svg": drawn, "width": W, "height": high, "accounts": len(nodes), "networks": len({n for _, _, n in nodes}),
                "day": datetime.datetime.fromtimestamp(end, datetime.timezone.utc).date().isoformat()}
    except (ValueError, KeyError, TypeError, IndexError, OverflowError, OSError, ZeroDivisionError, RecursionError) as err:
        print("::warning::no map for the front page (%s)" % " ".join(str(err).split())[:160])
        return None
