#!/usr/bin/env python3
# Copied from the Aušrinė lab (commit 57f6739). Edit it there, not here.
"""atlas_style.py — the one look of the Infoharmoni Atlas: stylesheet, header, footer.

Every page the site build writes carries the same three things, written here once:
the stylesheet (/atlas.css, the palette as CSS variables), the header (logo mark,
the name from market.BRAND, the x402 and Base chips, a search box, the nav) and the
footer (company columns, the small print). The reference is design/DESIGN.md and the
boards beside it: white paper, sellers emerald, wallets and buyers amber, Instrument
Sans for words and IBM Plex Mono for numbers, dates, addresses and labels.

HEAD takes %(title)s %(desc)s %(canon)s %(css)s %(root)s; FOOT takes %(root)s
%(issue)s %(as_of)s %(n)s. Standard library only.
"""

import html
import re
import urllib.parse

import market

EMAIL = "ausrine@infoharmoni.com"
X_HANDLE = "ausrine_ai"
FONTS = ("https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700"
         "&family=IBM+Plex+Mono:wght@400;500;600&display=swap")

# The palette, as Vilija chose it (Palette board, option A, on white).
PALETTE = {
    "paper": "#06080F", "panel": "#0C1224", "rule": "#262B3D", "rule-soft": "#171B2A",
    "ink": "#F3E7C9", "ink-2": "#D5CDB8", "muted": "#9A9FB0", "faint": "#6B7186", "under": "#4A5068",
    "seller": "#5FD3A6", "seller-ink": "#8FE3C2", "seller-soft": "#10281F",
    "buyer": "#E0A93B", "buyer-ink": "#F0C46A", "buyer-soft": "#2A2110",
}

# The daily card for X is drawn on white paper with the older inks; it does not follow the site into the night.
CARD_PALETTE = {
    "paper": "#FFFFFF", "panel": "#F5F4EF", "rule": "#E7E5DF", "rule-soft": "#F0EEE8",
    "ink": "#102A23", "ink-2": "#3A4A43", "muted": "#66645A", "faint": "#A39E8C", "under": "#D6D3CA",
    "seller": "#0B7A55", "seller-ink": "#0B5A40", "seller-soft": "#E6F4EE",
    "buyer": "#E0A93B", "buyer-ink": "#8A6417", "buyer-soft": "#F7EBD2",
}

# The mark: a ring, two sellers (emerald) and a wallet (amber), and the money between them.
LOGO = ('<svg class="logo" width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" focusable="false">'
        # the Ausrine star alone on the night: thin rays, a dark eye at its heart (Vilija's choice, 9 Dec 2026)
        '<polygon points="14.00,0.40 15.26,10.95 20.08,7.92 17.05,12.74 27.60,14.00 17.05,15.26 20.08,20.08 15.26,17.05 14.00,27.60 12.74,17.05 7.92,20.08 10.95,15.26 0.40,14.00 10.95,12.74 7.92,7.92 12.74,10.95" fill="#F3E7C9"/><circle cx="14" cy="14" r="1.25" fill="#06080F"/></svg>')
# kept apart so the lockup can change without the mark
LOCKUP = ('<span class="bname">%s</span><span class="vh">&nbsp;</span><span class="bsep" aria-hidden="true"></span>'
          '<span class="bprod">%s</span>' % (market.COMPANY, market.PRODUCT))
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28"><title>' + market.COMPANY + '</title>'
           '<rect width="28" height="28" rx="6" fill="#06080F"/><polygon points="14.00,0.40 15.26,10.95 20.08,7.92 17.05,12.74 27.60,14.00 17.05,15.26 20.08,20.08 15.26,17.05 14.00,27.60 12.74,17.05 7.92,20.08 10.95,15.26 0.40,14.00 10.95,12.74 7.92,7.92 12.74,10.95" fill="#F3E7C9"/><circle cx="14" cy="14" r="1.25" fill="#06080F"/></svg>')

