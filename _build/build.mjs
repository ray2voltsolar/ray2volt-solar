// Makes every page as light as it can be. Run it after any edit to a page, a
// stylesheet or a script:
//
//     cd _build && npm install      (once)
//     node _build/build.mjs         (about 20 seconds; --check only reports)
//
// Edit styles.css, script.js and so on as usual. This puts the rules a page
// uses inside that page, so it needs no stylesheet request, and writes small
// copies of the scripts to min/. Never edit min/ or the <style data-built> blocks.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { PurgeCSS } from 'purgecss';
import { transformSync as minify } from 'esbuild';

const { source } = createRequire(import.meta.url)('./page.cjs');
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const check = process.argv.includes('--check');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const stale = [];

function put(file, text) {
    const full = path.join(root, file);
    if (fs.existsSync(full) && fs.readFileSync(full, 'utf8') === text) return;
    stale.push(file);
    if (check) return;
    fs.mkdirSync(path.dirname(full), { recursive: true });
    fs.writeFileSync(full, text);
}

// ── Scripts ──────────────────────────────────────────────────
const version = {};
function script(name) {
    if (!version[name]) {
        const { code } = minify(read(name), { minify: true, target: 'es2020', charset: 'utf8', legalComments: 'none' });
        version[name] = crypto.createHash('sha256').update(code).digest('base64url').slice(0, 8);
        put('min/' + name, code);
    }
    return version[name];
}

// ── Styles ───────────────────────────────────────────────────
// Every url() is read from the site root, whichever folder the page is in
const cssText = {};
const styles = file => cssText[file] ??= read(file)
    .replace(/url\((['"]?)(?!data:|#|\/|https?:)([^'")]+)\1\)/g, 'url(/$2)');

async function pageCss(files, html, scripts) {
    const [{ css }] = await new PurgeCSS().purge({
        css: [{ raw: files.map(styles).join('\n') }],
        content: [{ raw: html, extension: 'html' }, ...scripts.map(name => ({ raw: read(name), extension: 'js' }))],
        defaultExtractor: text => text.match(/[\w-]+/g) || [],
        // Classes put together in script, such as 'ef-' + name
        safelist: { greedy: [/data-theme/], standard: [/^ef-/, /^bs-/, /^is-/, /^has-/, /^no-/] },
        fontFace: false, keyframes: false, variables: false
    });
    return minify(css, { loader: 'css', minify: true, charset: 'utf8', legalComments: 'none' }).code.trim();
}

// ── Pictures ─────────────────────────────────────────────────
// Offer the in-between size, and let sharp phone screens take a picture of
// about 2.3 dots a pixel: a larger one looks the same and takes twice as long
const PHONE = '(max-width: 860px) and (min-resolution: 2.5dppx) ';
function pictures(html) {
    const sizes = (tag, width) => tag.replace(/(sizes|imagesizes)="(?!\(max-width: 860px\) and)([^"]*9[0-9]vw|[^"]*100vw)([^"]*)"/, `$1="${PHONE}${width}, $2$3"`);
    return html.replace(/<(?:img|source|link)\b[^>]*(?:srcset|imagesrcset)="[^"]*"[^>]*>/g, tag => {
        if (/images\/r3d\//.test(tag)) {
            return sizes(tag.replace(/(?<=[\s"])([^\s"]*images\/r3d\/[\w-]+)-640\.webp 640w, (?!\1-828)/, '$1-640.webp 640w, $1-828.webp 828w, '), '62vw');
        }
        if (/images\/blog\//.test(tag)) {
            const card = /, 400px"/.test(tag);
            return sizes(tag.replace(/="((?:\.\.\/)?images\/blog\/[\w-]+)-800w\.webp 800w/, '="$1-640w.webp 640w, $1-800w.webp 800w'), card ? '48vw' : '62vw');
        }
        return tag;
    });
}

// Start the picture at the top of the page before anything else asks for it.
// It is always the first one marked fetchpriority="high" in the body.
function firstPicture(html) {
    html = html.replace(/[ \t]*<link rel="preload"[^>]*\bas="image"[^>]*>\n/g, '');
    const body = html.indexOf('<body');
    const img = html.slice(body).match(/(?:<source type="image\/webp" ([^>]*)>\s*)?<img\b([^>]*fetchpriority="high"[^>]*)>/);
    if (!img) return html;
    const set = (img[1] || img[2]).match(/\bsrcset="([^"]*)"/)?.[1];
    const sizes = (img[1] || img[2]).match(/\bsizes="([^"]*)"/)?.[1];
    if (!set || !sizes) return html;
    const tag = `    <link rel="preload" as="image" type="image/webp" imagesrcset="${set}" imagesizes="${sizes}" fetchpriority="high">\n`;
    return html.replace(/^[ \t]*<link rel="stylesheet"/m, () => tag + '    <link rel="stylesheet"');
}

// ── Pages ────────────────────────────────────────────────────
const pages = ['', 'blog/', 'te/', 'share/'].flatMap(folder => fs.readdirSync(path.join(root, folder))
    .filter(name => name.endsWith('.html') && !name.startsWith('_')).map(name => folder + name));

async function build(page) {
    const built = read(page);
    let html = firstPicture(pictures(source(built)));
    const up = page.includes('/') ? '../' : '';
    const links = [...html.matchAll(/^[ \t]*<link rel="stylesheet" href="([^"?:]+\.css)">\n/gm)];
    const scripts = [...html.matchAll(/<script\b[^>]*\bsrc="(?:\.\.\/)?([\w-]+\.js)"/g)].map(match => match[1]);

    html = html.replace(/(<script\b[^>]*\bsrc=")((?:\.\.\/)?)([\w-]+\.js)"/g,
        (all, start, folder, name) => `${start}${folder}min/${name}?v=${script(name)}"`);

    if (links.length) {
        const css = await pageCss(links.map(link => path.posix.normalize(path.posix.join(path.posix.dirname(page), link[1]))),
            html.replace(/<(?:link|meta)\b[^>]*>/g, ''), scripts);
        const block = `    <!-- css: ${links.map(link => link[1]).join(' ')} | built by _build: edit those files, then run node _build/build.mjs -->\n<style data-built>${css}</style>\n`;
        let first = true;
        html = html.replace(/^[ \t]*<link rel="stylesheet" href="[^"?:]+\.css">\n/gm, () => first ? (first = false, block) : '');
    }
    put(page, html);
}

await Promise.all(pages.map(build));
if (check && stale.length) {
    console.error('Run node _build/build.mjs: out of date are ' + stale.join(', '));
    process.exit(1);
}
console.log(stale.length ? `Wrote ${stale.length} files` : 'Everything is up to date');
