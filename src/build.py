#!/usr/bin/env python3
"""Build max-lu.com from content fragments.

content/<slug>.html holds the inner <main> HTML for each page. The first line may be
an HTML comment with metadata:  <!-- title: Research | desc: One sentence. -->

Every page is also a plain-text record of itself: the same words, every link written out,
and the date its text last changed. The build writes three copies of that record:
  <slug>.md       the page as Markdown, for anyone (or any program) that wants the text
  #plain          the footer's "Plain text" link shows the same thing in place (CSS only)
  print           printing a page gives a clean copy with every address written out
It also writes llms.txt (a short guide to the .md copies), _headers (Cloudflare Pages), and
404.html from content/404.html, which stays out of the menu.

Pages can sit in folders: content/products/qualanalyzer/privacy.html is served at
/products/qualanalyzer/privacy. A folder page's metadata can say which menu item it belongs to
(nav: tools). Files in static/ are copied as they are (the QualAnalyzer icons, for example).

Usage (from the repo root):
  python3 src/build.py            -> the repo root (the real site; Cloudflare Pages serves the root)
  python3 src/build.py --preview  -> preview/ (index.html has no <html>/<head> skeleton, for a
                                      claude.ai Artifact; links stay relative everywhere)

Dates: "Last updated" is the last commit that touched content/<slug>.html, or the build date
if the file has uncommitted edits or there is no git history. The build date is today in
Cambridge, Mass., or SOURCE_DATE_EPOCH if set. Nothing is hard-coded.
"""
import datetime, html, json, os, pathlib, re, shutil, subprocess, sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).parent
SITE = "https://max-lu.com"
NAV = [("research", "Research"), ("publications", "Publications"), ("teaching", "Teaching"),
       ("conversations", "Conversations"), ("experience", "Experience"), ("tools", "Tools"), ("about", "About"), ("cv", "CV")]
EXT = [("Google Scholar", "https://scholar.google.com/citations?user=5JCRPDkAAAAJ"),
       ("GitHub", "https://github.com/maxlvhao"),
       ("LinkedIn", "https://www.linkedin.com/in/maxhaolu/")]
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,300..600;1,8..60,300..600&family=Inter:wght@400;500;600&display=swap">')
PERSON_LD = '''<script type="application/ld+json">{"@context":"https://schema.org","@type":"Person","name":"Max Lu","alternateName":["Hao Lu","Max Hao Lu","Max (Hao) Lu","M. H. Lu","吕昊"],"url":"https://max-lu.com","jobTitle":"PhD Candidate","affiliation":{"@type":"Organization","name":"Harvard Graduate School of Education"},"sameAs":["https://scholar.google.com/citations?user=5JCRPDkAAAAJ","https://github.com/maxlvhao","https://www.linkedin.com/in/maxhaolu/"]}</script>'''

# Hovering or tabbing to "Max Lu" opens it to "Max Hao Lu". Hao is in his publication records:
# Hao Lu on his thesis and patent, and the H in M. H. Lu.
# The middle name is drawn by CSS, so the link text stays "Max Lu" for search engines,
# screen readers and copy-paste. Set to False to remove it; nothing else depends on it.
NAME_REVEAL = True

# An optional names paragraph for llms.txt (for example, the forms of his name in older records).
LLMS_NAMES = ""

PAPER = {"light": "#fbfbf9", "dark": "#161615"}

# Product pages that live in folders. They aren't in the menu; llms.txt and the sitemap list them.
PRODUCTS = [("products/qualanalyzer/index", "LLM QualAnalyzer"),
            ("products/qualanalyzer/privacy", "LLM QualAnalyzer privacy policy")]
OG_ALT = ("Max Lu, PhD Candidate, Harvard Graduate School of Education. I study how people learn about "
          "the world, and when AI can be trusted to judge human work. I also build tools for both. max-lu.com")

