// Usage: node brochure/tools/check.js brochure/chapters/03-business.html [--no-shots]
// Renders a chapter (or build/book.html) the way the PDF will, then reports:
//   - pages whose content overflows the page's content box (MUST be zero)
//   - images that failed to load
//   - text that is clipped horizontally
// and writes one PNG per page to brochure/build/preview/<name>/p-NN.png
// (look at them with the Read tool to check the design).
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
    const file = path.resolve(process.argv[2]);
    const shots = !process.argv.includes('--no-shots');
    const name = path.basename(file, '.html');
    const outDir = path.resolve(__dirname, '..', 'build', 'preview', name);
    if (shots) { fs.rmSync(outDir, { recursive: true, force: true }); fs.mkdirSync(outDir, { recursive: true }); }

    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 900, height: 1200 }, deviceScaleFactor: 1 });
    await page.emulateMedia({ media: 'print' });
    await page.goto('file://' + file, { waitUntil: 'load' });
    await page.waitForFunction(() => window.__bookReady === true, null, { timeout: 15000 }).catch(() => console.log('WARN: book.js did not run (is <script src="../book.js"> at the end of body?)'));
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);

    const report = await page.evaluate(() => {
        const out = { pages: 0, overflow: [], badImages: [], hclip: [] };
        const pages = [...document.querySelectorAll('.page')];
        out.pages = pages.length;
        pages.forEach((pg, i) => {
            const n = i + 1;
            const c = pg.querySelector(':scope > .page__content');
            if (!c) return;
            const cr = c.getBoundingClientRect();
            let maxBottom = cr.bottom, worst = null;
            c.querySelectorAll('*').forEach(el => {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden') return;
                const r = el.getBoundingClientRect();
                if (r.height === 0 || r.width === 0) return;
                if (r.bottom > maxBottom + 1) { maxBottom = r.bottom; worst = el; }
                if (r.right > cr.right + 2 && el.children.length === 0 && (el.textContent || '').trim()) {
                    out.hclip.push({ page: n, text: el.textContent.trim().slice(0, 60), by: Math.round(r.right - cr.right) + 'px' });
                }
            });
            if (worst) {
                const px = Math.round(maxBottom - cr.bottom);
                out.overflow.push({ page: n, by: px + 'px (~' + (px / 3.78).toFixed(1) + 'mm)', at: (worst.tagName + '.' + worst.className + ' "' + (worst.textContent || '').trim().slice(0, 50) + '"') });
            }
        });
        document.querySelectorAll('img').forEach(img => {
            if (!img.complete || img.naturalWidth === 0) out.badImages.push(img.getAttribute('src'));
        });
        return out;
    });

    if (shots) {
        const els = await page.$$('.page');
        for (let i = 0; i < els.length; i++) {
            await els[i].screenshot({ path: path.join(outDir, 'p-' + String(i + 1).padStart(2, '0') + '.png') });
        }
    }
    await browser.close();

    console.log(`${name}: ${report.pages} pages`);
    console.log(report.overflow.length ? 'OVERFLOW (fix these):\n' + report.overflow.map(o => `  page ${o.page}: over by ${o.by} at ${o.at}`).join('\n') : 'Overflow: none');
    console.log(report.badImages.length ? 'BROKEN IMAGES:\n  ' + report.badImages.join('\n  ') : 'Images: all loaded');
    if (report.hclip.length) console.log('HORIZONTAL CLIP:\n' + report.hclip.slice(0, 20).map(h => `  page ${h.page}: "${h.text}" by ${h.by}`).join('\n'));
    if (shots) console.log('Previews: ' + outDir);
    process.exit(report.overflow.length || report.badImages.length ? 1 : 0);
})();
