// Owner-approved facts stay consistent sitewide: node --test tests/content.test.cjs
// The facts come from the owner's answers of 23 Sep 2026 (scale, branches, products) and December 2026 (warranty).
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const SKIP_DIRS = new Set(['.git', 'node_modules', 'tests', 'scratchpads']);

function htmlFiles(dir = ROOT) {
    return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) return SKIP_DIRS.has(entry.name) ? [] : htmlFiles(full);
        return entry.name.endsWith('.html') ? [full] : [];
    });
}

// Visible text and attribute values, without scripts other than JSON-LD and without CSS.
function text(file) {
    return fs.readFileSync(file, 'utf8')
        .replace(/<style[\s\S]*?<\/style>/gi, ' ')
        .replace(/<script(?![^>]*ld\+json)[\s\S]*?<\/script>/gi, ' ')
        .replace(/<!--[\s\S]*?-->/g, ' ');
}

const pages = htmlFiles().map(file => ({ file: path.relative(ROOT, file).replace(/\\/g, '/'), body: text(file) }));

function offenders(pattern, filter = () => true) {
    return pages.filter(p => filter(p.file) && pattern.test(p.body)).map(p => p.file);
}

// The eight blog worked examples keep their own sizes and calculations.
const notCaseStudy = file => !/-case-study\.html$/.test(file);

test('capacity is 10 MW+ everywhere', () => {
    assert.deepEqual(offenders(/\b5\s?MW\+/), []);
});

test('installations are written "1,000+"', () => {
    assert.deepEqual(offenders(/\b1000\+/), []);
});

test('no unsupported 100% satisfaction or independence claims', () => {
    assert.deepEqual(offenders(/100%\s*(<\/h3>\s*<p>)?\s*(customer\s+)?(satisfaction|energy\s+independence)/i), []);
});

test('Pichatur is not listed as a branch or operating point', () => {
    assert.deepEqual(offenders(/(branches|operating points?|service hubs?)[^.<]{0,80}Pichatur(?!\s+Road)/i), []);
});

test('no superseded inverter warranty (7 years)', () => {
    assert.deepEqual(offenders(/7[- ]year inverter|7 years on-grid/i, notCaseStudy), []);
});

// Tags removed, so a claim split across elements still reads as one phrase.
const plain = body => body.replace(/<[^>]*>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ');
const phrases = pattern => pages.flatMap(p => (plain(p.body).match(pattern) || []).map(m => `${p.file}: ${m}`));

test('panel performance warranty is 30 years, never 25', () => {
    assert.deepEqual(phrases(/(?<!to )\b25[- ]?(years?|yrs?)\b[- ](on (the )?)?(panel |module )?(performance|warranty|of cover|promise)/gi), []);
    assert.deepEqual(phrases(/(performance|power output)( warranty| cover)?,? (is |of |lasts |term is )?25[- ]?(years?|yrs?)/gi), []);
    assert.deepEqual(phrases(/warrant[^.]{0,60}\byear[- ]25\b/gi), []);
    assert.deepEqual(phrases(/\byear[- ]25\b[^.]{0,60}warrant/gi), []);
    assert.deepEqual(phrases(/\byears? \d+ to 25\b[^.]{0,60}(performance|warrant)/gi), []);
    assert.deepEqual(phrases(/\b(89\.4|84\.8)(%| percent)/gi), []);
});

test('the panel warranty is shown as 30 years where the terms are listed', () => {
    for (const file of ['index.html', 'warranty.html', 'commercial.html', 'residential.html']) {
        const page = pages.find(p => p.file === file);
        assert.match(plain(page.body), /30[- ](years?|yrs?)/i, file);
    }
});

test('panel product warranty is 10 years, never 12', () => {
    assert.deepEqual(phrases(/\b12[- ]?(years?|yrs?)\b[- ](on (the )?)?(panel |module )?(product|for product)/gi), []);
    assert.deepEqual(phrases(/product( warranty| cover| term)?,? (is |of |lasts |runs )?12[- ]?(years?|yrs?)/gi), []);
});

test('we promise a response within 48 hours, nothing faster', () => {
    assert.deepEqual(phrases(/within (24 hours|hours, not days)/gi), []);
});

test('inverter warranty is 5 years, never 8 to 10', () => {
    assert.deepEqual(phrases(/\b8\s?(to|-|–)\s?10[- ]?(years?|yrs?)/gi), []);
});

test('no products Ray2Volt does not supply are offered', () => {
    assert.deepEqual(offenders(/(we|ray2volt)[^.<]{0,60}(supply|install|offer|sell)[^.<]{0,40}(solar water heaters?|solar street ?lights?|solar fencing|PM-KUSUM pumps?)/i), []);
});

test('the Tirupati page no longer claims to be the "best" company', () => {
    const page = pages.find(p => p.file === 'solar-in-tirupati.html');
    assert.ok(page, 'solar-in-tirupati.html exists');
    assert.doesNotMatch(page.body, /Best Solar Company/i);
});

test('payback follows the owner ranges outside the worked examples', () => {
    const notExample = file => notCaseStudy(file) && file !== 'investor.html';
    assert.deepEqual(offenders(/3\.2 (to|[–-]) 4\.2 years|3\.5 to 4\.5 years|in under 4 years|payback[^.<]{0,40}3 to 4 years/i, notExample), []);
});