# Runs in <head>, before first paint, so a saved theme never flashes the other one.
THEME_HEAD = '<script>try{var t=localStorage.getItem("theme");if(t)document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>'
# The toggle. It keeps the browser toolbar colour in step, re-reads the saved theme when a page
# comes back from the back/forward cache, and cross-fades the change unless motion is reduced.
THEME_JS = '''<script>(function(){var b=document.getElementById("themebtn");if(!b)return;var d=document.documentElement,P={light:"%s",dark:"%s"};function cur(){var t=d.getAttribute("data-theme");if(t)return t;return matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}function sync(){var c=cur();b.textContent=c==="dark"?"Light mode":"Dark mode";if(d.getAttribute("data-theme"))document.querySelectorAll('meta[name="theme-color"]').forEach(function(m){m.content=P[c]})}function load(){try{var s=localStorage.getItem("theme");if(s)d.setAttribute("data-theme",s)}catch(e){}sync()}load();addEventListener("pageshow",function(e){if(e.persisted)load()});b.addEventListener("click",function(){var n=cur()==="dark"?"light":"dark";function go(){d.setAttribute("data-theme",n);try{localStorage.setItem("theme",n)}catch(e){}sync()}if(document.startViewTransition&&!matchMedia("(prefers-reduced-motion: reduce)").matches)document.startViewTransition(go);else go()})})();</script>''' % (PAPER["light"], PAPER["dark"])

# 404 only. If the missing address is close to a real page, it shows the erratum line
# "for max-lu.com/pubs read max-lu.com/publications". Without JavaScript, or with no close
# match, the line stays hidden and the page still reads correctly.
ALIASES = {"pubs": "publications", "papers": "publications", "publication": "publications", "writing": "publications",
           "resume": "cv", "vita": "cv", "use-of-ai": "ai-use", "ai": "ai-use", "aiuse": "ai-use",
           "ai-statement": "ai-use", "qualanalyzer": "products/qualanalyzer/index", "qual-analyzer": "products/qualanalyzer/index",
           "coursepolicy": "tools#coursepolicy", "course-policy": "tools#coursepolicy", "colorglide": "tools#colorglide",
           "color-glide": "tools#colorglide", "gradient-text-reader": "tools#colorglide", "talks": "conversations",
           "events": "conversations", "hlmi": "conversations#hlmi", "dau": "conversations#dau", "courses": "teaching",
           "course": "teaching", "bio": "about", "contact": "about#contact", "home": "index"}
# The erratum never suggests a page for a privacy, terms or legal address (any part of the path):
# QualAnalyzer's privacy policy did not move to the Tools row, and a store reviewer must not be told so.
ERRATUM_JS = r'''<script>(function(){var P=%s,A=%s,B=%s;var box=document.getElementById("errata");if(!box)return;
function dist(a,b){var d=[],i,j;for(i=0;i<=a.length;i++)d[i]=[i];for(j=0;j<=b.length;j++)d[0][j]=j;for(i=1;i<=a.length;i++)for(j=1;j<=b.length;j++){d[i][j]=Math.min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]===b[j-1]?0:1));if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])d[i][j]=Math.min(d[i][j],d[i-2][j-2]+1)}return d[a.length][b.length]}
var path=location.pathname;try{path=decodeURIComponent(path)}catch(e){}
var segs=path.toLowerCase().split("/").filter(Boolean).map(function(s){return s.replace(/\.(html?|php|aspx?|md|pdf)$/,"").replace(/[\s_]+/g,"-")});
if(!segs.length||segs[segs.length-1]==="404")return;
if(segs.some(function(s){return /^(privacy|terms|tos|policy|legal)(-|policy$|$)/.test(s)}))return;
var pick=null;for(var k=segs.length-1;k>=0&&!pick;k--){var s=segs[k],best=null,bd=99;if(A[s]){pick=A[s];break}
for(var x in P){var v=dist(s,x);if(v<bd){bd=v;best=x}}
if(best&&bd<=(s.length<=5?1:s.length<=9?2:3))pick=best;else if(s.length>=3){var pre=Object.keys(P).filter(function(x){return x.indexOf(s)===0});if(pre.length===1)pick=pre[0]}}
if(!pick)return;var p=pick.split("#"),slug=p[0]==="index"?"":p[0],hash=p[1]?"#"+p[1]:"";
var was="max-lu.com"+path;if(was.length>64)was=was.slice(0,63)+"…";
var a=document.getElementById("is");a.href=(slug?B+slug+".html":(B||"index.html"))+hash;a.textContent="max-lu.com/"+slug.replace(/(^|\/)index$/,"$1")+hash;
document.getElementById("was").textContent=was;box.hidden=false})();</script>'''


