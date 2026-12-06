# max-lu-site

Source for [max-lu.com](https://max-lu.com): Max Lu’s personal site and the LLM QualAnalyzer product pages.

## How it’s built

A small Python script turns content fragments into a static site. There is no framework and nothing to install.

```
content/<page>.html     the inner HTML of each page; the first line is a metadata comment
content/products/...    pages in folders, served at the same path (QualAnalyzer lives here)
assets/                 site.css, the CV PDF, the portrait, icons and the share card
static/                 copied as is, at the same paths (QualAnalyzer’s icons and demo script)
build.py                wraps each fragment with the menu, footer and head, and writes dist/
dist/                   the built site; Cloudflare Pages serves this folder
tools/                  helpers: share card and icon generators, the plain-text check
cv-source/cv.html       source of assets/cv.pdf
```

Every page is also a plain record of itself. The build writes a Markdown copy beside each page (`research.md`), the footer’s “Plain text” link shows the same words in place, printing gives a clean copy with every address written out, and `llms.txt` lists the copies for language models.

## Making a change

1. Edit a file in `content/` (or `assets/site.css`).
2. Build: `python3 build.py`
3. Look at it: `python3 -m http.server 4321 --directory dist`, then open http://localhost:4321
4. Commit `content/` and `dist/` together, and push to `main`. Cloudflare Pages deploys `dist/` within a minute or two.

“Last updated” on each page is the date of the last commit that touched its content file, so commit a page’s content before building if you want the new date to show.

Optional checks, which need Node and Playwright:

```bash
node tools/check_twin.js dist http://localhost:4321   # each page's plain view matches its .md copy
```

## Hosting

Cloudflare Pages, connected to this repo. `wrangler.toml` tells Pages to serve `dist/` with no build step. Pushes to `main` go to max-lu.com; other branches get preview addresses on `max-lu-site.pages.dev`.

The QualAnalyzer addresses must not move: the Chrome Web Store listing and Google’s OAuth review use `/products/qualanalyzer/` and `/products/qualanalyzer/privacy`.
