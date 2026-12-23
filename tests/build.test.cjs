// The small copies visitors get match the files people edit: node --test tests/build.test.cjs
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { spawnSync } = require('node:child_process');
const { source } = require('../_build/page.cjs');

const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const pages = ['', 'blog/', 'te/'].flatMap(folder => fs.readdirSync(path.join(root, folder))
    .filter(name => name.endsWith('.html') && !name.startsWith('_')).map(name => folder + name));

test('pages are up to date with the stylesheets and scripts', { skip: !fs.existsSync(path.join(root, '_build/node_modules')) && 'run npm install in _build first' }, () => {
    const run = spawnSync(process.execPath, [path.join(root, '_build/build.mjs'), '--check'], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stderr);
});

test('every page carries its own CSS and asks for no stylesheet or outside font', () => {
    for (const page of pages.filter(name => name !== 'ray2volt-3d.html')) {
        const html = read(page);
        assert.equal(html.split('<style data-built>').length - 1, 1, page);
        assert.doesNotMatch(html, /<link\b[^>]*rel="stylesheet"/, page);
        assert.doesNotMatch(html, /fonts\.(googleapis|gstatic)\.com/, page);
        assert.match(source(html), /<link rel="stylesheet" href="(\.\.\/)?fonts\.css">\n\s*<link rel="stylesheet" href="(\.\.\/)?styles\.css">/, page);
        for (const [, folder, name] of html.matchAll(/<script\b[^>]*\bsrc="((?:\.\.\/)?)([^"]+)"/g)) {
            assert.match(name, /^min\/[\w-]+\.js\?v=[\w-]{8}$/, page);
            assert.equal(folder, page.includes('/') ? '../' : '', page);
            assert.ok(fs.existsSync(path.join(root, name.split('?')[0])), page + ' ' + name);
        }
        for (const [, href] of html.matchAll(/<link rel="preload" href="([^"]+)"/g)) assert.ok(fs.existsSync(path.join(root, href)), page + ' ' + href);
    }
});

test('every picture a page can ask for exists', () => {
    for (const page of pages) {
        const folder = path.posix.dirname(page);
        for (const [, set] of read(page).matchAll(/\b(?:imagesrcset|srcset)="([^"]*)"/g)) {
            for (const entry of set.split(', ')) {
                assert.ok(fs.existsSync(path.join(root, folder, entry.split(' ')[0])), page + ' ' + entry);
            }
        }
    }
});

// ── The copies kept on the visitor's device (sw.js) ──────────
function worker() {
    const handlers = {};
    const context = { URL, Date, Infinity, Promise, location: { origin: 'https://ray2voltsolar.com' }, caches: {}, fetch: () => Promise.reject(new Error('not in this test')) };
    context.self = { addEventListener: (type, run) => { handlers[type] = run; }, clients: {} };
    vm.runInNewContext(read('sw.js'), context);
    return request => {
        let answered = false;
        handlers.fetch({ request: { method: 'GET', mode: 'no-cors', headers: { has: () => false }, ...request }, respondWith: answer => { answered = true; answer.catch(() => {}); }, waitUntil() {} });
        return answered;
    };
}

test('the worker answers for pages, scripts, fonts and pictures only', () => {
    const answers = worker();
    const site = 'https://ray2voltsolar.com';
    for (const url of ['/', '/contact.html', '/blog/solar-loans-in-india.html?x=1']) assert.equal(answers({ url: site + url, mode: 'navigate' }), true, url);
    for (const url of ['/min/script.js?v=abcdefgh', '/fonts/gsf-core.woff2', '/images/r3d/home.webp']) assert.equal(answers({ url: site + url }), true, url);
    for (const url of ['/thank-you.html', '/commercial-solar-thank-you.html', '/ray2volt-3d.html', '/documents/a.pdf']) assert.equal(answers({ url: site + url, mode: 'navigate' }), false, url);
    assert.equal(answers({ url: 'https://api.web3forms.com/submit', method: 'POST' }), false, 'forms');
    assert.equal(answers({ url: site + '/contact.html', method: 'POST', mode: 'navigate' }), false, 'posts');
    assert.equal(answers({ url: 'https://www.googletagmanager.com/gtm.js?id=GTM-5BX8QZ4R' }), false, 'other sites');
});

test('a thank-you page never opens early', () => {
    const js = read('script.js');
    const rules = js.slice(js.indexOf('function initNextPage'), js.indexOf('// The worker runs on the live site only'));
    assert.match(rules, /not: \{ href_matches: \['\/\*thank-you\*'/);
    assert.match(js, /const LEAVE = \/thank-you\|ray2volt-3d\/;/);
});

test('the power flow finds its pictures from both copies of its script', () => {
    const line = read('energy-flow.js').match(/const FOLDER = (new URL\(.*\)\.href);/)[1];
    for (const file of ['energy-flow.js', 'min/energy-flow.js?v=abcdefgh']) {
        const found = vm.runInNewContext(line, { URL, document: { currentScript: { src: 'https://ray2voltsolar.com/' + file } }, location: {} });
        assert.equal(found, 'https://ray2voltsolar.com/images/r3d/flow/', file);
    }
    assert.ok(fs.existsSync(path.join(root, 'images/r3d/flow/business-noon-kit.webp')));
});