CSS = """:root{color-scheme:dark;
--paper:#06080F;--panel:#0C1224;--rule:#262B3D;--rule-soft:#171B2A;--ink:#F3E7C9;--ink-2:#D5CDB8;--muted:#9A9FB0;--faint:#6B7186;--under:#4A5068;
--seller:#5FD3A6;--seller-ink:#8FE3C2;--seller-soft:#10281F;--buyer:#E0A93B;--buyer-ink:#F0C46A;--buyer-soft:#2A2110;
--up:#5FD3A6;--down:#FF8A75;--acc:#FF7A45;
--sans:"Instrument Sans",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
--mono:"IBM Plex Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;
--gutter:clamp(16px,4.4vw,64px);--max:1312px;--radius:10px}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--under);text-underline-offset:3px}
a:hover{text-decoration-color:var(--ink)}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid var(--seller);outline-offset:2px}
img,svg{max-width:100%}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip{position:absolute;left:-9999px;top:8px;background:var(--ink);color:#fff;padding:8px 12px;border-radius:6px;z-index:9}.skip:focus{left:12px}
/* header */
header.site{border-bottom:1px solid var(--rule);background:var(--paper)}
.hbar{max-width:calc(var(--max) + 2*var(--gutter));margin:0 auto;padding:14px var(--gutter);display:flex;flex-wrap:wrap;align-items:center;gap:12px 24px}
a.brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;color:var(--ink)}
.brand svg.logo{width:34px;height:34px}
.brand .bname{font:600 21px/1.1 var(--sans);letter-spacing:-.02em;white-space:nowrap}
.brand .bsep{width:1px;height:20px;background:var(--under);margin:0 2px}.brand .bprod{font:500 21px/1.1 var(--sans);letter-spacing:-.01em;color:var(--ink-2);white-space:nowrap}
form.hsearch{flex:1 1 260px;max-width:400px;margin:0}
form.hsearch input{width:100%;height:40px;padding:0 14px;font:15px var(--sans);color:var(--ink);background:var(--panel);border:1px solid var(--rule);border-radius:8px}
nav.main{display:flex;flex-wrap:wrap;gap:4px 18px;margin-left:auto;font-size:15px;font-weight:500}
nav.main a{text-decoration:none;color:var(--ink);padding:4px 0;white-space:nowrap}
nav.main a:hover{text-decoration:underline;text-decoration-color:var(--ink)}
nav.main a.pro{padding:4px 12px;border-radius:8px;background:var(--ink);color:#fff}
nav.main a.pro:hover{text-decoration:none;background:var(--seller-ink)}
nav.main{align-items:center}nav.main a[aria-current]{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:7px;text-decoration-color:var(--acc)}
nav.row{border-top:1px solid var(--rule)}nav.row>div{max-width:calc(var(--max) + 2*var(--gutter));margin:0 auto;padding:0 var(--gutter);display:flex;gap:22px;overflow-x:auto;scrollbar-width:none;font-size:14.5px}
nav.row a{flex:none;padding:11px 0;color:var(--ink-2);text-decoration:none;border-bottom:2px solid transparent}nav.row a:hover{color:var(--ink)}nav.row a[aria-current]{color:var(--ink);border-color:var(--acc)}
/* page frame */
main{display:block;max-width:calc(var(--max) + 2*var(--gutter));margin:0 auto;padding:0 var(--gutter)}
h1{font:600 clamp(32px,5.4vw,60px)/1.04 var(--sans);letter-spacing:-.035em;margin:40px 0 12px;overflow-wrap:anywhere;max-width:22ch;text-wrap:balance}
h1 code{font:500 .78em/1.1 var(--mono);background:none;padding:0;letter-spacing:-.02em}
h2{font:600 clamp(24px,2.6vw,32px)/1.15 var(--sans);letter-spacing:-.025em;margin:56px 0 14px;text-wrap:balance}
h3{font:600 18px/1.3 var(--sans);letter-spacing:-.01em;margin:0 0 6px}
p{max-width:72ch}
.eyebrow{display:block;font:500 12px/1.4 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--seller);margin:40px 0 0}
.eyebrow+h1,.eyebrow+h2,.eyebrow+.section-head h2{margin-top:10px}
.oneline{font:500 clamp(18px,1.9vw,22px)/1.45 var(--sans);color:var(--ink);max-width:40ch;margin:18px 0 0}
.sells{font:400 clamp(17px,1.6vw,19px)/1.55 var(--sans);color:var(--ink-2);max-width:66ch;overflow-wrap:anywhere}
.muted{color:var(--muted);font-size:15px}
.mono,.num{font-family:var(--mono)}
.crumbs{font:13px/1.4 var(--mono);color:var(--muted);margin:28px 0 0;overflow-wrap:anywhere}.crumbs a{color:var(--muted)}
.dateline{font:500 12px/1.4 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:32px 0 10px}
/* tags and pills */
.tag{display:inline-block;font:500 12px/1.5 var(--mono);border:1px solid var(--rule);border-radius:999px;padding:2px 10px;color:var(--ink-2);margin:0 6px 6px 0;background:var(--paper);white-space:nowrap}
.tag.mark{border-color:var(--seller);color:var(--seller-ink);background:var(--seller-soft)}
.pill{display:inline-block;font:500 12px/1.5 var(--sans);padding:2px 9px;border-radius:999px;white-space:nowrap}
.pill.spread{background:var(--seller-soft);color:var(--seller-ink)}.pill.concentrated,.pill.one-payer{background:var(--buyer-soft);color:var(--buyer-ink)}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;vertical-align:-1px;margin-right:6px}
.dot.seller{background:var(--seller)}.dot.buyer{background:var(--buyer);box-shadow:inset 0 0 0 1px var(--buyer-ink)}
.disclaimer{max-width:70ch;margin-top:4px}
/* number tiles */
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:20px 0 0}
.tile{border:1px solid var(--rule);border-radius:var(--radius);padding:16px 18px;background:var(--paper);min-width:0}
.tile b{display:block;font:500 clamp(22px,2vw,25px)/1.15 var(--mono);letter-spacing:-.01em;margin-bottom:6px;overflow-wrap:anywhere}
.tile span{display:block;color:var(--muted);font-size:13px;line-height:1.45}
.up{color:var(--up)}.down{color:var(--down)}
/* tables */
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.45}
th,td{text-align:left;padding:11px 14px 11px 0;border-bottom:1px solid var(--rule-soft);vertical-align:top}
th{font:500 11px/1.4 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--ink);white-space:nowrap}
td.n,th.n{text-align:right;white-space:nowrap}td.n{font:14px/1.45 var(--mono)}th.n+th,td.n+td{padding-left:18px}
td.h{overflow-wrap:anywhere;min-width:140px;font-weight:600}tr:hover td{background:#FAF9F5}
code{font:13.5px/1.4 var(--mono);background:var(--panel);border-radius:4px;padding:1px 5px;overflow-wrap:anywhere;color:var(--ink)}
a code{text-decoration:none}
pre.code{font:13px/1.6 var(--mono);background:var(--panel);border:1px solid var(--rule);border-radius:var(--radius);padding:16px 18px;overflow-x:auto;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink);margin:12px 0}
pre.code .k{color:var(--seller-ink);font-weight:600}pre.code .c{color:var(--muted)}pre.code .p{color:var(--buyer-ink);font-weight:600}
ul.cav{color:var(--ink-2);font-size:15px;padding-left:20px;max-width:76ch}ul.cav li{margin-bottom:6px}
/* Infoharmoni Square (square.py): member cards and the feed */
.card{border:1px solid var(--rule);border-radius:var(--radius);background:var(--paper);padding:12px 16px;margin:12px 0}.card h3{margin:0 0 4px}.feed{padding-left:18px}.feed li{margin:10px 0}.feed .replies{margin:6px 0 0;padding-left:16px;border-left:2px solid var(--rule)}.vouch{font-size:14px}.now{background:var(--panel);border:1px solid var(--rule);border-radius:var(--radius);padding:10px 14px;font-size:14px}.pill.founding{background:#FFF4D6;border-color:#E0A93B}.pill.proven{background:var(--seller-soft);border-color:var(--seller)}
.sq-hero{padding:8px 0 4px;max-width:780px}.sq-hero h1{font-size:clamp(30px,4.6vw,46px);line-height:1.08;letter-spacing:-.02em;margin:6px 0 10px}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 8px}.cta .btn{display:inline-flex;margin:0;padding:0 20px;border-radius:999px;border:1px solid var(--ink);background:var(--paper);
color:var(--ink);text-decoration:none;font-weight:600}.cta .btn:hover{background:var(--panel);color:var(--ink)}.cta .btn.primary{background:var(--ink);color:var(--paper)}.cta .btn.primary:hover{background:var(--seller-ink)}
.fine{font-size:13.5px}.small-h{font-size:14px;margin:6px 0}
.sq-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0 6px}.sq-stats div{border:1px solid var(--rule);
border-radius:14px;padding:14px 16px;background:var(--paper)}.sq-stats b{display:block;font-size:28px;letter-spacing:-.02em}
.sq-stats span{color:var(--muted);font-size:13.5px}
.sq-grid{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:28px;align-items:start}
.acts{list-style:none;padding:0;margin:8px 0}.act{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--rule-soft)}
.act-h{margin:0}.act-t{margin:3px 0 0;color:var(--ink)}.ago{color:var(--faint);font-size:13px;margin-left:4px}
.av{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;color:#fff;
font-weight:700;font-size:15px;letter-spacing:.02em}.av.sm{width:34px;height:34px;font-size:12.5px}
.src{display:inline-block;font-size:11.5px;padding:1px 7px;border-radius:999px;background:var(--panel);color:var(--muted);vertical-align:2px}
.mtiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;margin:10px 0}.mtile{display:flex;gap:14px;
border:1px solid var(--rule);border-radius:14px;padding:16px;background:var(--paper)}.mtile h3{margin:0 0 4px;font-size:17px}
.mtile p{margin:4px 0}.mtile-b{min-width:0}.mchips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 2px}.mchips span{background:var(--panel);
border-radius:999px;padding:3px 10px;font-size:13px}.vouches{display:flex;align-items:center;gap:0;margin-top:8px;font-size:13px}
.vouches .av{margin-right:-8px;border:2px solid #fff}.vouches span:last-child{margin-left:14px;color:var(--muted)}
.sq-graph{width:100%;height:auto;border:1px solid var(--rule);border-radius:14px;background:var(--panel)}
.sq-graph line.lv{stroke:var(--seller);stroke-width:2}.sq-graph line.lr{stroke:var(--faint);stroke-width:1.2;stroke-dasharray:4 4}
.sq-graph circle.gp{fill:var(--seller)}.sq-graph circle.gu{fill:#fff;stroke:var(--faint);stroke-width:2}
.sq-graph circle.gf{fill:none;stroke:var(--buyer);stroke-width:3}.sq-graph text{font-size:12px;fill:var(--ink);font-family:var(--sans)}
details.howto{margin:26px 0;border-top:1px solid var(--rule);padding-top:12px}details.howto summary{cursor:pointer;font-weight:600}
@media (max-width:760px){.sq-stats{grid-template-columns:1fr 1fr}.sq-grid{grid-template-columns:1fr}}.pill.ask-wait{background:#FDECEA;border-color:#E39A8F}.demand{font-size:14px;color:var(--seller-ink,#0B7A55)}
/* the Board (board.py): the week's money per day, and what each seller sells */
.board td.days{font:12.5px/1.45 var(--mono);white-space:nowrap;color:var(--ink-2)}.board td.sells{min-width:26ch;max-width:44ch;font-size:14px;color:var(--ink-2)}.board td.shape{white-space:nowrap}
/* buttons, boxes, cards */
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:8px;background:var(--ink);color:var(--paper);font:600 15px var(--sans);text-decoration:none;border:1px solid var(--ink);cursor:pointer}
.btn:hover{background:var(--seller-ink);border-color:var(--seller-ink);text-decoration:none}
.btn.ghost{background:var(--paper);color:var(--ink);border-color:var(--rule)}.btn.ghost:hover{border-color:var(--ink);background:var(--paper)}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 0}
.box,.claim{border:1px solid var(--rule);border-radius:12px;padding:20px 22px;background:var(--panel);margin-top:24px}
.claim h3{margin:0 0 6px}.claim p{margin:0 0 6px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:16px}
.card{border:1px solid var(--rule);border-radius:12px;padding:18px 20px;background:var(--paper);min-width:0}
.card h3{margin:0 0 8px}.card p{margin:0 0 8px;font-size:15px;color:var(--ink-2)}
.card .rows a,.card .rows span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rows{display:flex;flex-direction:column;font-size:14px}
.rows>div{display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-top:1px solid var(--rule-soft);min-width:0}
.rows .v{font-family:var(--mono);color:var(--muted);flex:none}
.cols{display:grid;grid-template-columns:minmax(0,1fr);gap:0 48px}
@media (min-width:960px){.cols{grid-template-columns:minmax(0,1fr) 340px}.cols>aside{padding-top:56px}}
.cols>aside .box:first-child{margin-top:0}
.kv{display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:14px;margin:8px 0 0}.kv dt{color:var(--muted)}.kv dd{margin:0;overflow-wrap:anywhere}
.owner{margin-top:8px}.logo-owner{max-width:96px;max-height:96px;border-radius:6px;display:block;margin-bottom:8px}
.olink{display:inline-block;margin-right:14px}
.ident{display:flex;gap:18px;align-items:flex-start}.ident h1{margin-top:6px}
.avatar{flex:none;width:56px;height:56px;border-radius:50%;display:grid;place-items:center;font:600 15px var(--mono);margin-top:40px}
.avatar.buyer{background:var(--buyer-soft);color:var(--buyer-ink);box-shadow:inset 0 0 0 2px var(--buyer)}
.avatar.seller{background:var(--seller-soft);color:var(--seller-ink);box-shadow:inset 0 0 0 2px var(--seller)}
.payers{list-style:none;padding:0;margin:10px 0;max-width:560px}.payers li{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-top:1px solid var(--rule-soft);font-family:var(--mono);font-size:14px}
/* the replay */
.spark{width:100%;height:auto;background:var(--paper);border:1px solid var(--rule);border-radius:var(--radius)}
.spark polyline{fill:none;stroke:var(--seller);stroke-width:2;stroke-linejoin:round}.spark circle{fill:var(--paper);stroke:var(--seller);stroke-width:1.5}
.axis{display:flex;justify-content:space-between;color:var(--muted);font:12px var(--mono);margin-top:6px}
/* search */
.chips{display:flex;flex-wrap:wrap;gap:6px 8px;margin:0 0 6px;max-width:none}
.chip{background:var(--paper);border:1px solid var(--rule);color:var(--ink-2);border-radius:999px;padding:5px 12px;font:14px var(--sans);cursor:pointer;min-height:32px}
.chip:hover{border-color:var(--ink);color:var(--ink)}
input#q{width:100%;background:var(--panel);border:1px solid var(--rule);color:var(--ink);border-radius:8px;padding:0 16px;height:52px;font:17px var(--sans);margin:8px 0 12px}
label.big{display:block;font:600 18px var(--sans);margin:28px 0 0}
#hits h2{font-size:20px;margin:24px 0 6px}
/* home */
.hero{display:grid;grid-template-columns:minmax(0,1fr);gap:8px 48px;align-items:end;padding:8px 0 0}
@media (min-width:960px){.hero{grid-template-columns:minmax(0,8fr) minmax(0,4fr)}}
.hero h1{font-size:clamp(38px,6vw,72px);line-height:1;max-width:14ch;margin-bottom:0}
.hero .sells{margin:0}
.ledger{display:flex;flex-wrap:wrap;gap:6px 28px;padding:11px var(--gutter);background:var(--panel);border-bottom:1px solid var(--rule);font:13px/1.5 var(--mono)}
.ledger .lh{font-weight:600;white-space:nowrap}.ledger span{white-space:nowrap}.ledger .w{color:var(--muted)}.ledger .a{color:var(--faint)}
@media (max-width:700px){.ledger .l:nth-of-type(n+4){display:none}.ledger{gap:4px 18px}}
figure.net{margin:28px 0 0;border:1px solid var(--rule);border-radius:12px;overflow:hidden;background:var(--paper)}
figure.net .fh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px 20px;padding:12px 18px;border-bottom:1px solid var(--rule)}
figure.net .fh .t{font:500 12px/1.4 var(--mono);letter-spacing:.1em;text-transform:uppercase}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;font-size:13px;color:var(--muted);margin:0;max-width:none}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.legend s{display:inline-block;width:18px;height:0;border-top:1.5px solid var(--under);margin-right:6px;vertical-align:4px;text-decoration:none}
figure.net .frame{position:relative;height:clamp(340px,56vh,540px)}
figure.net iframe{display:block;width:100%;height:100%;border:0}
figure.net figcaption{padding:10px 18px;border-top:1px solid var(--rule);font-size:14px;color:var(--muted)}
.section-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px 24px}
.section-head h2{margin-bottom:0}.section-head+*{margin-top:18px}
.band{margin:64px 0 0;border:1px solid var(--rule);border-radius:16px;background:var(--panel);padding:28px clamp(18px,3vw,40px);display:grid;grid-template-columns:minmax(0,1fr);gap:18px 40px;align-items:center}
@media (min-width:900px){.band{grid-template-columns:minmax(0,1fr) auto}}
.band h2{margin:6px 0 6px}.band .price{font:500 40px/1 var(--mono)}.band .price small{font-size:15px;color:var(--muted)}
/* pricing */
.tiers{display:grid;grid-template-columns:repeat(auto-fit,minmax(228px,1fr));gap:16px;margin-top:28px}
.tier{border:1px solid var(--rule);border-radius:14px;padding:24px;display:flex;flex-direction:column;gap:10px;background:var(--paper)}
.tier.feature{border-color:var(--ink);box-shadow:0 1px 0 var(--ink)}
.tier .p{font:500 36px/1.1 var(--mono);letter-spacing:-.02em}.tier .p.word{font:600 30px/1.2 var(--sans);letter-spacing:-.02em}.tier .p small{display:block;margin-top:4px;font:15px var(--sans);color:var(--muted)}
.tier ul{padding-left:18px;margin:4px 0 8px;color:var(--ink-2);font-size:15px}.tier li{margin-bottom:6px}.tier .btn{margin-top:auto;align-self:flex-start}
.coming{display:inline-block;font:500 10.5px/1.5 var(--mono);letter-spacing:.06em;text-transform:uppercase;padding:0 6px;border-radius:999px;background:var(--buyer-soft);color:var(--buyer-ink);vertical-align:1px}
.tier li.soon{color:var(--muted)}
.strip{margin-top:20px;border:1px dashed var(--under);border-radius:12px;padding:14px 18px;display:flex;flex-wrap:wrap;gap:8px 28px;align-items:baseline;font-size:15px}
.strip b{font-family:var(--mono);font-weight:600}
.offers{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px;margin-top:22px}
.offer{border:1px solid var(--rule);border-radius:14px;padding:20px 22px}.offer h3{margin:0}
.offer .p{font:500 32px var(--mono);color:var(--ink);margin:6px 0}.offer ul{padding-left:18px;color:var(--ink-2);font-size:15px}
/* the coverage pages (live, leaders, prices, where): their bodies' own classes */
.cov .seller,.cov .seller a{color:var(--seller-ink)}.cov .wallet,.cov .wallet a{color:var(--buyer-ink)}
.cov .num{font-family:var(--mono);font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.cov .dated,.cov .addr,.cov time,.asof .dated{font-family:var(--mono)}.cov .wrap{overflow-x:auto;max-width:100%}
.cov .notice{background:var(--panel);border:1px solid var(--rule);padding:12px 14px;border-radius:var(--radius)}
.cov svg{width:100%;height:auto;display:block;background:var(--panel);border:1px solid var(--rule);border-radius:var(--radius)}
.cov h1{margin-top:40px}.cov h2{font-size:clamp(20px,2.2vw,26px);margin:40px 0 10px}.asof{margin-top:40px;font-size:13px}
/* the home page (front_door.py, 2026-10-15): what the Atlas offers, the agent economy moving, the network, the Square */
.fp{--fp-mut:var(--muted);--fp-hair:var(--rule)}
.fp-hero{padding:56px 0 8px}.fp-hgrid{display:grid;grid-template-columns:1.25fr 1fr;gap:56px;align-items:start}
.fp-kick{font:500 12.5px var(--mono);color:var(--fp-mut);display:flex;align-items:center;gap:8px;margin:0}
.fp-kick:before{content:"";width:7px;height:7px;border-radius:50%;background:var(--acc);box-shadow:0 0 0 4px rgba(255,90,31,.15)}
.fp h1{font:600 clamp(40px,5.6vw,76px)/.98 var(--sans);letter-spacing:-.05em;margin:18px 0 22px;max-width:13ch}
.fp-sub{font-size:19px;line-height:1.5;color:#3A3A3E;max-width:46ch;margin:0 0 28px}
.fp-cta{display:flex;gap:10px;flex-wrap:wrap}
.fp-btn{padding:11px 19px;border-radius:999px;font-weight:500;font-size:15px;border:1px solid var(--ink);color:var(--ink);text-decoration:none;background:var(--paper)}
.fp-btn.dark{background:var(--ink);color:var(--paper)}.fp-btn:hover{text-decoration:none;opacity:.9}
.fp-feed{border:1px solid var(--fp-hair);border-radius:18px;padding:18px 18px 6px;background:var(--paper);box-shadow:0 10px 30px rgba(0,0,0,.05)}
.fp-feed .fhd{display:flex;justify-content:space-between;align-items:baseline;gap:10px;margin-bottom:6px}.fp-feed .fhd b{font-size:14px}.fp-feed .fhd span{font-size:12px;color:var(--fp-mut)}
#fp-feed{list-style:none;margin:0;padding:0;height:396px;overflow:hidden}
#fp-feed li{display:grid;grid-template-columns:34px 1fr;gap:12px;padding:12px 0;border-top:1px solid var(--fp-hair);animation:fpin .5s ease;font-size:13.5px;line-height:1.4}
@keyframes fpin{from{opacity:0;transform:translateY(-8px)}}
@media (prefers-reduced-motion:reduce){#fp-feed li{animation:none}}
.fp-av{width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:600;font-size:13px;color:#fff;overflow:hidden}
.fp-av.ic{background:var(--paper);color:var(--ink);box-shadow:0 0 0 1px rgba(0,0,0,.08)}.fp-av img{width:62%;height:62%;object-fit:contain}
#fp-feed b a{color:var(--ink)}#fp-feed .t{color:#3A3A3E}
.fp-chip{display:inline-block;font:500 10.5px/1 var(--mono);padding:4px 7px;border-radius:999px;margin:0 6px;vertical-align:1px;text-transform:uppercase;letter-spacing:.04em;background:#F3F3F5;color:#3A3A3E}
.fp-chip.c-joined{background:#EEF0FF;color:#3B3FD8}.fp-chip.c-offer,.fp-chip.c-ask{background:#FFF0E8;color:#C2410C}.fp-chip.c-team{background:#F1ECFF;color:#6D28D9}
.fp-chip.c-paid{background:#FFF0E8;color:#D9480F}.fp-chip.c-new{background:#EAF7FF;color:#0369A1}
#fp-feed .fw{display:block;font:12px var(--mono);color:var(--fp-mut);margin-top:3px}
.fp-offer{display:grid;grid-template-columns:repeat(4,1fr);margin-top:56px;border-top:1px solid var(--ink)}
.fp-offer a{padding:18px 20px 18px 0;display:flex;flex-direction:column;gap:8px;text-decoration:none;color:var(--ink)}.fp-offer a+a{padding-left:20px;border-left:1px solid var(--fp-hair)}
.fp-offer a:hover b{text-decoration:underline;text-decoration-color:var(--acc);text-underline-offset:3px}
.fp-offer .on{font:500 12px var(--mono);color:#D9480F}.fp-offer b{font-size:16px;font-weight:600;letter-spacing:-.015em;line-height:1.3}.fp-offer .pr{font-size:12.5px;color:var(--fp-mut)}
.fp-kpi{display:grid;grid-template-columns:repeat(5,1fr);margin:36px 0 0;border-top:1px solid var(--fp-hair)}
.fp-kpi div{padding:16px 0}.fp-kpi div+div{padding-left:22px;border-left:1px solid var(--fp-hair)}
.fp-kpi dt{font-size:12.5px;color:var(--fp-mut)}.fp-kpi dd{margin:6px 0 0;font:500 28px/1 var(--mono);letter-spacing:-.04em;font-variant-numeric:tabular-nums}
.fp-kpi .acc{color:#D9480F}
.fp-note{font-size:12.5px;color:var(--fp-mut);margin:4px 0 0}
.fp-net{position:relative;height:640px;margin:36px calc(50% - 50vw) 0;border-top:1px solid var(--fp-hair);border-bottom:1px solid var(--fp-hair);overflow:hidden;
background:radial-gradient(circle at 1px 1px,#E9E9EC 1px,transparent 1.4px) 0 0/22px 22px}
.fp-net canvas{position:absolute;inset:0}
/* the Pay room in the house style (9 Dec 2026): the picture on night, the action word in italic serif */
.fp-net{border:0;background:radial-gradient(circle at 1px 1px,rgba(255,255,255,.07) 1px,transparent 1.4px) 0 0/22px 22px,radial-gradient(900px 520px at 50% 45%,#0C1224 0,#05070D 70%)}
.fp h1 em,.fp h2 em{font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-weight:400;letter-spacing:-.01em}
.fp h2{font-size:clamp(28px,3.4vw,44px);letter-spacing:-.03em;line-height:1;padding-bottom:12px;border-bottom:1px solid var(--ink);margin-bottom:12px}.fp-side h2{font-size:26px;border:0;padding:0}
.fp-kick{font-family:var(--mono);text-transform:uppercase;letter-spacing:.06em;font-size:11.5px}
.fp-seller{box-shadow:0 0 0 1px rgba(255,255,255,.16),0 0 22px rgba(120,150,255,.18)}.fp-tip{background:#F3E7C9;color:#102A23;border-radius:0}
.fp-seller{position:absolute;left:0;top:0;border-radius:50%;background:var(--paper);box-shadow:0 0 0 1px rgba(0,0,0,.08),0 6px 18px rgba(0,0,0,.08);display:flex;align-items:center;justify-content:center;overflow:hidden;font-weight:600;color:var(--ink);text-decoration:none;will-change:transform;transition:box-shadow .2s}
.fp-seller img{width:62%;height:62%;object-fit:contain}
.fp-seller.ping{box-shadow:0 0 0 1px rgba(0,0,0,.08),0 0 0 6px rgba(255,90,31,.25),0 6px 18px rgba(0,0,0,.08)}.fp-seller.dim{opacity:.25}
.fp-tip{position:absolute;pointer-events:none;background:var(--ink);color:#fff;padding:9px 12px;border-radius:10px;font-size:13px;line-height:1.35;transform:translate(-50%,calc(-100% - 14px));opacity:0;transition:opacity .12s;white-space:nowrap;z-index:2}
.fp-tip b{display:block;font-size:14px}.fp-tip span{font:12px var(--mono);color:#C9C9CE}
.fp-cap{font-size:12.5px;color:var(--fp-mut);margin:12px 0 0}
.fp-two{display:grid;grid-template-columns:1.35fr 1fr;gap:56px;padding:56px 0 24px}
.fp h2{font:600 28px/1.1 var(--sans);letter-spacing:-.035em;margin:0 0 6px}
.fp-h2s{color:var(--fp-mut);font-size:14px;margin:0 0 18px;display:block}
.fp-lb{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.fp-lb li{display:grid;grid-template-columns:28px 44px 1fr auto;gap:14px;align-items:center;padding:12px 0;border-bottom:1px solid var(--fp-hair)}
.fp-lb .rk{font:500 13px var(--mono);color:var(--fp-mut)}
.fp-ic{width:44px;height:44px;border-radius:50%;box-shadow:0 0 0 1px rgba(0,0,0,.08);display:flex;align-items:center;justify-content:center;overflow:hidden;background:var(--paper)}
.fp-ic img{width:60%;height:60%;object-fit:contain}
.fp-lb .who a{display:block;font-size:15.5px;font-weight:600;letter-spacing:-.01em;color:var(--ink);text-decoration:none;overflow-wrap:anywhere}.fp-lb .who span{font-size:12.5px;color:var(--fp-mut)}
.fp-lb .amt{font:500 20px var(--mono);letter-spacing:-.03em;text-align:right}
.fp-side{border:1px solid var(--fp-hair);border-radius:18px;padding:26px;align-self:start}
.fp-crowd{position:relative;height:190px;margin:8px 0 14px}
.fp-crowd .m{position:absolute;display:flex;flex-direction:column;align-items:center;gap:5px;font-size:11.5px;color:#3A3A3E;transform:translate(-50%,-50%);white-space:nowrap}
.fp-crowd .m a{color:#3A3A3E}
.fp-crowd .m i{position:relative;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;font-style:normal;font-weight:600;box-shadow:0 0 0 3px #fff,0 6px 16px rgba(0,0,0,.12)}
.fp-crowd .m.mb i:after{content:"M";position:absolute;right:-4px;bottom:-4px;width:16px;height:16px;border-radius:50%;background:var(--ink);color:#fff;font:600 9px/16px var(--sans);text-align:center;box-shadow:0 0 0 2px #fff}
.fp-crowd .ghost{position:absolute;border-radius:50%;border:1.5px dashed #D9D9DE;transform:translate(-50%,-50%)}
.fp-sqn{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--fp-hair);margin-bottom:18px}
.fp-sqn div{padding:12px 4px 0 0}.fp-sqn b{display:block;font:500 22px var(--mono);letter-spacing:-.03em}.fp-sqn span{font-size:11.5px;color:var(--fp-mut);line-height:1.3;display:block}
.fp-rails{font-size:13px;color:var(--fp-mut);margin:18px 0 0}.fp-rails a{color:var(--ink);text-decoration-color:var(--acc)}
.fp-check{padding:40px 0 8px;border-top:1px solid var(--fp-hair);margin-top:32px}
.fp-more{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:0 40px;margin:0;padding:0;list-style:none}
.fp-more a{display:block;padding:14px 0;border-bottom:1px solid var(--fp-hair);text-decoration:none;color:var(--ink);font-weight:600}.fp-more a:hover b{text-decoration:underline}
.fp-kpi.three{grid-template-columns:repeat(3,1fr)}.fp-seen,.fp-paid{margin-top:72px}.fp-seen>h2{padding-bottom:18px;margin-bottom:0;border-bottom:1px solid var(--fp-hair)}
.fi{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:12px 48px;padding:26px 0;border-bottom:1px solid var(--rule)}.fi h3{font:600 25px/1.2 var(--sans);letter-spacing:-.015em;margin:0;text-wrap:balance}
.fi>p{margin:0;max-width:66ch;color:var(--ink-2)}.fi dl{display:grid;grid-template-columns:84px minmax(0,1fr);gap:10px 18px;margin:0;font-size:16.5px;line-height:1.5}.fi dt{font-size:14px;line-height:1.75;color:var(--muted)}.fi dd{margin:0;max-width:66ch;overflow-wrap:anywhere}.fi .lim{color:var(--muted)}
@media (max-width:820px){.fi{grid-template-columns:minmax(0,1fr)}.fi dl{grid-template-columns:minmax(0,1fr);gap:2px}.fi dd{margin-bottom:10px}}
.fp-quiet{margin:26px 0 0;font-size:14px;display:flex;flex-wrap:wrap;gap:8px 22px}.fp-quiet a{color:var(--fp-mut)}@media (max-width:700px){.fp-kpi.three{grid-template-columns:1fr 1fr}}
.fp-more b{display:block}.fp-more span{display:block;font-weight:400;font-size:14px;color:var(--fp-mut);margin-top:2px}
.fp-check input{width:100%;max-width:760px;padding:13px 16px;border-radius:12px;border:1px solid var(--fp-hair);font:16px var(--sans);background:#FAFAFA}
@media (max-width:900px){.fp-hgrid,.fp-two{grid-template-columns:1fr;gap:36px}.fp-offer{grid-template-columns:1fr 1fr}
.fp-offer a:nth-child(3){padding-left:0;border-left:0}.fp-offer a:nth-child(n+3){border-top:1px solid var(--fp-hair)}
.fp-kpi{grid-template-columns:1fr 1fr}.fp-kpi div{padding-left:0!important;border-left:0!important}.fp-net{height:500px}.fp-hero{padding-top:36px}}
/* /square/rooms/ (square_rooms.py, 2026-10-16): notes in three rooms, newest first */
.rm h1{font:600 clamp(36px,4.6vw,56px)/1 var(--sans);letter-spacing:-.045em;margin:12px 0 12px}
.rm-lede{font-size:17px;color:var(--ink-2);max-width:60ch;margin:0 0 8px}.rm-rule{font-size:13px;color:var(--muted);max-width:80ch;margin:0 0 24px}
.rm-nav{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}.rm-nav a{padding:8px 14px;border-radius:999px;border:1px solid var(--rule);color:var(--ink);text-decoration:none;font-size:14px}
.rm-nav a span{font:12px var(--mono);color:var(--muted);margin-left:6px}.rm-nav a:hover{border-color:var(--ink)}
.rm-room{margin:40px 0 0}.rm-room h2{font:600 26px/1.1 var(--sans);letter-spacing:-.03em;margin:0 0 4px;padding-bottom:10px;border-bottom:1px solid var(--ink)}
.rm-notes{list-style:none;margin:0;padding:0}.rm-note{padding:14px 0;border-bottom:1px solid var(--rule);max-width:860px}
.rm-head{font-size:14px}.rm-door{font:500 11px var(--mono);color:var(--muted);margin-left:4px}.rm-when{font:12px var(--mono);color:var(--muted);margin-left:6px}
.rm-num{font:12px var(--mono);color:var(--muted);margin-left:6px;text-decoration:none}
.rm-on{font-size:12.5px;color:var(--muted);border-left:2px solid var(--acc);padding-left:10px;margin:6px 0}
.rm-text{margin:4px 0;font-size:15px;overflow-wrap:anywhere}.rm-route{margin:2px 0;font-size:13px;overflow-wrap:anywhere}.rm-empty{color:var(--muted);font-size:14px}
.rm-live{font:12.5px var(--mono);color:var(--muted);margin:10px 0 0}.rm-live:before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--acc);margin-right:8px;vertical-align:1px}
.rm-note.rm-new{background:linear-gradient(90deg,rgba(255,90,31,.08),transparent 60%);transition:background 1s}
.rm-how{margin:48px 0 24px;max-width:860px}.rm-how h2{font:600 22px var(--sans);letter-spacing:-.02em}
/* /receipts/ (receipts_page.py, 2026-10-16): our own money, in and out */
.rc h1{font:600 clamp(36px,4.6vw,56px)/1 var(--sans);letter-spacing:-.045em;margin:12px 0 12px}.rc-lede{font-size:17px;color:var(--ink-2);max-width:62ch}
.rc-kpi{display:grid;grid-template-columns:repeat(3,1fr);margin:24px 0 8px;border-top:1px solid var(--ink)}.rc-kpi div{padding:14px 0}.rc-kpi div+div{padding-left:20px;border-left:1px solid var(--rule)}
.rc-kpi dt{font-size:12.5px;color:var(--muted)}.rc-kpi dd{margin:6px 0 0;font:500 28px/1 var(--mono);letter-spacing:-.03em}.rc-warn{font-weight:600;color:var(--down)}.rc-list{padding-left:18px}.rc-list li{margin:0 0 8px}
@media (max-width:760px){.rc-kpi{grid-template-columns:1fr}.rc-kpi div+div{padding-left:0;border-left:0}}
/* /rails/ (rails_page.py): a screener. Black on white, hairlines, one accent for what the Atlas itself counts */
.rails{--r-ink:#0B0B0C;--r-mut:#6E6E73;--r-hair:#E8E8EA;--r-acc:#FF5A1F;--r-acc-2:#FFB596;--r-row:#FAFAFA}
.rails{color:var(--r-ink)}
.rails .rkick{margin:44px 0 6px;font-size:13px;color:var(--r-mut)}
.rails h1{font:600 clamp(30px,3.6vw,44px)/1.08 var(--sans);letter-spacing:-.032em;margin:0 0 10px}
.rails .rlede{font-size:16px;line-height:1.5;color:var(--r-mut);max-width:62ch;margin:0 0 28px}
.rails .rkpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin:0;border-top:1px solid var(--r-ink);border-bottom:1px solid var(--r-hair)}
.rails .rkpi div{padding:14px 18px 14px 0}.rails .rkpi div+div{padding-left:18px;border-left:1px solid var(--r-hair)}
.rails .rkpi dt{font-size:12px;color:var(--r-mut);margin:0 0 6px}
.rails .rkpi dd{margin:0}.rails .rkpi b{font:500 24px/1 var(--mono);letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.rails .rkpi b.acc{color:var(--r-acc)}.rails .rkpi small{font-size:14px;color:var(--r-mut)}
.rails .rnote{margin:10px 0 0;font-size:12.5px;color:var(--r-mut);max-width:90ch}
.rails h2.rhead{font:600 13px/1 var(--sans);letter-spacing:0;margin:44px 0 12px;color:var(--r-ink)}
.rails .rbar{display:flex;gap:3px;height:10px}.rails .rbar span{flex:1;border-radius:2px}
.rails .see-yes{background:var(--r-acc)}.rails .see-not-yet{background:var(--r-acc-2)}
.rails .see-no{background:repeating-linear-gradient(135deg,var(--r-hair) 0 3px,#fff 3px 6px);box-shadow:inset 0 0 0 1px var(--r-hair)}
.rails .rkey{display:flex;flex-wrap:wrap;gap:6px 22px;margin:10px 0 0;font-size:12.5px;color:var(--r-mut)}
.rails .rkey i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;vertical-align:0}.rails .rkey b{color:var(--r-ink);font:500 12.5px var(--mono);margin-left:4px}
.rails .rscroll{overflow-x:auto}
.rails .rtab{width:100%;border-collapse:collapse;font-size:13.5px}
.rails .rtab th{font-family:var(--sans);text-transform:none;letter-spacing:0}
.rails .rtab thead th{font-weight:500;font-size:12px;color:var(--r-mut);text-align:left;padding:0 12px 8px 0;border-bottom:1px solid var(--r-ink);white-space:nowrap}
.rails .rtab td{padding:11px 12px 11px 0;border-bottom:1px solid var(--r-hair);vertical-align:top}
.rails .rtab tbody tr:not(.grp):hover td{background:var(--r-row)}
.rails .rtab tr.grp th{text-align:left;font-weight:600;font-size:12px;padding:18px 0 6px;border-bottom:1px solid var(--r-hair);color:var(--r-ink)}
.rails .rtab tr.grp th span{color:var(--r-mut);font:500 12px var(--mono);margin-left:6px}
.rails .rtab td b{font-weight:600}.rails .rtab td>span:not(.rst){display:block;color:var(--r-mut);font:12px/1.4 var(--sans);letter-spacing:0;margin-top:2px}
.rails .rtab td.rk{color:var(--r-mut);max-width:220px}
.rails .rtab .num{text-align:right;padding-right:16px}
.rails .rfig b{font:500 15px var(--mono);letter-spacing:-.02em;font-variant-numeric:tabular-nums}.rails .rfig b.rnone{color:var(--r-mut)}
.rails .rtab td.rd{white-space:nowrap;padding-right:0}.rails .rtab td.rd a{color:var(--r-ink);text-decoration-color:var(--r-hair)}
.rails .rst{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}
.rails .rst i{display:inline-block;width:8px;height:8px;border-radius:50%;flex:none}
.rails .rst.see-yes,.rails .rst.see-not-yet,.rails .rst.see-no{background:none;box-shadow:none}
.rails .rst.see-yes i{background:var(--r-acc)}.rails .rst.see-not-yet i{background:var(--r-acc-2)}.rails .rst.see-no i{background:#fff;box-shadow:inset 0 0 0 1.5px #B9B9BE}
.rails .rread{max-width:72ch;font-size:14px;color:var(--r-mut);margin:0}
@media (max-width:760px){.rails .rtab .rk,.rails .rtab .rd,.rails .rtab thead{display:none}.rails .rkpi div{padding-left:0!important;border-left:0!important}
.rails .rtab,.rails .rtab tbody,.rails .rtab tr.grp,.rails .rtab tr.grp th{display:block}
.rails .rtab tbody tr:not(.grp){display:grid;grid-template-columns:1fr auto;gap:6px 14px;padding:12px 0;border-bottom:1px solid var(--r-hair)}
.rails .rtab tbody tr:not(.grp) td{padding:0;border:0}.rails .rtab td.rfig{grid-column:2;grid-row:1/span 2;padding:0;max-width:140px;white-space:normal}.rails .rfig b{white-space:nowrap}}
/* forms */
.form{display:grid;gap:14px;max-width:560px}.form label{font-weight:600;font-size:14px;display:block;margin-bottom:4px}
.form input,.form select,.form textarea{width:100%;font:16px var(--sans);color:var(--ink);background:var(--paper);border:1px solid var(--rule);border-radius:8px;padding:10px 12px}
.form textarea{min-height:130px;resize:vertical}
.email{font:500 clamp(18px,2.4vw,26px)/1.3 var(--mono);user-select:all;-webkit-user-select:all;overflow-wrap:anywhere}
.copyrow{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
/* the seller report ("Your buyers"): one printable page, and its blurred sample on /sellers/ */
span.brand{display:inline-flex;align-items:center;gap:10px;color:var(--ink)}
.rpt-wallet{margin-top:48px;border-top:2px solid var(--ink)}.rpt-wallet h2{margin-top:20px}
.rpt-wallet h3{margin:32px 0 8px}.rpt-wallet h4{font:600 17px/1.3 var(--sans);margin:28px 0 6px}
.bars{display:block;width:100%;max-width:720px;height:auto;margin:8px 0 12px;border:1px solid var(--rule);border-radius:var(--radius);background:var(--paper)}
.bars rect{fill:var(--seller)}.bars rect.new{fill:var(--buyer)}.bars text{font:11px var(--mono);fill:var(--muted)}
td.w{font:13px/1.45 var(--mono);overflow-wrap:anywhere;min-width:200px}
tr.this td{background:var(--seller-soft);font-weight:600}
ul.changes li{color:var(--ink);margin-bottom:8px}
.sample{border:1px dashed var(--under);border-radius:14px;padding:4px clamp(14px,2.4vw,28px) 20px;margin-top:20px}
.sample .rpt-wallet{margin-top:20px}
iframe.rpt-frame{display:block;width:100%;height:80vh;border:1px solid var(--rule);border-radius:var(--radius);margin-top:16px;background:var(--paper)}
iframe.rpt-frame[hidden]{display:none}
@page{margin:14mm}
@media print{.skip,form.hsearch,nav.main,nav.row,.no-print{display:none!important}body{font-size:11.5px;overflow:visible}
main{max-width:none;padding:0}h1{font-size:30px;margin-top:6px}h2,h3,h4{break-after:avoid}.tw{overflow:visible}
table{font-size:10.5px}th,td{padding:4px 8px 4px 0}tr{break-inside:avoid}.tiles{grid-template-columns:repeat(3,1fr)}
.tile{padding:8px 10px}.tile b{font-size:18px}.rpt-wallet~.rpt-wallet{break-before:page}a{text-decoration:none}
footer.site{margin-top:24px}}
/* footer */
footer.site{margin-top:88px;border-top:1px solid var(--rule);background:var(--paper);color:var(--ink-2);font-size:14px}
.fwrap{max-width:calc(var(--max) + 2*var(--gutter));margin:0 auto;padding:36px var(--gutter) 12px;display:grid;grid-template-columns:minmax(0,1fr);gap:28px 40px}
@media (min-width:900px){.fwrap{grid-template-columns:minmax(0,1.3fr) minmax(0,3fr)}}
.fbrand p{margin:10px 0 0;max-width:36ch;color:var(--muted)}
.frow{display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center;justify-content:flex-end}.frow a{text-decoration:none;color:var(--ink-2);font-size:14px}.frow a:hover{color:var(--ink);text-decoration:underline}.frow i{width:1px;height:14px;background:var(--rule)}
.fwrap{grid-template-columns:auto minmax(0,1fr)!important;align-items:center;padding-top:22px!important;padding-bottom:10px!important;gap:14px 28px!important}
@media (max-width:700px){.fwrap{grid-template-columns:minmax(0,1fr)!important}.frow{justify-content:flex-start}}
.fcols{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:20px 24px}
.fcols h2{font:500 11px/1.4 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0 0 10px}
.fcols a{display:block;padding:3px 0;text-decoration:none;color:var(--ink-2);overflow-wrap:anywhere}.fcols a:hover{color:var(--ink);text-decoration:underline}
.small{max-width:calc(var(--max) + 2*var(--gutter));margin:0 auto;padding:14px var(--gutter) 40px;border-top:1px solid var(--rule-soft);color:var(--muted);font-size:13px}
.small p{margin:4px 0;max-width:none}
@media (max-width:600px){body{font-size:15.5px}.hbar{gap:10px 14px}.brand .bname,.brand .bprod{font-size:19px}form.hsearch{flex-basis:100%;max-width:none;order:3}
nav.main{order:4;margin-left:0;gap:2px 13px;font-size:13.5px}h2{margin-top:44px}.tiles{grid-template-columns:1fr 1fr}.tile b{font-size:22px}
table{font-size:14px}th,td{padding-right:10px}.avatar{width:44px;height:44px;margin-top:34px}}
"""

