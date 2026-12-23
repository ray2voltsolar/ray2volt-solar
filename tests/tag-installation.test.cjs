const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
function htmlFiles(folder) {
    return fs.readdirSync(folder, { withFileTypes: true }).flatMap(entry => {
        if (entry.name.startsWith('.') || entry.name === 'scratchpads' || entry.name === 'node_modules') return [];
        const file = path.join(folder, entry.name);
        return entry.isDirectory() ? htmlFiles(file) : entry.name.endsWith('.html') ? [file] : [];
    });
}
const pages = htmlFiles(root).map(file => ({ name: path.relative(root, file), html: fs.readFileSync(file, 'utf8') }));

const GTM = 'https://www.googletagmanager.com/gtm.js?id=GTM-5BX8QZ4R';
const loaderOf = html => [...html.matchAll(/<script>([\s\S]*?)<\/script>/gi)].filter(match => match[1].includes('gtm.js?id='));

// Run a page's loader as a browser would and list what it has added to the page
function open(code, { search = '', pathname = '/', readyState = 'loading', prerendering = false } = {}) {
    const added = [];
    const listeners = {};
    const listen = (type, run) => { (listeners[type] ||= []).push(run); };
    const context = {
        window: { location: { search, pathname }, addEventListener: listen, requestIdleCallback: run => run() },
        document: { readyState, prerendering, addEventListener: listen, createElement: tag => ({ tag }), head: { appendChild: node => added.push(node) } }
    };
    vm.runInNewContext(code, context);
    return { added, fire: type => (listeners[type] || []).splice(0).forEach(run => run()) };
}

test('every HTML page and template loads the requested GTM container exactly once, from its head', () => {
    assert.ok(pages.length > 0);
    for (const { name, html } of pages) {
        const loaders = loaderOf(html);
        assert.equal(loaders.length, 1, name);
        assert.equal(html.split('googletagmanager.com/gtm.js').length - 1, 1, name + ' names the container once');
        const headStart = html.search(/<head\b/i);
        const headEnd = html.search(/<\/head>/i);
        assert.ok(headStart < loaders[0].index && loaders[0].index < headEnd, name);
        assert.doesNotMatch(html, /gtag\(\s*['"]config['"]/, name);

        const page = open(loaders[0][1]);
        assert.equal(page.added.length, 0, name + ' waits for the page to open');
        page.fire('load');
        page.fire('pointerdown');
        page.fire('keydown');
        assert.equal(page.added.length, 1, name + ' loads once, whatever happens');
        assert.equal(page.added[0].tag, 'script', name);
        assert.equal(page.added[0].src, GTM, name);
        assert.equal(page.added[0].async, true, name);
    }
});

test('GTM loads at once after an ad click, on a thank-you page and in Tag Assistant', () => {
    const code = loaderOf(pages.find(page => page.name === 'index.html').html)[0][1];
    for (const visit of [{ search: '?gclid=x' }, { search: '?a=1&gbraid=x' }, { search: '?wbraid=x' }, { search: '?utm_source=google' },
        { search: '?gtm_debug=1' }, { pathname: '/thank-you.html' }, { pathname: '/commercial-solar-thank-you.html' }]) {
        assert.equal(open(code, visit).added.length, 1, JSON.stringify(visit));
    }
    const tap = open(code);
    tap.fire('pointerdown');
    assert.equal(tap.added.length, 1, 'a tap before the page has finished loading');
    assert.equal(open(code, { readyState: 'complete' }).added.length, 1, 'a page that is already open');
});

test('a page drawn in the background is not counted until it is opened', () => {
    const code = loaderOf(pages.find(page => page.name === 'index.html').html)[0][1];
    const page = open(code, { prerendering: true, readyState: 'complete', search: '?gclid=x' });
    page.fire('load');
    assert.equal(page.added.length, 0);
    page.fire('prerenderingchange');
    assert.equal(page.added.length, 1);
});

test('GTM startup precedes the async loader and preserves the existing event queue', () => {
    for (const { name, html } of pages) {
        const initializer = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)]
            .find(match => match[1].includes("'gtm.start'"));
        assert.ok(initializer, name);
        assert.ok(initializer.index < loaderOf(html)[0].index, name);
        const held = { event: 'already_queued' };
        const queue = [held];
        const context = { dataLayer: queue };
        context.window = context;
        vm.runInNewContext(initializer[1], context);
        assert.equal(context.dataLayer, queue, name);
        assert.equal(queue[0], held, name);
        assert.equal(queue[1].event, 'gtm.js', name);
        assert.equal(typeof queue[1]['gtm.start'], 'number', name);
        assert.equal(queue[2][0], 'js', name);
        context.gtag('event', 'generate_lead', { form_id: 'quote-form' });
        assert.equal(queue[3][1], 'generate_lead', name);
    }
});

test('every HTML page places the matching noscript fallback immediately inside its body', () => {
    for (const { name, html } of pages) {
        assert.equal((html.match(/googletagmanager\.com\/ns\.html\?id=/g) || []).length, 1, name);
        assert.match(html, /<body\b[^>]*>\s*<!-- Google Tag Manager \(noscript\) -->\s*<noscript><iframe src="https:\/\/www\.googletagmanager\.com\/ns\.html\?id=GTM-5BX8QZ4R"\s+height="0" width="0" style="display:none;visibility:hidden"><\/iframe><\/noscript>/i, name);
    }
});
