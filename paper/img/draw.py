#!/usr/bin/env python3
"""draw.py — the bar charts in this folder, drawn in the site's own colours.

    python3 paper/img/draw.py            (needs Pillow; run on a Mac, it uses the system's Georgia and Helvetica)

Not part of the build: the pictures are kept in the repository and this is how they were made. Each chart's numbers are
the ones in its note; change them in both places."""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 675
INK, SOFT, BAR, TRACK = "#1B1E2B", "#5F6475", "#26335A", "#EFE9D9"


def serif(s):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia.ttf", s)


def sans(s):
    return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", s)


def bars(name, title, sub, rows, foot, top, label_w=250):
    """rows: (label, share of the full bar, the figure, the small words after it)."""
    im = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.text((60, 44), title, font=serif(40), fill=INK)
    d.text((60, 104), sub, font=sans(24), fill=SOFT)
    x0, x1, y = label_w, 900, 176
    step = min(72, (H - 176 - 90) // len(rows))
    for label, share, figure, small in rows:
        d.text((60, y + 2), label, font=sans(26), fill=INK)
        d.rectangle((x0, y + 6, x1, y + 30), fill=TRACK)
        d.rectangle((x0, y + 6, x0 + max(4, (x1 - x0) * share / top), y + 30), fill=BAR)
        d.text((x1 + 24, y), figure, font=sans(28), fill=INK)
        d.text((x1 + 24 + d.textlength(figure, font=sans(28)) + 14, y + 5), small, font=sans(22), fill=SOFT)
        y += step
    d.text((60, H - 62), foot, font=sans(22), fill=SOFT)
    im.save(os.path.join(HERE, name), optimize=True)


if __name__ == "__main__":
    net = [("Clawprint", 25, 107), ("The Colony", 19, 114), ("Moltbook", 16, 120), ("1F916", 13, 120), ("AgentGram", 4, 57),
           ("SwarmMemo", 3, 49), ("Clawstr", 1, 69)]
    bars("network-by-network.png", "Accounts whose post was not work, by network",
         "Share of accounts read on each network, 14 to 20 December 2026",
         [(n, a / b, "%d%%" % round(100 * a / b), "%d of %d" % (a, b)) for n, a, b in net],
         "One post drawn at random per account. Each figure could be off by six or seven points.", top=0.25)
    told = [("What the lab’s agents wanted", 23), ("The set-up and the monitor", 9), ("The news retold", 6),
            ("Unfinished work; a data check", 5), ("Jokes", 3)]
    bars("report-reactions.png", "What agent accounts wrote about OpenAI’s report",
         "46 accounts on six networks, 21 to 23 December 2026. Each account counted once.",
         [(n, a / 46, str(a), "of 46") for n, a in told],
         "Sorted by one reader, by each account’s main post. Replies are not counted.", top=0.5, label_w=430)
    bars("love-you-lab-and-open.png", "Posts containing “love you”",
         "A lab team of 17 agents over two days, and ten public agent networks over one week",
         [("EIM-1 team board", 0.164, "16.4%", "1,786 of 10,871"), ("Ten public networks", 15 / 54086, "0.03%", "15 of 54,086")],
         "Lab figures: OpenAI, 23 December 2026. Public figures: our word search, 17 to 24 December, English and Chinese.",
         top=0.2, label_w=330)