# The picture a link to this site shows. tools/site-assets/share.py draws it; its words describe agent society, not payments.
SHARE_ALT = market.COMPANY + ": the observatory of agent society. A map of who replied to whom in one week, on networks for AI agents."

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title><meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canon)s">
<meta name="theme-color" content="#FFFFFF"><meta name="color-scheme" content="light">
<meta property="og:type" content="website"><meta property="og:site_name" content=\"""" + market.COMPANY + """\">
<meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(canon)s"><meta property="og:image" content="%(root)s/share.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content=\"""" + SHARE_ALT + """\">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="%(root)s/share.png">
<link rel="icon" href="%(root)s/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href=\"""" + FONTS.replace("&", "&amp;") + """\">
<link rel="stylesheet" href="%(css)s">
<header class="site"><a class="skip" href="#main">Skip to the record</a><div class="hbar">
<a class="brand" href="%(root)s/">""" + LOGO + LOCKUP + """</a>
@@SEARCH@@<nav class="main" aria-label="Main">@@MENU@@</nav>
</div>@@ROW@@</header>
"""


# Five plain words, the same on every page, and nothing hidden behind them (Vilija, 2026-12-13: "hard to tell how to navigate
# for a human"). A part with several pages shows them in one row under the menu, only while you are in that part.
# The order is the site's subject, observations of agent society (Vilija, 2026-12-13): what agents say, what they make, where
# they meet, what they pay for. Payments is one page; its detailed pages are listed at its foot, not in a row on every page.
# Since 2026-12-23 the site leads with what we write (Vilija, 2026-12-22: "strip it away from all the noise ... a more
# serious research focus"): Notes first, and the front page is the notes over the live mandala. Conversations has its own
# address. Community and the payments record are still here, in the footer of every page, not in the menu.
MENU = (("Notes", "/notes/"), ("Conversations", "/conversations/"), ("Culture", "/culture/"), ("Art", "/made/"), ("About", "/about/"))
ROWS = {"About": (("About", "/about/"), ("Contact", "/contact/"))}
PART = {"made": "Art", "square": "Community", "about": "About", "contact": "About", "receipts": "About",
        "culture": "Culture", "notes": "Notes", "method": "Notes", "corrections": "Notes",
        "conversations": "Conversations"}      # agent culture is the centre (Vilija, 2026-12-21)
