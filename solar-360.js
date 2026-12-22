/* Turn the model with a finger: a swing of pre-rendered frames.
   <div class="turn" data-model="home" data-frames="25" data-start="12"><img src="…/home/12.webp" alt="…" width="720" height="540"></div>
   Frames sit beside the picture (00.webp, 01.webp…); a higher number is the model turned further to the right.
   Several of them, each with data-name, inside <div class="turn-set" aria-label="…"> get a tab strip.
   data-words="hint|slider name|from the left|from the front|from the right" replaces the English on either. */
(function () {
    'use strict';
    const net = navigator.connection || {};
    const thrifty = net.saveData || /2g/.test(net.effectiveType);
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    const mouse = matchMedia('(hover: hover) and (pointer: fine)').matches;
    const STEP = 5;                 // degrees between frames
    let used = false;               // someone has turned a model on this page
    let nudged = thrifty;
    let count = 0;

    const make = (tag, cls, parent) => {
        const el = document.createElement(tag);
        el.className = cls;
        if (parent) parent.append(el);
        return el;
    };
    const idle = (run) => {
        const go = () => (window.requestIdleCallback ? requestIdleCallback(run, { timeout: 4000 }) : setTimeout(run, 1200));
        if (document.readyState === 'complete') go(); else addEventListener('load', go, { once: true });
    };

    function turn(box) {
        const img = box.querySelector('img');
        const path = img && (img.getAttribute('src') || '').match(/^(.*?)(\d+)(\.\w+)$/);
        const total = +box.dataset.frames;
        if (!path || !(total > 1)) return;

        const words = (box.dataset.words || (box.closest('[data-words]') || box).dataset.words ||
            (mouse ? 'Drag' : 'Swipe') + ' to turn|Turn the model|from the left|from the front|from the right').split('|');
        const start = Math.min(total - 1, +(box.dataset.start || path[2]));
        const frames = [];          // undefined: not asked for, 0: on its way or failed, image: ready
        let at = start;             // where the finger is, in frames, with its fraction
        let shown = start;
        let near = false;
        let woken = false;
        let loading = 0;
        let queued = 0;
        let play = 0;

        const stage = make('div', 'turn__stage');
        img.before(stage);
        stage.append(img);
        const canvas = make('canvas', 'turn__view', stage);
        canvas.width = img.getAttribute('width') || 720;
        canvas.height = img.getAttribute('height') || 540;
        canvas.setAttribute('aria-hidden', 'true');
        const pen = canvas.getContext('2d');
        const hint = make('span', 'turn__hint', stage);
        hint.setAttribute('aria-hidden', 'true');
        hint.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 8l-4 4 4 4M17 8l4 4-4 4M3 12h18"/></svg>';
        hint.append(words[0]);

        /* A native range is a slider to every screen reader and keyboard */
        const range = make('input', 'turn__range', box);
        range.type = 'range';
        range.max = total - 1;
        range.value = start;
        range.setAttribute('aria-label', words[1]);

        function paint() {
            queued = 0;
            const want = Math.round(at);
            let best = -1;
            frames.forEach((f, i) => { if (f && (best < 0 || Math.abs(i - want) < Math.abs(best - want))) best = i; });
            if (best < 0 || best === shown) return;
            pen.drawImage(frames[best], 0, 0, canvas.width, canvas.height);
            shown = best;
        }

        function show(value) {
            at = Math.max(0, Math.min(total - 1, value));
            const i = Math.round(at);
            const deg = Math.round(i - (total - 1) / 2) * STEP;
            range.value = i;
            range.setAttribute('aria-valuetext', deg ? Math.abs(deg) + '° ' + words[deg > 0 ? 2 : 4] : words[3]);
            if (!queued) queued = requestAnimationFrame(paint);
            load();
        }

        /* Nearest frames first; on a thrifty connection only the one being looked at */
        function load() {
            while (near && woken && loading < 4) {
                const want = Math.round(at);
                let pick = -1;
                for (let i = 0; i < total; i++) {
                    if (frames[i] === undefined && (pick < 0 || Math.abs(i - want) < Math.abs(pick - want))) pick = i;
                }
                if (pick < 0 || (thrifty && pick !== want)) return;
                const f = new Image();
                frames[pick] = 0;
                loading++;
                f.src = path[1] + String(pick).padStart(path[2].length, '0') + path[3];
                f.decode().then(() => {
                    frames[pick] = f;
                    if (!queued) queued = requestAnimationFrame(paint);
                }, () => {}).then(() => { loading--; load(); nudge(); });
            }
        }
        const wake = () => { woken = true; load(); };

        function touched() {
            cancelAnimationFrame(play);
            play = 0;
            used = nudged = true;
            document.querySelectorAll('.turn').forEach((t) => t.classList.add('is-used'));
        }

        /* Once per page, a small sway shows that the picture turns */
        let seen = false;
        function nudge() {
            const reach = [1, 2, 3].every((d) => frames[start - d] && frames[start + d]);
            if (nudged || used || still.matches || !seen || !reach) return;
            nudged = true;
            let t0 = 0;
            const sway = (t) => {
                t0 = t0 || t;
                const p = Math.min(1, (t - t0) / 2200);
                show(start + 3.4 * Math.sin(p * 2 * Math.PI) * Math.sin(p * Math.PI));
                play = p < 1 ? requestAnimationFrame(sway) : 0;
            };
            play = requestAnimationFrame(sway);
        }

        /* The finger moves the picture directly; up and down still scrolls the page */
        let from = null;
        stage.addEventListener('pointerdown', (e) => {
            if (!e.isPrimary || e.button) return;
            from = { x: e.clientX, live: false };
            wake();
        });
        stage.addEventListener('pointermove', (e) => {
            if (!from || !e.isPrimary) return;
            const dx = e.clientX - from.x;
            if (!from.live) {
                if (Math.abs(dx) < 6) return;
                from = { x: e.clientX, live: true };
                touched();
                stage.setPointerCapture(e.pointerId);
                box.classList.add('is-held');
                return;
            }
            from.x = e.clientX;
            show(at + dx / Math.min(stage.clientWidth, 560) * total);
        });
        const drop = () => { from = null; box.classList.remove('is-held'); };
        ['pointerup', 'pointercancel'].forEach((n) => stage.addEventListener(n, drop));
        stage.addEventListener('pointerleave', () => { if (from && !from.live) drop(); });

        range.addEventListener('input', () => { touched(); wake(); show(+range.value); });
        ['focus', 'pointerdown'].forEach((n) => range.addEventListener(n, wake));

        show(start);
        box.classList.add('is-on');
        box.wake = wake;
        new IntersectionObserver((es) => { near = es.pop().isIntersecting; load(); }, { rootMargin: '300px 0px' }).observe(stage);
        new IntersectionObserver((es) => { seen = es.pop().isIntersecting; nudge(); }, { threshold: 0.7 }).observe(stage);
        if (!thrifty) idle(wake);
    }

    function tabs(set) {
        const panels = [...set.children].filter((p) => p.matches('.turn[data-name]'));
        if (panels.length < 2) return;
        const strip = make('div', 'turn__tabs');
        const name = set.getAttribute('aria-label');
        strip.setAttribute('role', 'tablist');
        if (name) { strip.setAttribute('aria-label', name); set.removeAttribute('aria-label'); }
        const buttons = panels.map((p) => {
            const b = make('button', 'turn__tab', strip);
            const id = 'turn-' + ++count;
            p.id = p.id || id;
            b.id = id + '-tab';
            b.type = 'button';
            b.textContent = p.dataset.name;
            b.setAttribute('role', 'tab');
            b.setAttribute('aria-controls', p.id);
            p.setAttribute('role', 'tabpanel');
            p.setAttribute('aria-labelledby', b.id);
            return b;
        });
        const pick = (n, focus) => buttons.forEach((b, i) => {
            b.setAttribute('aria-selected', i === n);
            b.tabIndex = i === n ? 0 : -1;
            panels[i].hidden = i !== n;
            if (i === n && focus) { b.focus(); if (panels[i].wake) panels[i].wake(); }
        });
        buttons.forEach((b, i) => {
            b.addEventListener('click', () => pick(i, true));
            b.addEventListener('keydown', (e) => {
                const n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: buttons.length - 1 }[e.key];
                if (n === undefined) return;
                e.preventDefault();
                pick((n + buttons.length) % buttons.length, true);
            });
        });
        set.prepend(strip);
        set.classList.add('is-on');
        pick(0);
    }

    document.querySelectorAll('.turn').forEach(turn);
    document.querySelectorAll('.turn-set').forEach(tabs);
})();
