// Render the image assets with Playwright:  node tools/render.js
//   assets/og.png               1200 x 630 social card, from tools/og.html (needs network for Google Fonts)
//   assets/apple-touch-icon.png 180 x 180, from tools/touch-icon.svg
//   assets/favicon.ico          16, 32 and 48 px PNGs in one .ico, from assets/favicon.svg
// Run tools/icons.py first if the icon drawing changed.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const HERE = __dirname, ASSETS = path.join(HERE, '..', 'assets');

async function svgToPng(browser, svgFile, size) {
  const page = await browser.newPage({ viewport: { width: size, height: size }, deviceScaleFactor: 1 });
  const svg = fs.readFileSync(svgFile, 'utf8');
  await page.setContent(`<html><body style="margin:0;background:transparent"><img src="data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}" width="${size}" height="${size}" style="display:block"></body></html>`);
  const png = await page.screenshot({ omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  await page.close();
  return png;
}

function ico(pngs) { // ICO container holding PNG images (supported by every current browser)
  const head = Buffer.alloc(6 + 16 * pngs.length);
  head.writeUInt16LE(0, 0); head.writeUInt16LE(1, 2); head.writeUInt16LE(pngs.length, 4);
  let offset = head.length;
  pngs.forEach(([size, buf], i) => {
    const e = 6 + 16 * i;
    head.writeUInt8(size >= 256 ? 0 : size, e); head.writeUInt8(size >= 256 ? 0 : size, e + 1);
    head.writeUInt8(0, e + 2); head.writeUInt8(0, e + 3);
    head.writeUInt16LE(1, e + 4); head.writeUInt16LE(32, e + 6);
    head.writeUInt32LE(buf.length, e + 8); head.writeUInt32LE(offset, e + 12);
    offset += buf.length;
  });
  return Buffer.concat([head, ...pngs.map(p => p[1])]);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(HERE, 'og.html'), { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(ASSETS, 'og.png') });
  fs.writeFileSync(path.join(ASSETS, 'apple-touch-icon.png'), await svgToPng(browser, path.join(HERE, 'touch-icon.svg'), 180));
  const fav = path.join(ASSETS, 'favicon.svg');
  const sizes = [16, 32, 48];
  const pngs = [];
  for (const s of sizes) pngs.push([s, await svgToPng(browser, fav, s)]);
  fs.writeFileSync(path.join(ASSETS, 'favicon.ico'), ico(pngs));
  await browser.close();
  console.log('wrote og.png, apple-touch-icon.png, favicon.ico');
})();