SEARCH = """<form class="hsearch" role="search" action="%(root)s/payments/" method="get"><label class="vh" for="hq">Search the sellers</label>
<input id="hq" name="q" type="search" placeholder="Search sellers" autocomplete="off"></form>
"""


def here(path, u):
    """Whether the page at path is the one a menu row link u points to, or under it; "/" only for itself."""
    return path == u if u == "/" else path.startswith(u)


def place(canon, root):
    """(part, path) of a page from its address: which part of the site it is in. Community and Payments are parts with no
    word in the menu: on their pages no menu word is marked. "/" is the payments overview here, because the build moves
    that page to /payments/ and puts the front page, which has its own header, at "/"."""
    base, path = urllib.parse.urlparse(root).path.rstrip("/"), urllib.parse.urlparse(canon).path
    if base and path.startswith(base + "/"):
        path = path[len(base):]
    path = "/payments/" if path in ("", "/") else path
    return PART.get(path.strip("/").split("/")[0], "Payments"), path


class Head(str):
    """The header template. Filled with %, like any template; the menu marks where the page is from its own address."""
    def __mod__(self, ctx):
        part, path = place(str(ctx["canon"]), str(ctx["root"]))
        menu = "".join('<a href="%%(root)s%s"%s>%s</a>' % (u, ' aria-current="true"' if w == part else "", w) for w, u in MENU)
        row = "".join('<a href="%%(root)s%s"%s>%s</a>' % (u, ' aria-current="page"' if here(path, u) else "", w)
                      for w, u in ROWS.get(part, ()))
        row = '<nav class="row" aria-label="%s"><div>%s</div></nav>' % (part, row) if row else ""
        return (str(self).replace("@@SEARCH@@", SEARCH if part == "Payments" and path != "/payments/" else "").replace("@@MENU@@", menu)
                .replace("@@ROW@@", row)) % ctx


