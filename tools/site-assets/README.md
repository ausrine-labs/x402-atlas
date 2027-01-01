# site-assets

`share.png` is the picture a link to any page shows (1200×630, `og:image` and `twitter:image`). Redraw it with
`python3 tools/site-assets/share.py map.svg "1 January 2027"`.

`og.png` is the old one, about payments; no page names it since 1 January 2027, and it is still copied for old links.

`og.png` was the share image every Atlas page named in its `og:image` and `twitter:image`
(1200×630). `atlas_style.write_assets()` copies it to the site root on every build.
Its source is `og.html`; it carries no numbers, so it never goes stale. To redraw it:

    NODE_PATH=$(npm root -g) node render.js

(`FONT_ROUTE=/path/to/module.js` if Chromium cannot reach Google Fonts from where you run it;
the render refuses to write the image in a fallback face.)
