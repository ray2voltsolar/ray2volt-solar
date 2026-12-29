// Exercise the shipped pages and actual worker code. Run from the site root
// with node --test tests/performance.test.cjs (no browser or encoder needed).
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { gzipSync } = require('node:zlib');
const { source } = require('../_build/page.cjs');

const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const pages = ['', 'blog/', 'te/'].flatMap(folder => fs.readdirSync(path.join(root, folder))
    .filter(name => name.endsWith('.html') && !name.startsWith('_')).map(name => folder + name));
const attr = (tag, key) => tag.match(new RegExp('\\s' + key + '="([^"]+)"'))?.[1];

test('the initial image request matches the visible picture, including on mobile forms', () => {
    for (const page of pages) {
        const html = read(page);
        const preloads = html.match(/<link rel="preload" as="image"[^>]*>/g) || [];
        const hero = html.match(/<img [^>]*fetchpriority="high"[^>]*>/)?.[0];
        assert.equal(preloads.length, hero ? 1 : 0, page);
        if (!hero) continue;
        const before = html.slice(0, html.indexOf(hero));
        const picture = before.slice(before.lastIndexOf('<picture'));
        const avif = picture.match(/<source [^>]*type="image\/avif"[^>]*>/)?.[0];
        assert.ok(avif, page);
        const [preload] = preloads;
        assert.equal(attr(preload, 'type'), 'image/avif', page);
        assert.equal(attr(preload, 'imagesrcset'), attr(avif, 'srcset'), page);
        assert.equal(attr(preload, 'imagesizes'), attr(avif, 'sizes'), page);
        assert.ok(html.indexOf(preload) < html.indexOf('<style data-built>'), page);
        if (/<section class="page-header [^"]*is-form/.test(html)) {
            assert.equal(attr(preload, 'media'), '(min-width: 769px)', page);
            assert.equal(attr(hero, 'loading'), 'lazy', page);
        } else {
            assert.equal(attr(preload, 'media'), undefined, page);
            assert.notEqual(attr(hero, 'loading'), 'lazy', page);
        }
    }
});

function checkWidth(file, width) {
    const bytes = fs.readFileSync(file);
    assert.equal(bytes.toString('ascii', 4, 12), 'ftypavif', file);
    const size = bytes.indexOf('ispe');
    assert.ok(size > 0, file);
    assert.equal(bytes.readUInt32BE(size + 8) + 'w', width, file);
}

test('AVIF variants have the advertised widths and leave the WebP fallback intact', () => {
    const seen = new Set();
    for (const page of pages) {
        for (const [, avif, fallback] of read(page).matchAll(/<source data-built type="image\/avif" ([^>]+)>([^]*?)<\/picture>/g)) {
            assert.match(fallback, /srcset="[^"]+\.webp /, page);
            assert.match(fallback, /<img [^>]*\bsrc="/, page);
            for (const entry of attr(' ' + avif, 'srcset').split(', ')) {
                const [file, width] = entry.split(' ');
                const full = path.join(root, path.dirname(page), file);
                if (seen.has(full)) continue;
                seen.add(full);
                checkWidth(full, width);
            }
        }
    }
    assert.ok(seen.size > 0);
});

test('closing panels and every power flow scene have both sizes and a WebP fallback', () => {
    for (const size of [640, 960]) {
        const file = 'images/r3d/cta-' + size + 'w.avif';
        checkWidth(path.join(root, file), size + 'w');
        assert.ok(read('index.html').includes(file));
    }
    assert.ok(read('index.html').includes('images/r3d/cta.webp'));
    const dir = path.join(root, 'images/r3d/flow');
    for (const name of fs.readdirSync(dir).filter(name => name.endsWith('.webp'))) {
        const stem = name.replace(/(-640)?\.webp$/, '');
        const width = name.endsWith('-640.webp') ? '640w' : '1120w';
        checkWidth(path.join(dir, stem + '-' + width + '.avif'), width);
    }
});

test('inline CSS stays within 24 KiB compressed and keeps variables referenced by SVG and inline styles', () => {
    const defined = new Set();
    for (const file of fs.readdirSync(root).filter(f => f.endsWith('.css'))) {
        for (const [, key] of read(file).matchAll(/(--[\w-]+)\s*:/g)) defined.add(key);
    }
    for (const page of pages) {
        const html = read(page);
        const css = html.match(/<style data-built>([^]*?)<\/style>/)[1];
        assert.ok(gzipSync(css).length <= 24 * 1024, page);
        const used = new Set(Array.from(html.matchAll(/var\(\s*(--[\w-]+)\s*\)/g), m => m[1]));
        for (const key of used) {
            if (defined.has(key)) assert.ok(css.includes(key + ':'), page + ' ' + key);
        }
    }
});