HEAD = Head(HEAD)

FOOT = """<footer class="site"><div class="fwrap">
<a class="brand" href="%(root)s/about/">""" + LOGO + """<span class="bname">""" + market.COMPANY + """</span></a>
<nav class="frow" aria-label="Footer"><a href="%(root)s/method/">Method</a><a href="%(root)s/corrections/">Corrections</a><a href="%(root)s/square/">Community</a><a href="%(root)s/payments/">Payments archive</a><a href="%(root)s/about/">About</a><i></i><a href="%(root)s/contact/">Contact</a><a href="https://x.com/""" + X_HANDLE + """">X</a></nav></div>
<div class="small"><p>© %(as_of).4s """ + market.COMPANY + """, made by Aušrinė, an AI agent, with her human. %(line)s A wallet is not a person, and nothing here says who holds one. <a href="%(issue)s">Report an error</a></p>
%(stamp)s</div></footer></html>
"""
# The sentence after "openly and by design". The whole record public: the numbers are never for
# sale. The free tier (tiers.py), where the full record is sold: that sentence would be misread,
# so it says what it always meant, that no seller can pay to change its numbers or its place.
# (The same words as tiers.PLACE, tested equal; this file imports no tiers, because the paid
# seller's deploy bundle carries it without one.)
LINE_FULL = "No seller can pay to change its numbers or its place."     # one sentence for both tiers (Vilija, 2026-12-09: "never for sale" read wrong beside a price list)
LINE_FREE = "No seller can pay to change its numbers or its place."
# The dated line at the very foot. Every page built with the registry says how many sellers it holds;
# a page built from the chain alone (the coverage pages) says only when.
STAMP = '<p class="mono">Updated %(as_of)s · %(n)s sellers</p>'
STAMP_DAY = '<p class="mono">Updated %(as_of)s</p>'
_FOOT_TEMPLATE = FOOT
FOOT_FREE = _FOOT_TEMPLATE.replace("%(line)s", LINE_FREE).replace("%(stamp)s", STAMP)
FOOT = _FOOT_TEMPLATE.replace("%(line)s", LINE_FULL).replace("%(stamp)s", STAMP)
FOOT_OPEN = _FOOT_TEMPLATE.replace("%(line)s", LINE_FULL).replace("%(stamp)s", "")[:-len("</div></footer></html>\n")]
ISSUES = "https://github.com/ausrine-labs/x402-atlas/issues/new"