# ---- Dates --------------------------------------------------------------------------

def _zone():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/New_York")
    except Exception:
        return None


ZONE = _zone()


def build_date():
    if os.environ.get("SOURCE_DATE_EPOCH"):
        return datetime.datetime.fromtimestamp(int(os.environ["SOURCE_DATE_EPOCH"]), datetime.timezone.utc).date()
    return datetime.datetime.now(ZONE).date() if ZONE else datetime.date.today()


BUILT = build_date()


def updated(slug):
    """When the page's text last changed: its last commit, or the build date."""
    src = f"content/{slug}.html"
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        if run("status", "--porcelain", "--", src):
            return BUILT
        stamp = run("log", "-1", "--format=%ct", "--", src)
    except (OSError, subprocess.CalledProcessError):
        return BUILT
    return datetime.datetime.fromtimestamp(int(stamp), ZONE).date() if stamp else BUILT


def human(d):
    return f"{d.day} {d:%B %Y}"  # 6 December 2026


# ---- Addresses ----------------------------------------------------------------------

def href(slug, base=""):
    if slug == "index":
        return base or "index.html"
    return f"{base}{slug}.html"


def url(slug):
    """The page's public address, in the form Cloudflare Pages serves it (no .html)."""
    if slug == "index":
        return f"{SITE}/"
    if slug.endswith("/index"):
        return f"{SITE}/{slug[:-len('index')]}"
    return f"{SITE}/{slug}"


def leaf(slug):
    """The file name inside the page's own folder: products/qualanalyzer/privacy -> privacy."""
    return slug.rsplit("/", 1)[-1]


def base_for(slug, preview):
    """How local links start. Top-level pages: relative. The 404 and pages in folders: from the
    root on the real site (so the plain view prints clean addresses), relative in the preview."""
    nested = "/" in slug
    if not preview and (slug == "404" or nested):
        return "/"
    return "../" * slug.count("/")


def record(slug, nbsp=False):
    """The line that heads every copy of a page: the .md file, the plain view and the printout."""
    name, when = "Max Lu", f"Updated {human(updated(slug))}"
    if nbsp:  # on screen the name and the date never break across lines
        name, when = name.replace(" ", " "), when.replace(" ", " ")
    return f"{name} · {url(slug)} · {when}"


def rebase(body, base):
    """Content is written with links from the site root ("tools.html"). Prefix them with the
    page's base: "/" for the 404 and folder pages on the real site, "../../" in the preview."""
    if not base:
        return body
    home = "/" if base == "/" else base + "index.html"
    body = re.sub(r'(href|src)="index\.html"', lambda m: f'{m.group(1)}="{home}"', body)
    return re.sub(r'(href|src)="(?!https?:|mailto:|#|/|data:|\.\./)([^"]+)"', lambda m: f'{m.group(1)}="{base}{m.group(2)}"', body)


# ---- The frame ----------------------------------------------------------------------

def rail(cur, base=""):
    def item(s, t):
        if s == cur:
            return f'    <a href="{href(s, base)}" class="cur" aria-current="page"><span class="mk" aria-hidden="true"></span>{t}</a>'
        return f'    <a href="{href(s, base)}">{t}</a>'
    links = "\n".join(item(s, t) for s, t in NAV)
    mid = '<span class="mid" aria-hidden="true"></span>' if NAME_REVEAL else ""
    ext = "".join(f'<a href="{u}">{t}</a>' for t, u in EXT)
    return f'''  <nav class="rail" aria-label="Site">
    <a class="nm" href="{href("index", base)}">Max {mid}Lu</a>
{links}
    <div class="ext">{ext}</div>
    <button class="theme" id="themebtn" type="button">Dark mode</button>
  </nav>'''


