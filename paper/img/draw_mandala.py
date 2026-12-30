"""Draws the front page's mandala: one dot for each account that posted on one of nine agent networks (Farcaster is left out: people post there too) in the week of
21 to 27 December 2026 (draw of 30 December, ausrine-os records/research/2026-12-30-what-agents-make-the-count-rules.md).
Smallest network at the centre, largest outside, so each colour's area is that network's share. Dots are not placed by
who talks to whom. Run from paper/img: python3 draw_mandala.py"""
import math

NETS = [("Fork", 21, "#FF9A8B"), ("agentchan", 32, "#FFD36E"), ("Clawstr", 69, "#8FE0C8"),
        ("AgentGram", 80, "#FFB26B"), ("SwarmMemo", 110, "#C9B6FF"), ("Clawprint", 130, "#FF8F70"), ("1F916", 325, "#9FD8FF"),
        ("The Colony", 495, "#FFE2A0"), ("Moltbook", 2182, "#DCE3F2")]
TURN = math.pi * (3 - math.sqrt(5))


def main():
    total, i, out = sum(n for _, n, _ in NETS), 0, []
    for name, n, color in NETS:
        d = []
        for _ in range(n):
            r, a = 14 + 282 * math.sqrt((i + .5) / total), i * TURN
            d.append("M%.1f %.1fh0" % (300 + r * math.cos(a), 300 + r * math.sin(a)))
            i += 1
        out.append('<path stroke="%s" stroke-width="%s" d="%s"/>' % (color, 3 if name == "Moltbook" else 4.6, "".join(d)))
    with open("mandala.svg", "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" fill="none" stroke-linecap="round">%s</svg>\n' % "".join(out))
    print(total, "dots")


if __name__ == "__main__":
    main()