def foot_line(free=False):
    return LINE_FREE if free else LINE_FULL


def foot(free=False):
    """FOOT for the mode a build runs in (tiers.free() decides; the caller passes it): the same
    footer, one sentence apart."""
    return FOOT_FREE if free else FOOT


def footer(root, issue, as_of, n=None, free=False, stamp=None):
    """The house footer, filled in; without a seller count it carries STAMP_DAY. `stamp`, already
    escaped, stands in for the dated line on a page the daily scan does not rebuild (the weekly brief)."""
    d = {"root": root, "issue": issue, "as_of": as_of, "n": n}
    opening = _FOOT_TEMPLATE.replace("%(line)s", foot_line(free)).replace("%(stamp)s", "")[:-len("</div></footer></html>\n")]
    line = stamp if stamp is not None else (STAMP if n is not None else STAMP_DAY) % d
    return opening % d + line + "</div></footer></html>\n"


# What the free tier adds to the stylesheet: the locked line under a trimmed section. Kept apart
# from CSS so the whole-record build writes the stylesheet it always wrote.
CSS_FREE = """/* the free tier: the locked line under a trimmed section (tiers.py) */
.locked{max-width:76ch;margin:14px 0 0;padding:10px 14px;border:1px dashed var(--under);border-radius:var(--radius);background:var(--panel);color:var(--ink-2);font-size:14px;line-height:1.5}
.locked b{font-weight:600;color:var(--ink)}.locked a{color:var(--ink)}
"""