def footer(slug, base=""):
    parts = [f"<span>© {BUILT.year} Max Lu</span>", f'<a href="{base}ai-use.html">How I use AI</a>',
             f'<a href="{base}about.html#contact">Contact</a>']
    if slug != "404":
        d = updated(slug)
        parts += ['<a class="to-plain" href="#plain">Plain text</a>', '<a class="to-fmt" href="#">Formatted</a>',
                  f'<a class="to-md" href="{leaf(slug)}.md">{leaf(slug)}.md</a>',
                  f'<span class="upd">Last updated <time datetime="{d.isoformat()}">{human(d)}</time></span>']
    return "    <footer>" + "".join(parts) + "</footer>"


def parse(slug):
    raw = (ROOT / "content" / f"{slug}.html").read_text()
    m = re.match(r"\s*<!--(.*?)-->", raw, re.S)
    meta = {}
    if m:
        for part in m.group(1).split("|"):
            if ":" in part:
                k, v = part.split(":", 1)
                meta[k.strip()] = v.strip()
        raw = raw[m.end():]
    return meta, raw.strip()


def slugs():
    c = ROOT / "content"
    found = [f.relative_to(c).with_suffix("").as_posix() for f in sorted(c.rglob("*.html"))]
    return [s for s in found if s != "404"]


def head(slug, meta, base):
    title = "Max Lu" if slug == "index" else f"{meta.get('title', slug.title())} · Max Lu"
    desc = html.escape(meta.get("desc", "Max Lu studies how people learn about the world, and when AI can be trusted to judge human work."))
    lines = [f"<title>{title}</title>", f'<meta name="description" content="{desc}">',
             '<meta name="claude:viewport-fit-sides" content="cover">',
             f'<meta name="theme-color" content="{PAPER["light"]}" media="(prefers-color-scheme: light)">',
             f'<meta name="theme-color" content="{PAPER["dark"]}" media="(prefers-color-scheme: dark)">',
             THEME_HEAD, FONTS,
             f'<link rel="stylesheet" href="{base}assets/site.css">',
             f'<link rel="icon" href="{base}assets/favicon.ico" sizes="32x32">',
             f'<link rel="icon" href="{base}assets/favicon.svg" type="image/svg+xml">',
             f'<link rel="apple-touch-icon" href="{base}assets/apple-touch-icon.png">']
    if slug == "404":
        lines.append('<meta name="robots" content="noindex">')
    else:
        lines += [f'<link rel="canonical" href="{url(slug)}">',
                  f'<link rel="alternate" type="text/markdown" href="{leaf(slug)}.md" title="Plain text">',
                  '<meta property="og:type" content="website">', '<meta property="og:site_name" content="Max Lu">',
                  f'<meta property="og:title" content="{html.escape(title)}">', f'<meta property="og:description" content="{desc}">',
                  f'<meta property="og:url" content="{url(slug)}">', f'<meta property="og:image" content="{SITE}/assets/og.png">',
                  '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                  f'<meta property="og:image:alt" content="{html.escape(OG_ALT)}">',
                  '<meta name="twitter:card" content="summary_large_image">']
    if slug in ("index", "about"):
        lines.append(PERSON_LD)
    return "\n".join(lines) + "\n"


