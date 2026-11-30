// Usage: node brochure/tools/sheet.js [file.html]   (default: brochure/build/book.html)
// Writes contact sheets (18 pages per PNG, page numbers labelled) to brochure/build/sheets/sheet-NN.png
// so a reviewer can eyeball the whole book for consistency quickly with the Read tool.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
    const file = path.resolve(process.argv[2] || path.join(__dirname, '..', 'build', 'book.html'));
    const out = path.join(__dirname, '..', 'build', 'sheets');
    fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 1560, height: 1100 } });
    await page.emulateMedia({ media: 'print' });
    await page.goto('file://' + file, { waitUntil: 'load', timeout: 120000 });
    await page.waitForFunction(() => window.__bookReady === true, null, { timeout: 30000 });
    await page.evaluate(() => document.fonts.ready);
    await page.addStyleTag({ content: `
      body{display:flex;flex-wrap:wrap;gap:14px;padding:14px!important;background:#9aa5b4!important;width:1560px}
      .page{zoom:0.30;margin:0!important;box-shadow:none!important}
      .page::after{content:attr(data-page);position:absolute;top:0;left:0;background:#e11d48;color:#fff;font:700 60px sans-serif;padding:6px 18px;z-index:99}
    `});
    await page.waitForTimeout(500);
    const rects = await page.evaluate(() => [...document.querySelectorAll('.page')].map(p => { const r = p.getBoundingClientRect(); return { y: r.top + scrollY, h: r.height }; }));
    const rowH = rects[0].h + 14, perRow = 6, rows = 3;
    const total = Math.ceil(rects.length / (perRow * rows));
    for (let s = 0; s < total; s++) {
        const y = rects[s * perRow * rows].y - 7;
        await page.screenshot({ path: path.join(out, 'sheet-' + String(s + 1).padStart(2, '0') + '.png'), fullPage: true, clip: { x: 0, y, width: 1560, height: rowH * rows } });
    }
    await browser.close();
    console.log(rects.length + ' pages -> ' + total + ' sheets in ' + out);
})();