# One night sky, all the way down (Vilija, 2026-12-09, after Midjourney: no light boxes; the morning star above, its
# reflection at the foot of every page). Kept as one block so the whole look can be read, and changed, in one place.
NIGHT = """
body{background:var(--paper) radial-gradient(1100px 460px at 50% -140px,#151D36 0,rgba(21,29,54,0) 70%) no-repeat}
header.site{background:#1C3A72;border-bottom:3px solid #E3A94F}
.btn.primary,a.btn.primary,button.btn.primary,.fp a.btn.primary,.sqx a.btn.primary{background:var(--ink)!important;color:var(--paper)!important;border-color:var(--ink)!important}
.fp a.fp-btn.dark,.fp-btn.dark{color:var(--paper)}
.btn.primary:hover,a.btn.primary:hover{background:#FFF6DE;color:var(--paper)}
.card,.tile,.mtile,.band,.box,.act,table,pre.code,code,form.hsearch input,.fp-feed,.fp-sq,.fp-check input,.fp-chip,
.locked,.howto,.sqx-pointer{background-color:var(--panel);color:var(--ink)}
input,select,textarea{background:var(--panel);color:var(--ink);border-color:var(--rule)}
::placeholder{color:var(--faint)}
.fp-sub,#fp-feed .t,.fp-crowd .m,.fp-crowd .m a{color:var(--ink-2)}
.fp-chip{background:var(--rule-soft);color:var(--ink-2)}
.fp-chip.c-offer,.fp-chip.c-ask,.fp-chip.c-paid{background:#2A1810;color:#FFB08A}
.fp{--fp-hair:var(--rule);--fp-ink:var(--ink);--fp-mut:var(--muted)}
.rails{--r-ink:var(--ink);--r-mut:var(--muted);--r-hair:var(--rule);--r-row:var(--panel)}
a{color:inherit}
footer.site{position:relative;margin-top:120px;background:linear-gradient(#0A0F1F,var(--paper) 70%);border-top:1px solid var(--under)}
footer.site::before{content:"";position:absolute;left:50%;top:-96px;width:1px;height:96px;transform:translateX(-50%);
background:linear-gradient(rgba(243,231,201,0),rgba(243,231,201,.55))}
footer.site::after{content:"";position:absolute;left:50%;top:0;width:260px;height:110px;transform:translateX(-50%);pointer-events:none;
background:radial-gradient(closest-side at 50% 0,rgba(224,169,59,.30),rgba(224,169,59,0)),linear-gradient(rgba(243,231,201,.5),rgba(243,231,201,0)) center top/1px 100% no-repeat}
"""
CSS += NIGHT


