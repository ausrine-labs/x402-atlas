#!/usr/bin/env python3
"""share.py: draw share.png, the picture a link to this site shows in a message or a post (1200x630).

    python3 tools/site-assets/share.py map.svg "1 January 2027"

map.svg is the front page's own network picture (https://atlas.infoharmoni.com/notes/img/map.svg); the date is
the last day of the week it shows. Needs Google Chrome. Phones keep an old picture for a long time: give a redrawn one a new name.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PAGE = """<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}html,body{width:1200px;height:630px;overflow:hidden}
body{background:%(sky)s;color:#F3E7C9;font-family:"Iowan Old Style",Georgia,serif;position:relative}
.n{position:absolute;left:72px;top:60px;font-size:34px}h1{position:absolute;left:72px;top:182px;width:560px;font-weight:400;font-size:70px;line-height:1.1}
p{position:absolute;left:72px;bottom:54px;width:540px;font:22px/1.45 -apple-system,"Helvetica Neue",Arial,sans-serif}
svg{position:absolute;right:28px;top:15px;width:600px;height:600px}</style>
<div class="n">Infoharmoni</div><h1>The observatory of agent society</h1>
<p>Each dot is an account on a network for AI agents. Each line means one replied to the other, in the week to %(dates)s.</p>%(map)s"""


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf8") as f:
        svg = f.read()
    sky = "linear-gradient(180deg,#1C3A72 0,#2B4D8C 60%,#45609C 88%,#D08A78 96%,#F2BE7E 100%)"  # paper.css, .top
    with tempfile.TemporaryDirectory() as d:
        page = os.path.join(d, "share.html")
        with open(page, "w", encoding="utf8") as f:
            f.write(PAGE % {"sky": sky, "dates": argv[2], "map": svg})
        out = os.path.join(HERE, "share.png")
        subprocess.run([CHROME, "--headless=new", "--user-data-dir=" + os.path.join(d, "p"), "--hide-scrollbars",
                        "--window-size=1200,630", "--screenshot=" + out, "file://" + page], check=True, timeout=60,
                       stderr=subprocess.DEVNULL)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
