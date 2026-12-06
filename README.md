# max-lu-site

Source for [max-lu.com](https://max-lu.com): Max Lu’s personal site and the LLM QualAnalyzer product pages.

## How it’s built

A small Python script turns content fragments into a static site. There is no framework and nothing to install.

```
src/content/<page>.html   the inner HTML of each page; the first line is a metadata comment
src/content/products/...  pages in folders, served at the same path (QualAnalyzer lives here)
src/assets/               site.css, the CV PDF, the portrait, icons and the share card
src/static/               copied as is, at the same paths (QualAnalyzer’s icons and demo script)
src/build.py              wraps each fragment with the menu, footer and head, and writes the site
src/tools/                helpers: share card and icon generators, the plain-text check
src/cv-source/cv.html     source of assets/cv.pdf
everything else           the built site, which Cloudflare Pages serves from the repo root
```

Every page is also a plain record of itself. The build writes a Markdown copy beside each page (`research.md`), the footer’s “Plain text” link shows the same words in place, printing gives a clean copy with every address written out, and `llms.txt` lists the copies for language models.

## Making a change

1. Edit a file in `src/content/` (or `src/assets/site.css`). Never edit the built files at the root by hand; the next build overwrites them.
2. Build from the repo root: `python3 src/build.py`
3. Look at it: `python3 -m http.server 4321`, then open http://localhost:4321
4. Commit the source and the built files together, and push to `main`. The GitHub Action in `.github/workflows/deploy.yml` uploads the site to Cloudflare Pages within a minute or two.

“Last updated” on each page is the date of the last commit that touched its content file, so commit a page’s content before building if you want the new date to show.

Optional checks, which need Node and Playwright:

```bash
node src/tools/check_twin.js . http://localhost:4321   # each page's plain view matches its .md copy
```

## Hosting

Cloudflare Pages project `max-lu-site`, serving the built files at the repo root with no build step. It is a Direct Upload project, not connected to this repo through Cloudflare's Git integration, so Cloudflare never sees a push on its own. The workflow `.github/workflows/deploy.yml` runs `wrangler pages deploy` on every push to `main`, using the repository secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. To deploy by hand instead: `npx wrangler pages deploy . --project-name=max-lu-site --branch=main`. The `src/` folder is reachable on the web like any other file in the repo (the repo is public anyway); `_headers` tells search engines not to index it.

The QualAnalyzer addresses must not move: the Chrome Web Store listing and Google’s OAuth review use `/products/qualanalyzer/` and `/products/qualanalyzer/privacy`.