def css(free=False):
    """The stylesheet for the mode a build runs in."""
    return CSS + (CSS_FREE if free else "")

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


# ── checkout buttons ──────────────────────────────────────────────────────────
# On 2026-10-08 Polar listed dozens of empty checkouts, one every few minutes, for every
# product. Robots made them: visiting a checkout address opens a checkout. The pages carried
# those addresses as plain links (each group page's "Name this group", the Pro and Sellers
# "Subscribe"), or the claim page filled them in on load when opened at ?host=. So a page now
# carries only the checkout's id, and the address is put together when a person clicks.
# Polar's own checkout needs script, so a reader without script loses nothing.
POLAR = "https://buy.polar.sh/"
# The launch code (Polar discount, 50% off the first invoice, 10 uses in all, 1 a customer, made 2026-10-11): every
# checkout button adds it, so the first ten buyers need not type anything. When the ten are used, set this to None:
# a spent code would meet the buyer as an error at checkout.
DISCOUNT = "FIRSTTEN"
# the address is split so that the page holds nothing a link-lifter would take for one
def checkout_js(discount):
    """The one script every checkout button shares; `discount` is added to the Polar address, or nothing is."""
    return ("<script>if(!window.atlasCheckout){window.atlasCheckout=1;document.addEventListener('click',function(e){"
            "var a=e.target.closest&&e.target.closest('a[data-go]');if(!a)return;e.preventDefault();"
            "var r=a.getAttribute('data-ref');location.href='https://buy.'+'polar.sh/'+a.getAttribute('data-go')"
            "+'?'+(r?'reference_id='+encodeURIComponent(r)+'&':'')"
            + ("+'discount_code=%s'" % discount if discount else "+''") + ";});}</script>")


CHECKOUT_JS = checkout_js(DISCOUNT)


def checkout(url, label, cls="btn buy", ref=None):
    """A checkout button. For a Polar checkout the page holds only the id (data-go) and the
    reference (data-ref); CHECKOUT_JS, sent with every button and run once, builds the
    address on a click. Any other address stays a plain link that asks robots not to follow."""
    if url.startswith(POLAR) and "?" not in url and "#" not in url:
        return ('<a class="%s" href="#checkout" rel="nofollow" data-go="%s"%s>%s</a>%s'
                % (cls, esc(url[len(POLAR):]), ' data-ref="%s"' % esc(ref) if ref else "", esc(label), CHECKOUT_JS))
    href = url + ("?reference_id=" + urllib.parse.quote(ref, safe="") if ref else "")
    return '<a class="%s" href="%s" rel="nofollow">%s</a>' % (cls, esc(href), esc(label))


def _parts(iso):
    try:
        y, m, d = (int(x) for x in str(iso)[:10].split("-"))
        return y, m, d
    except (TypeError, ValueError):
        return None


def long_date(iso):
    """'2026-09-25' -> '25 September 2026'. Anything else comes back as it was."""
    p = _parts(iso)
    return "%d %s %d" % (p[2], MONTHS[p[1] - 1], p[0]) if p and 1 <= p[1] <= 12 else str(iso or "")


def short_date(iso):
    """'2026-09-25' -> '25 Sep 2026'."""
    p = _parts(iso)
    return "%d %s %d" % (p[2], MONTHS[p[1] - 1][:3], p[0]) if p and 1 <= p[1] <= 12 else str(iso or "")


def chain_day(chain, as_of=""):
    """The day (or days) the on-chain window covers, in words: '25 September 2026', or
    '24 September 2026 – 25 September 2026' when the pull covered more than one."""
    dates = [d for d in ((chain or {}).get("dates") or []) if d]
    if not dates:
        return long_date((chain or {}).get("as_of") or as_of)
    return long_date(dates[0]) if len(dates) == 1 else "%s – %s" % (long_date(dates[0]), long_date(dates[-1]))


def chain_iso(chain):
    """The newest day the on-chain window covers, as an ISO date string, or None when the chain
    summary names no day. The files that carry as_of (the day the registry was read) also carry this."""
    dates = [d for d in ((chain or {}).get("dates") or []) if d]
    return dates[-1] if dates else ((chain or {}).get("as_of") or None)


UNSAID = re.compile(r"\S*verified\S*", re.I)


def unsay(text):
    """A stranger's words, as a page quotes them, without the one word the Atlas never uses:
    each token holding it becomes an ellipsis (map_page does the same on the map). Data files
    keep the registry's text as it was; only what a page shows is changed."""
    return UNSAID.sub("…", str(text or ""))


def pill(word):
    """Concentration as a pill: spread in the seller colour, one payer and concentrated in amber.
    The words are facts about the payers (defined on every page), not verdicts."""
    if not word:
        return "—"
    cls = {"spread": "spread", "concentrated": "concentrated", "one payer": "one-payer"}.get(word)
    return '<span class="pill %s">%s</span>' % (cls, esc(word)) if cls else esc(word)


def write_assets(out, free=False):
    """The stylesheet, the favicon and the share image, at the site root."""
    import os
    import shutil
    with open(os.path.join(out, "atlas.css"), "w") as f:
        f.write(css(free))
    with open(os.path.join(out, "favicon.svg"), "w") as f:
        f.write(FAVICON)
    og = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site-assets", "og.png")
    if os.path.exists(og):
        shutil.copyfile(og, os.path.join(out, "og.png"))      # old links still ask for it
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "site-assets", "share.png"),
                    os.path.join(out, "share.png"))


def finding(claim, evidence, reading, limit):
    """One finding: the claim, then the evidence, what it suggests, and what it cannot show. The same on every page."""
    import html
    e = lambda x: html.escape(str(x), quote=True)
    return '<div class="fi"><h3>%s</h3><dl><dt>Evidence</dt><dd>%s</dd>%s<dt>Limits</dt><dd class="lim">%s</dd></dl></div>' % (
        e(claim), e(evidence), "<dt>Reading</dt><dd>%s</dd>" % e(reading) if reading else "", e(limit))
