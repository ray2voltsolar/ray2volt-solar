// WebP srcsets (and a JPEG fallback on articles) stay in the editable page.
// Derive the AVIF widths and the preload from that single source of truth.
import fs from 'node:fs';
import path from 'node:path';

const PHONE = '(max-width: 860px) and (min-resolution: 2.5dppx) ';

export function pictures(html, page, root) {
    let preload = '';
    html = html.replace(/[ \t]*<link rel="preload"[^>]*\bas="image"[^>]*>\n/g, '');
    const forms = /<section class="page-header [^"]*\bis-form\b/.test(html);

    // Blog pictures already have a <picture>. For scenes, wrap just the img.
    const image = /(<source type="image\/webp" [^>]*>\s*)?(<img\b[^>]*\bsrc="(?:\.\.\/)?images\/(?:r3d|blog)\/[^"]+"[^>]*>)/g;
    html = html.replace(image, (all, source, img) => {
        const blog = Boolean(source);
        let fallback = source || img;
        if (!fallback.includes('srcset=')) return all;

        if (blog) {
            fallback = fallback.replace(/="((?:\.\.\/)?images\/blog\/[\w-]+)-800w\.webp 800w/, '="$1-640w.webp 640w, $1-800w.webp 800w');
        } else {
            fallback = fallback.replace(/(?<=[\s"])([^\s"]*images\/r3d\/[\w-]+)-640\.webp 640w, (?!\1-828)/, '$1-640.webp 640w, $1-828.webp 828w, ');
        }
        const high = img.includes('fetchpriority="high"');
        const card = blog && fallback.includes(', 400px"');
        const thumb = page === 'blog.html' && card && !high;
        const tile = /class="(?:ig-tile__art|card-art)"/.test(img);
        // Secondary pictures, including the scene below the quote form on
        // phones, don't need the same pixel budget as a full-width hero.
        const width = card || tile || page === 'get-quote.html' ? '48vw' : '62vw';
        fallback = fallback.replace(/\bsizes="([^"]+)"/, (attr, sizes) => {
            if (!sizes.includes('vw')) return attr;
            const normal = sizes.replace(/^\(max-width: 860px\) and \(min-resolution: 2\.5dppx\) \d+vw, /, '');
            // At phone widths these cards have a 7rem-wide thumbnail next to the text.
            if (thumb) return 'sizes="(max-width: 768px) 112px, 400px"';
            return 'sizes="' + PHONE + width + ', ' + normal + '"';
        });
        const sizes = fallback.match(/\bsizes="([^"]+)"/)?.[1];
        const set = fallback.match(/\bsrcset="([^"]+)"/)?.[1];
        if (!set || !sizes) return all;

        const stem = img.match(/\bsrc="([^"]+)\.(?:webp|jpg)"/)[1];
        const widths = [400, ...Array.from(set.matchAll(/ (\d+)w\b/g), m => Number(m[1]))];
        const variants = widths.map(w => [stem + '-' + w + 'w.avif', w]);
        // A newly added image can ship as WebP until its variants have been made.
        const ready = variants.every(([file]) => fs.existsSync(path.resolve(root, path.dirname(page), file)));
        const avif = variants.map(([file, w]) => file + ' ' + w + 'w').join(', ');
        const extra = ready ? `<source data-built type="image/avif" srcset="${avif}" sizes="${sizes}">` : '';

        if (high && !preload) {
            // The short form layout hides the scene on phones. Native lazy
            // loading waits until it has a layout box, including on rotation.
            const desktop = forms && img.includes('class="page-art"');
            if (desktop && !fallback.includes('loading=')) fallback = fallback.replace('fetchpriority=', 'loading="lazy" fetchpriority=');
            const media = desktop ? ' media="(min-width: 769px)"' : '';
            preload = `    <link rel="preload" as="image" type="image/${ready ? 'avif' : 'webp'}"${media} imagesrcset="${ready ? avif : set}" imagesizes="${sizes}" fetchpriority="high">\n`;
        }
        if (blog) return extra + fallback + img;
        return ready ? `<picture class="scene-picture">${extra}${fallback}</picture>` : fallback;
    });
    return html.replace(/<meta name="viewport"[^>]*>\n/, match => match + preload);
}