test('offscreen widgets stay inert until needed and round-trip to editable scripts', () => {
    for (const page of pages) {
        const html = read(page);
        for (const name of ['energy-flow', 'bill-story']) {
            if (!html.includes('data-' + name)) continue;
            const tag = html.match(new RegExp('<template data-widget="' + name + '">(<script [^>]+></script>)</template>'));
            assert.ok(tag, page + ' ' + name);
            assert.equal(html.split(tag[1]).length, 2, page);
            assert.ok(source(html).includes('<script src="' + name + '.js" defer></script>'), page);
        }
    }
});

test('a tap and a navigation share an in-flight fetch, and warm-up respects cache boundaries', async () => {
    const origin = 'https://ray2voltsolar.com';
    const handlers = {};
    const requests = [];
    const saved = new Map();
    let complete;
    const pending = new Promise(resolve => { complete = resolve; });
    const response = { type: 'basic', status: 200, ok: true, clone() { return { ...this }; } };
    const context = {
        self: { addEventListener(type, fn) { handlers[type] = fn; } },
        location: { origin }, URL,
        caches: {
            match: async key => saved.get(key),
            open: async () => ({ put: async (key, value) => saved.set(key, value), keys: async () => [...saved.keys()] })
        },
        fetch: async (url, options) => {
            requests.push({ url, options });
            return url.endsWith('.html') ? pending : response;
        }
    };
    vm.runInNewContext(read('sw.js'), context);
    const waits = [];
    const waitUntil = work => waits.push(work);
    const keep = ['/contact.html', '/thank-you.html', '/commercial-solar-thank-you.html', '/ray2volt-3d.html', 'https://other.example/'];
    const image = '/images/r3d/factory-640w.avif';
    handlers.message({ data: { keep, files: [image, '/private.json', 'https://other.example/images/private.avif'] }, waitUntil });
    handlers.message({ data: { keep }, waitUntil });
    await new Promise(resolve => setImmediate(resolve));
    let answer;
    const request = { method: 'GET', mode: 'navigate', url: origin + '/contact.html?utm_source=ad', headers: new Headers() };
    handlers.fetch({ request, waitUntil, respondWith(result) { answer = result; } });
    complete(response);
    assert.equal((await answer).status, 200);
    await Promise.all(waits);
    assert.deepEqual(requests.map(r => r.url).sort(), [origin + '/contact.html', origin + image]);
    assert.equal(requests.find(r => r.url.endsWith('.avif')).options.cache, 'only-if-cached');
    assert.ok(saved.has(origin + image));
    assert.ok(saved.has(origin + '/contact.html'));
    assert.ok(!saved.has(request.url));
});

test('the playbook keeps the solved and fixed-tariff results of all five models', () => {
    const html = read('share/fdre-rtc-playbook.html');
    const model = html.slice(html.indexOf('const MONTHS'), html.indexOf('/* ================= UI helpers'));
    const inputs = html.slice(html.indexOf('const PRESETS'), html.indexOf('const FIN_CTLS'));
    const { simulate, finance, PRESETS, FIN_DEFAULT } = vm.runInNewContext(
        model + inputs + '\n({ simulate, finance, PRESETS, FIN_DEFAULT })');
    // Tariff, minimum debt service coverage and equity IRR at ₹4.90/kWh,
    // measured before the optimization that skips redundant solver passes.
    const expected = {
        ex:   [4.875231043975, 1.212977559324, 0.131718673305],
        lean: [4.918731602573, 1.205100857996, 0.128714454628],
        sb:   [5.479232475165, 1.225235734796, 0.092910961517],
        rtc:  [4.618480009356, 1.206125971481, 0.154742003203],
        load: [5.536620562317, 1.213748587009, 0.088323132468]
    };
    for (const [name, [tariff, coverage, irr]] of Object.entries(expected)) {
        const { c } = PRESETS.find(p => p.k === name);
        const sim = simulate(c);
        const solved = finance(sim, c, FIN_DEFAULT);
        const fixed = finance(sim, c, FIN_DEFAULT, 4.9);
        assert.ok(Math.abs(solved.T - tariff) < 1e-9, name);
        assert.ok(Math.abs(solved.minDSCR - coverage) < 1e-9, name);
        assert.ok(Math.abs(fixed.res.eqIRR - irr) < 1e-9, name);
        assert.deepEqual(fixed.res, solved.run(4.9), name);
        assert.equal(fixed.res.rows.length, 25, name);
    }
});