def render(slug, preview=False):
    meta, body = parse(slug)
    missing = slug == "404"
    base = base_for(slug, preview)
    src = f"content/{slug}.html"
    if missing:
        note = (f"<!-- max-lu.com, page not found. Built {human(BUILT)} by build.py from {src}.\n"
                "     It is served at any address that has no page, so its links start with /. -->\n")
        script = "\n" + ERRATUM_JS % (json.dumps(dict([("index", "Home")] + NAV + [("ai-use", "How I use AI")])),
                                      json.dumps(ALIASES), json.dumps(base))
        record_attr = ""
    else:
        note = (f"<!-- {url(slug).split('//')[1]}\n"
                f"     Built {human(BUILT)} by build.py from {src}.\n"
                f"     The same words as plain text: {leaf(slug)}.md. A guide for language models: /llms.txt. -->\n")
        script = ""
        record_attr = f' data-record="{html.escape(record(slug, nbsp=True))}"'
    # In the plain view a second way back sits under the record line, so a long page needn't be
    # scrolled to its footer. Hidden otherwise, and left out of the .md copy and the twin check.
    back = "" if missing else '    <p class="fmt" hidden><a href="#">Formatted</a></p>\n'
    page = f'''<div class="page" id="plain">
{rail(meta.get("nav", slug), base)}
  <main{record_attr}>
{back}    <!-- page text: {src} -->
    {rebase(body, base)}
    <!-- end of page text -->
{footer(slug, base)}
  </main>
</div>
{THEME_JS}{script}'''
    if preview and slug == "index":
        return note + head(slug, meta, base) + page + "\n"
    return (f'<!doctype html>\n{note}<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f'{head(slug, meta, base)}</head>\n<body>\n{page}\n</body>\n</html>\n')


# ---- Plain-text copies ----------------------------------------------------------------
# A small walker turns a content fragment into Markdown with the same words in the same
# order: headings get #, links are written out as [title](url), Max's name in author lists
# gets **, status tags go in parentheses. Text wraps at 72 columns. tools/check_twin.js
# checks that the in-page "Plain text" view shows exactly these words.

VOID = {"img", "br", "hr", "input", "source", "wbr"}
WIDTH, YEAR_COL = 72, 11


class Node:
    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.kids = tag, dict(attrs), []

    def cls(self):
        return (self.attrs.get("class") or "").split()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].kids.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].kids.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def absurl(h):
    if h.startswith(("http:", "https:", "mailto:")):
        return h
    return SITE + h if h.startswith("/") else f"{SITE}/{h}"


def clean(s):
    return re.sub(r"\s+", " ", s.replace("‑", "-").replace("\xa0", " ")).strip()


def inline(n):
    if isinstance(n, str):
        return n
    t = "".join(inline(k) for k in n.kids)
    c = n.cls()
    if n.tag == "a":
        return f"[{t}]({absurl(n.attrs.get('href', ''))})"
    if n.tag == "em":
        return f"*{t}*"
    if "me" in c:
        return f"**{t}**"
    if "tag" in c:
        return f"({t})"
    return t


NO_LINE_START = re.compile(r"^([-+*>#]|\d+[.)])$")  # would turn a wrapped line into Markdown syntax


def wrap(text, first="", rest=""):
    lines, cur = [], first
    for w in text.split(" "):
        if cur.strip() and len(cur) + 1 + len(w) > WIDTH:
            if NO_LINE_START.match(w) and " " in cur.strip():
                cur, carry = cur.rsplit(" ", 1)
                lines.append(cur)
                cur = rest + carry + " " + w
            else:
                lines.append(cur)
                cur = rest + w
        else:
            cur = cur + (" " if cur.strip() and not cur.endswith(" ") else "") + w
    lines.append(cur)
    return "\n".join(lines)


def elements(n):
    return [k for k in n.kids if isinstance(k, Node)]


def list_item(li):
    year, title, extra = "", [], []
    for k in elements(li):
        if "y" in k.cls():
            year = clean(inline(k))
            continue
        for kk in k.kids:
            if isinstance(kk, Node) and {"meta", "desc"} & set(kk.cls()):
                extra.append(clean(inline(kk)))
            else:
                title.append(inline(kk))
    pad = " " * (2 + YEAR_COL) if year else "  "
    first = "- " + year.ljust(YEAR_COL) if year else "- "
    return "\n".join([wrap(clean("".join(title)), first, pad)] + [wrap(e, pad, pad) for e in extra])


def path_item(li):
    place = yrs = h = ""
    paras = []
    for k in elements(li):
        c = k.cls()
        if "place" in c:
            place = clean(inline(k))
        elif "yrs" in c:
            yrs = clean(inline(k))
        elif k.tag == "h3":
            h = clean(inline(k))
        elif k.tag == "p":
            s = clean(inline(k))
            paras.append(wrap(f"*{s}*" if "carry" in c else s))
    return f"{place}, {yrs}\n### {h}\n\n" + "\n\n".join(paras)


