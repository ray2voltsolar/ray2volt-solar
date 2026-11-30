// Usage: node brochure/tools/build.js
// Assembles brochure/chapters/[0-9][0-9]-*.html (in filename order; 00-template.html is skipped)
// into brochure/build/book.html and prints it to brochure/Ray2Volt-Solar-Book.pdf.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const root = path.resolve(__dirname, '..');
const chDir = path.join(root, 'chapters');
const buildDir = path.join(root, 'build');
fs.mkdirSync(buildDir, { recursive: true });

const files = fs.readdirSync(chDir)
    .filter(f => /^\d\d[a-z]?-.*\.html$/.test(f) && f !== '00-template.html')
    .sort();

let body = '';
for (const f of files) {
    const html = fs.readFileSync(path.join(chDir, f), 'utf8');
    const m = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i);
    if (!m) { console.warn('no <body> in', f); continue; }
    const inner = m[1].replace(/<script[^>]*src="[^"]*book\.js"[^>]*><\/script>/gi, '');
    // chapter-local <style> blocks are kept (scoped by the chapter author) but should be rare
    const styles = (html.match(/<head[\s\S]*?<\/head>/i) || [''])[0].match(/<style[\s\S]*?<\/style>/gi) || [];
    body += `\n<!-- ===== ${f} ===== -->\n` + styles.join('\n') + inner;
}

const book = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Ray2Volt Solar — The Book</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Google+Sans+Flex:wght@400..800&family=Assistant:wght@400..800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../book.css">
</head>
<body>
${body}
<script src="../book.js"></script>
</body>
</html>`;
const bookPath = path.join(buildDir, 'book.html');
fs.writeFileSync(bookPath, book);
console.log('Assembled', files.length, 'chapters ->', bookPath);

(async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage();
    await page.goto('file://' + bookPath, { waitUntil: 'load', timeout: 120000 });
    await page.waitForFunction(() => window.__bookReady === true, null, { timeout: 30000 });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(800);
    const out = path.join(root, 'Ray2Volt-Solar-Book.pdf');
    await page.pdf({ path: out, preferCSSPageSize: true, printBackground: true, timeout: 300000 });
    const n = await page.evaluate(() => document.querySelectorAll('.page').length);
    await browser.close();
    console.log('PDF:', out, '(' + n + ' pages,', (fs.statSync(out).size / 1e6).toFixed(1) + ' MB)');
})();
