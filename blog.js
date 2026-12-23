/* ==========================================================================
   Ray2Volt Solar — Blog behaviour
   Loaded on blog.html and on every blog/<slug>.html page.
   Every block is guarded so it silently no-ops when its markup is absent.
   ========================================================================== */

(function () {
    'use strict';

    // ──────────────────────────────────────────────────────────
    // 1. Category filtering (blog.html index)
    // ──────────────────────────────────────────────────────────
    function initFilters() {
        const filters = document.querySelectorAll('.blog-filter');
        const cards = document.querySelectorAll('.blog-card[data-category]');
        if (!filters.length || !cards.length) return;

        const empty = document.querySelector('.blog-empty');

        filters.forEach(function (button) {
            button.addEventListener('click', function () {
                const want = this.dataset.filter || 'all';

                filters.forEach(function (b) { b.classList.remove('active'); });
                this.classList.add('active');

                let shown = 0;
                cards.forEach(function (card) {
                    const match = want === 'all' || card.dataset.category === want;
                    card.classList.toggle('is-hidden', !match);
                    if (match) shown++;
                });

                if (empty) empty.hidden = shown !== 0;
            });
        });
    }

    // ──────────────────────────────────────────────────────────
    // 2. Table-of-contents scroll spy (post pages)
    // ──────────────────────────────────────────────────────────
    function initTocSpy() {
        const links = document.querySelectorAll('.toc a[href^="#"]');
        if (!links.length) return;

        const sections = [];
        links.forEach(function (link) {
            const target = document.getElementById(link.getAttribute('href').slice(1));
            if (target) sections.push({ link: link, target: target, top: 0 });
        });
        if (!sections.length) return;

        // Positions are read when the reader scrolls, not while the page opens
        function measure() {
            const scrollY = window.scrollY;
            for (const section of sections) {
                section.top = section.target.getBoundingClientRect().top + scrollY;
            }
        }

        // Highlight the last heading scrolled past, so a link stays active for the
        // whole section rather than only while its heading is on screen.
        let current = null;

        function sync() {
            measure();
            const line = window.scrollY + 140;
            let found = sections[0];
            for (const section of sections) {
                if (section.top <= line) {
                    found = section;
                } else {
                    break;
                }
            }
            if (found === current) return;
            current = found;
            links.forEach(function (l) { l.classList.remove('active'); });
            found.link.classList.add('active');
        }

        // Throttled on a timestamp rather than requestAnimationFrame, so it still
        // updates in a backgrounded tab where frame callbacks never fire.
        let last = 0;
        let pending = 0;
        function onScroll() {
            const now = Date.now();
            if (now - last >= 100) {
                last = now;
                sync();
                return;
            }
            if (pending) return;
            pending = window.setTimeout(function () {
                pending = 0;
                last = Date.now();
                sync();
            }, 100);
        }

        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll, { passive: true });
        links[0].classList.add('active');
        current = sections[0];
    }

    // ──────────────────────────────────────────────────────────
    // 3. Quick read (post pages)
    //    Each section keeps its first paragraph, figures, tables and callouts;
    //    the longer text folds behind a button. The whole article is always in
    //    the page, so search engines, find-in-page and printing still see it.
    // ──────────────────────────────────────────────────────────
    const KEEP = 'figure, .ig-grid, .ig-tiles, .ig-stats, .table-wrap, .callout, .deadline, .key-takeaways, .post-hero, .ig-keep';
    const END = '.faq-list, .author-box, .post-cta';
    const FOLD_MIN_WORDS = 45;
    const WORDS_PER_MINUTE = 220;

    // Words a person reads: equation markup and the labels of drawings do not count
    function wordsIn(el) {
        const count = function (node) { return (node.textContent.match(/\S+/g) || []).length; };
        let words = count(el);
        el.querySelectorAll('math, svg').forEach(function (node) { words -= count(node); });
        return words;
    }

    function initQuickRead() {
        const body = document.querySelector('.post-body');
        if (!body) return;

        // Split the article at its h2 headings
        const parts = [{ head: null, items: [] }];
        for (const el of Array.from(body.children)) {
            if (el.matches(END)) break;
            if (el.matches('h2')) parts.push({ head: el, items: [] });
            else parts[parts.length - 1].items.push(el);
        }

        const sections = [];
        let kept = 0;
        let total = 0;

        parts.forEach(function (part, index) {
            let seenIntro = false;
            let leadsOn = false;
            let afterEquation = false;
            const extra = [];
            part.items.forEach(function (el) {
                const count = wordsIn(el);
                total += count;
                const isIntro = !seenIntro && el.matches('p:not(.callout)');
                if (isIntro) seenIntro = true;
                // "The optimal load is:" or "the voltage gain is" needs the line that
                // follows it, and "where D is the duty cycle" belongs to its equation
                const follows = afterEquation && el.matches('p') && /^\s*[a-z]/.test(el.textContent);
                const keep = isIntro || leadsOn || follows || el.matches(KEEP);
                const isEquation = el.matches('.equation');
                afterEquation = keep && isEquation;
                leadsOn = keep && (isEquation ? /:\s*$/.test(el.textContent)
                    : el.matches('p') && !/[.!?)"'\u201d\u2019]\s*$/.test(el.textContent));
                if (keep) kept += count;
                else extra.push(el);
            });
            // A heading or two with nothing under it is not worth a button
            const words = extra.reduce(function (sum, el) { return sum + wordsIn(el); }, 0);
            if (words < FOLD_MIN_WORDS) {
                kept += words;
                return;
            }

            const folds = [];
            extra.forEach(function (el) {
                const last = folds[folds.length - 1];
                if (last && last.nextElementSibling === el) {
                    last.appendChild(el);
                    return;
                }
                const fold = document.createElement('div');
                fold.className = 'qr-fold';
                fold.id = 'qr-' + index + '-' + folds.length;
                el.before(fold);
                fold.appendChild(el);
                folds.push(fold);
            });

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'qr-more';
            button.setAttribute('aria-controls', folds.map(function (f) { return f.id; }).join(' '));
            const lastItem = part.items[part.items.length - 1];
            const lastFold = folds[folds.length - 1];
            (lastFold.contains(lastItem) ? lastFold : lastItem).after(button);

            const section = {
                open: true,
                set: function (open) {
                    section.open = open;
                    folds.forEach(function (fold) {
                        if (open) fold.removeAttribute('hidden');
                        else fold.setAttribute('hidden', 'until-found');
                    });
                    button.setAttribute('aria-expanded', String(open));
                    button.textContent = open ? 'Show less' : (part.head ? 'Read this section in full' : 'Read the full introduction');
                },
                holds: function (el) { return folds.some(function (f) { return f.contains(el); }); }
            };
            button.addEventListener('click', function () {
                section.set(!section.open);
                window.dispatchEvent(new Event('resize'));
            });
            folds.forEach(function (fold) {
                fold.addEventListener('beforematch', function () { section.set(true); });
            });
            sections.push(section);
        });

        if (!sections.length) return;

        const minutes = function (words) { return Math.max(1, Math.round(words / WORDS_PER_MINUTE)); };
        const bar = document.createElement('div');
        bar.className = 'qr-bar';
        bar.innerHTML = '<span>Short on time? Start with the pictures and key points.</span>' +
            '<div class="qr-switch" role="group" aria-label="How much to show">' +
            '<button type="button" data-mode="quick">Quick read, ' + minutes(kept) + ' min</button>' +
            '<button type="button" data-mode="full">Full guide, ' + minutes(total) + ' min</button></div>';
        body.prepend(bar);
        const buttons = bar.querySelectorAll('button');

        function setMode(mode) {
            sections.forEach(function (s) { s.set(mode === 'full'); });
            buttons.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.mode === mode)); });
            window.dispatchEvent(new Event('resize'));
        }

        buttons.forEach(function (b) {
            b.addEventListener('click', function () {
                setMode(b.dataset.mode);
                try { localStorage.setItem('r2v-read', b.dataset.mode); } catch (e) { /* private mode */ }
            });
        });

        let saved = null;
        try { saved = localStorage.getItem('r2v-read'); } catch (e) { /* private mode */ }
        setMode(saved === 'full' ? 'full' : 'quick');

        // A link to something inside a fold opens that section first
        function openHash() {
            let target = null;
            try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return; }
            if (!target) return;
            sections.forEach(function (s) {
                if (!s.open && s.holds(target)) {
                    s.set(true);
                    target.scrollIntoView();
                }
            });
        }
        window.addEventListener('hashchange', openHash);
        openHash();
    }

    function init() {
        initFilters();
        initQuickRead();
        initTocSpy();
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