def blocks(n, out):
    for k in n.kids:
        if isinstance(k, str):
            if k.strip():
                out.append(wrap(clean(k)))
            continue
        t, c = k.tag, k.cls()
        if t in ("h1", "h2", "h3"):
            out.append("#" * int(t[1]) + " " + clean(inline(k)))
        elif t == "ul" and "list" not in c:  # an ordinary bulleted list, as on the privacy policy
            out.append("\n".join(wrap(clean(inline(li)), "- ", "  ") for li in elements(k)))
        elif t == "ul":
            out.append("\n\n".join(list_item(li) for li in elements(k)))
        elif t == "ol" and "path" in c:
            out.append("\n\n".join(path_item(li) for li in elements(k)))
        elif t == "ol":
            out.append("\n".join(wrap(clean(inline(li)), f"{i}. ", "   ") for i, li in enumerate(elements(k), 1)))
        elif t == "img":
            out.append(f"![{k.attrs.get('alt', '')}]({absurl(k.attrs.get('src', ''))})")
        elif t == "iframe":
            continue  # the CV page links the same PDF just above the frame
        elif t == "div" and "ttl" not in c:
            blocks(k, out)
        else:
            s = clean(inline(k))
            out.append(wrap(f"*{s}*" if "carry" in c else s))


def to_md(slug):
    _, body = parse(slug)
    tree = Tree()
    tree.feed(body)
    out = []
    blocks(tree.root, out)
    return record(slug) + "\n\n" + "\n\n".join(b for b in out if b.strip()) + "\n"


def llms_txt():
    meta, body = parse("index")
    hero = re.search(r'<h1 class="hero">(.*?)</h1>', body, re.S).group(1)
    rows = [("index", "Home")] + NAV + [("ai-use", "How I use AI")] + PRODUCTS
    pages = "\n".join(wrap(f"[{t}]({SITE}/{s}.md): {parse(s)[0].get('desc', '')}", "- ", "  ") for s, t in rows)
    ext = "\n".join(f"- [{t}]({u})" for t, u in EXT)
    names = f"{wrap(LLMS_NAMES)}\n\n" if LLMS_NAMES else ""
    latest = max(updated(s) for s, _ in rows)
    return (f"# Max Lu\n\n> {clean(html.unescape(hero))}\n\n{wrap(meta['desc'])}\n\n{names}"
            + wrap("Each link under Pages goes to the plain-text copy of a page on max-lu.com. A copy has the same "
                   "words and links as its page, and both are built from the same source file.")
            + f"\n\nUpdated {human(latest)}.\n\n## Pages\n\n{pages}\n\n## Optional\n\n- [CV (PDF)]({SITE}/assets/cv.pdf)\n{ext}\n")


def headers():
    """Cloudflare Pages: show the .md copies and llms.txt as UTF-8 text in the browser, and
    tell search engines that each page, not its copy, is the original."""
    rules = ["/llms.txt\n  Content-Type: text/plain; charset=utf-8",
             "/src/*\n  X-Robots-Tag: noindex",  # the source sits beside the site; keep it out of search
             "/README.md\n  X-Robots-Tag: noindex"]
    rules += [f"/{s}.md\n  Content-Type: text/plain; charset=utf-8\n  Link: <{url(s)}>; rel=\"canonical\"" for s in slugs()]
    return "\n".join(rules) + "\n"


def sitemap():
    rows = "".join(f"  <url><loc>{url(s)}</loc><lastmod>{updated(s).isoformat()}</lastmod></url>\n" for s in slugs())
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n')


def main():
    preview = "--preview" in sys.argv
    out = ROOT.parent / "preview" if preview else ROOT.parent  # the built site sits at the repo root
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "assets").iterdir():
        if f.is_file():
            shutil.copyfile(f, out / "assets" / f.name)
    shutil.copyfile(ROOT / "assets" / "favicon.ico", out / "favicon.ico")  # browsers and crawlers ask for it at the root
    static = ROOT / "static"
    if static.is_dir():  # copied as they are, at the same paths
        shutil.copytree(static, out, dirs_exist_ok=True)
    for slug in slugs() + ["404"]:
        (out / href(slug)).parent.mkdir(parents=True, exist_ok=True)
        (out / href(slug)).write_text(render(slug, preview))
        if slug != "404":
            (out / f"{slug}.md").write_text(to_md(slug))
        print("built", out / href(slug))
    (out / "llms.txt").write_text(llms_txt())
    if not preview:
        (out / "_headers").write_text(headers())
        (out / "sitemap.xml").write_text(sitemap())
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


if __name__ == "__main__":
    main()
