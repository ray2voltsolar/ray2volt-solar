/* Ray2Volt Solar — The Book: page furniture.
   Runs in the browser for chapter previews and the assembled book.
   - wraps each .page's children in .page__content (the overflow-checked box)
   - adds the running header (logo + chapter name) and footer (site + page no.)
     to every page except .page--bare
   - fills [data-toc] from pages that carry data-toc-title
   Exposes window.__bookReady = true when done. */
(function () {
    var LOGO = '../../images/logo.png';
    function run() {
        var pages = Array.prototype.slice.call(document.querySelectorAll('.page'));
        pages.forEach(function (page, i) {
            var n = i + 1;
            page.setAttribute('data-page', n);
            if (!page.querySelector(':scope > .page__content')) {
                var wrap = document.createElement('div');
                wrap.className = 'page__content';
                while (page.firstChild) wrap.appendChild(page.firstChild);
                page.appendChild(wrap);
            }
            if (page.classList.contains('chapter-opener') && !page.querySelector('.opener-bar')) {
                var bar = document.createElement('div');
                bar.className = 'opener-bar';
                bar.innerHTML = '<img src="' + LOGO + '" alt="Ray2Volt Solar">' +
                    '<span class="opener-bar__meta"><span class="opener-bar__title">' + (page.getAttribute('data-toc-title') || '') + '</span>' +
                    '<span class="opener-bar__pill">Chapter ' + (page.getAttribute('data-toc-num') || '') + '</span></span>';
                var content = page.querySelector(':scope > .page__content');
                content.insertBefore(bar, content.firstChild);
            }
            if (page.classList.contains('page--bare')) return;
            var chapter = page.getAttribute('data-chapter') || '';
            var dark = page.classList.contains('page--dark');
            var head = document.createElement('div');
            head.className = 'page-head';
            head.innerHTML = '<img src="' + LOGO + '" alt="Ray2Volt Solar"' + (dark ? ' style="filter:brightness(0) invert(1);opacity:.92"' : '') + '>' +
                (chapter ? '<span class="page-head__chapter">' + chapter + '</span>' : '');
            var foot = document.createElement('div');
            foot.className = 'page-foot';
            foot.innerHTML = '<span>ray2voltsolar.com &nbsp;·&nbsp; +91 96660 68140</span><span class="page-foot__num">' + n + '</span>';
            page.insertBefore(head, page.firstChild);
            page.appendChild(foot);
        });
        var toc = document.querySelector('[data-toc]');
        if (toc) {
            var html = '';
            pages.forEach(function (page, i) {
                var t = page.getAttribute('data-toc-title');
                if (!t) return;
                html += '<div class="toc__item"><span class="toc__num">' + (page.getAttribute('data-toc-num') || '') + '</span>' +
                    '<span class="toc__title">' + t + '<span class="toc__sub">' + (page.getAttribute('data-toc-sub') || '') + '</span></span>' +
                    '<span class="toc__page">' + (i + 1) + '</span></div>';
            });
            toc.innerHTML = html;
        }
        window.__bookReady = true;
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
