// Checks that each page's plain-text view shows exactly the words of its .md copy.
// Usage: node src/tools/check_twin.js [site dir, default: repo root] [http://localhost:4321]   (a local server for it)
// For every <slug>.html with a <slug>.md beside it, it opens <slug>.html#plain, reads the
// text the reader sees in <main> (including the #, [ ](url) and ** markers drawn by CSS),
// and compares it with the .md file, ignoring line breaks and runs of spaces.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

(async () => {
  const dir = path.resolve(process.argv[2] || path.join(__dirname, '..', '..'));
  const BASE = (process.argv[3] || '').replace(/\/$/, '');
  const pages = fs.readdirSync(dir, { recursive: true }).filter(f => f.endsWith('.md') && !f.includes('static')).map(f => f.replace(/\.md$/, ''))
    .filter(f => fs.existsSync(path.join(dir, f + '.html')));
  const browser = await chromium.launch();
  const page = await browser.newPage();
  let failed = 0;
  const norm = s => s.replace(/\u2060/g, '').replace(/\u2011/g, '-').replace(/\s+/g, ' ').trim();
  for (const slug of pages) {
    // Pages in folders link from the site root, so they need a server: pass its address second.
    await page.goto(BASE ? `${BASE}/${slug.replace(/(^|\/)index$/, '$1')}#plain` : 'file://' + path.join(dir, slug + '.html') + '#plain');
    const seen = await page.evaluate(() => {
      const SITE = 'https://max-lu.com';
      const abs = h => /^(https?:|mailto:)/.test(h) ? h : h.startsWith('/') ? SITE + h : SITE + '/' + h;
      const pseudo = (el, which) => {
        const cs = getComputedStyle(el, which);
        if (cs.display === 'none' || !cs.content || cs.content === 'none' || cs.content === 'normal') return '';
        let out = '';
        for (const m of cs.content.matchAll(/"((?:[^"\\]|\\.)*)"|attr\(([\w-]+)\)|(counter\(list-item\))/g))
          out += m[1] !== undefined ? m[1].replace(/\\a ?/gi, '\n').replace(/\\(.)/g, '$1')
               : m[3] ? String([...el.parentElement.children].indexOf(el) + 1) : (el.getAttribute(m[2]) || '');
        return out;
      };
      const walk = el => {
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || el.tagName === 'FOOTER' || el.classList.contains('fmt')) return '';  // controls, not page text
        if (el.tagName === 'IMG') return ` ![${el.alt}](${abs(el.getAttribute('src'))}) `;
        let out = pseudo(el, '::before');
        for (const n of el.childNodes) {
          if (n.nodeType === 3) out += n.textContent;
          else if (n.nodeType === 1) out += walk(n);
        }
        out += pseudo(el, '::after');
        return cs.display === 'inline' ? out : ` ${out} `;
      };
      return walk(document.querySelector('main'));
    });
    const md = fs.readFileSync(path.join(dir, slug + '.md'), 'utf8');
    const a = norm(seen), b = norm(md);
    if (a === b) { console.log(`same   ${slug}`); continue; }
    failed++;
    let i = 0; while (i < a.length && a[i] === b[i]) i++;
    console.log(`DIFFER ${slug} at ${i}\n  page: …${a.slice(Math.max(0, i - 60), i + 60)}\n  .md:  …${b.slice(Math.max(0, i - 60), i + 60)}`);
  }
  await browser.close();
  process.exit(failed ? 1 : 0);
})();
