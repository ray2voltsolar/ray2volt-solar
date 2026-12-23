// Opens the site from the visitor's own device after the first visit.
//   Pages    shown at once from the kept copy; the live one is fetched behind
//            it and replaces it. script.js swaps it in if nobody has begun to read.
//   Scripts  and fonts carry a version or never change, so the copy is enough.
//   Pictures shown from the copy, checked again after a day.
// Forms, other sites and the thank-you pages never pass through here.
// To switch it off: replace this file with one that calls
// self.registration.unregister() and deletes the caches.
const PAGES = 'r2v-pages-1';
const FILES = 'r2v-files-1';
const PICTURES = 'r2v-pictures-1';
const LIMIT = { [PAGES]: 60, [FILES]: 40, [PICTURES]: 90 };
const DAY = 864e5;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith('r2v-') && !LIMIT[name]) await caches.delete(name);
    await self.clients.claim();
})()));

const good = response => response.ok && response.type === 'basic' && !response.redirected && response.status === 200;

async function store(name, key, response) {
    const cache = await caches.open(name);
    await cache.put(key, response);
    const keys = await cache.keys();
    for (const old of keys.slice(0, Math.max(0, keys.length - LIMIT[name]))) await cache.delete(old);
}

const isPage = url => /(\/|\.html)$/.test(url.pathname) && !/thank-you|ray2volt-3d/.test(url.pathname);

// Fetch the live page and keep it; true when it differs from the copy
async function refresh(key, had) {
    const response = await fetch(key, { cache: 'no-cache' });
    if (response.status === 404 || response.status === 410) await (await caches.open(PAGES)).delete(key);
    if (!good(response)) return false;
    const tag = response.headers.get('etag');
    if (had && tag && tag === had.headers.get('etag')) return false;
    const [now, before] = await Promise.all([response.clone().text(), had ? had.text() : '']);
    await store(PAGES, key, response);
    return Boolean(had) && now !== before;
}

async function page(event, url) {
    // The pages are the same whatever follows the "?"
    const key = url.origin + url.pathname;
    const had = await caches.match(key, { cacheName: PAGES });
    if (!had) {
        const response = await fetch(event.request);
        if (good(response)) event.waitUntil(store(PAGES, key, response.clone()));
        return response;
    }
    event.waitUntil(refresh(key, had.clone()).then(async changed => {
        if (!changed) return;
        const id = event.resultingClientId || event.clientId;
        const client = id && await self.clients.get(id);
        if (client) client.postMessage({ updated: url.pathname });
    }).catch(() => { /* offline: the copy is what there is */ }));
    return had;
}

// Which box a request belongs in: scripts and fonts, pictures, or none
function box(url) {
    if ((url.pathname.startsWith('/min/') && url.search) || /^\/fonts\/.*\.woff2$/.test(url.pathname)) return FILES;
    return /^\/images\/.*\.(webp|svg|png|jpe?g)$/.test(url.pathname) ? PICTURES : '';
}

async function file(event, name, oldest) {
    const had = await caches.match(event.request.url, { cacheName: name });
    const fetchNew = async () => {
        const response = await fetch(event.request);
        if (good(response)) event.waitUntil(store(name, event.request.url, response.clone()));
        return response;
    };
    if (!had) return fetchNew();
    if (Date.now() - Date.parse(had.headers.get('date') || 0) > oldest) event.waitUntil(fetchNew().catch(() => { /* offline */ }));
    return had;
}

self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);
    if (request.method !== 'GET' || url.origin !== location.origin || request.headers.has('range')) return;
    let answer;
    if (request.mode === 'navigate') {
        if (isPage(url)) answer = page(event, url);
    } else if (box(url)) {
        answer = file(event, box(url), box(url) === FILES ? Infinity : DAY);
    }
    // Whatever goes wrong with the copies, the live site is still there
    if (answer) event.respondWith(answer.catch(() => fetch(request)));
});

self.addEventListener('message', event => {
    if (!event.data || !Array.isArray(event.data.keep)) return;
    event.waitUntil((async () => {
        for (const path of event.data.keep.slice(0, 12)) {
            const url = new URL(path, location.origin);
            if (url.origin !== location.origin || !isPage(url)) continue;
            const key = url.origin + url.pathname;
            if (!await caches.match(key, { cacheName: PAGES })) await refresh(key).catch(() => {});
        }
        // Already on the device from the page that is open, so this costs no data
        for (const name of (event.data.files || []).slice(0, 40)) {
            const url = new URL(name, location.origin);
            url.hash = '';
            if (url.origin !== location.origin || !box(url) || await caches.match(url.href, { cacheName: box(url) })) continue;
            const response = await fetch(url.href).catch(() => null);
            if (response && good(response)) await store(box(url), url.href, response);
        }
    })());
});
