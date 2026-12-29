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
import { pictures } from './pictures.mjs';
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
    // Extract selectors from markup and executable code only.
    // A link to blog.html used to include blog-only styles on every page.
    const markup = html.replace(/<!--[^]*?-->|<script type="application\/ld\+json">[^]*?<\/script>/g, '')
        .match(/<script\b[^>]*>[^]*?<\/script>|<[a-z][^>]*>/gi).join(' ')
        .replace(/\s(?:href|src|srcset|sizes|alt|title|action)="[^"]*"/g, '');
    // Script selectors also mention templates on which they do nothing.
    const classes = new Set([...markup.matchAll(/\sclass="([^"]+)"/g)].flatMap(m => m[1].split(/\s+/)));
    const templates = ['blog', 'home', 'hero', 'hero-image', 'home-hero', 'page-header', 'claim-section', 'simple-quote-section'];
    // SVG fill/stroke attributes and page-specific styles also use CSS tokens.
    const purge = new PurgeCSS();
    purge.variablesStructure.addVariableUsageInProperties(html.matchAll(/var\(\s*(--[\w-]+)/g));
    const dynamic = [/^data-theme$/, /^is-/, /^has-/, /^no-/];
    if (scripts.includes('energy-flow.js')) dynamic.push(/^ef-/);
    if (scripts.includes('bill-story.js')) dynamic.push(/^bs-/);
    const [{ css }] = await purge.purge({
        css: [{ raw: files.map(styles).join('\n') }],
        content: [{ raw: markup, extension: 'html' }, ...scripts.map(name => ({ raw: read(name), extension: 'js' }))],
        defaultExtractor: text => text.match(/[\w-]+/g) || [],
        // Classes put together in script, such as 'ef-' + name
        safelist: { standard: dynamic },
        blocklist: templates.filter(name => !classes.has(name)),
        fontFace: false, keyframes: true, variables: true
    });
    return minify(css, { loader: 'css', minify: true, charset: 'utf8', legalComments: 'none' }).code.trim();
}

// ── Pages ────────────────────────────────────────────────────
const pages = ['', 'blog/', 'te/', 'share/'].flatMap(folder => fs.readdirSync(path.join(root, folder))
    .filter(name => name.endsWith('.html') && !name.startsWith('_')).map(name => folder + name));

async function build(page) {
    const built = read(page);
    let html = pictures(source(built), page, root);
    const links = [...html.matchAll(/^[ \t]*<link rel="stylesheet" href="([^"?:]+\.css)">\n/gm)];
    const scripts = [...html.matchAll(/<script\b[^>]*\bsrc="(?:\.\.\/)?([\w-]+\.js)"/g)].map(match => match[1]);

    html = html.replace(/(<script\b[^>]*\bsrc=")((?:\.\.\/)?)([\w-]+\.js)"/g,
        (all, start, folder, name) => `${start}${folder}min/${name}?v=${script(name)}"`);

    // Some forms read campaign data from inline code and need synchronous
    // scripts. Start those requests early without moving their execution.
    const blocking = [...html.matchAll(/<script src="((?:\.\.\/)?min\/[\w-]+\.js\?v=[\w-]+)"><\/script>/g)];
    if (blocking.length) {
        const hints = blocking.map(([, src]) => `    <link rel="preload" as="script" href="${src}" data-built>\n`).join('');
        html = html.replace(/^[ \t]*<link rel="stylesheet"/m, match => hints + match);
    }

    // Template scripts are inert until their widget approaches the viewport.
    // Keep them in the script list above for both versioning and CSS extraction.
    html = html.replace(/<script src="min\/(energy-flow|bill-story)\.js\?v=[\w-]+" defer><\/script>/g,
        '<template data-widget="$1">$&</template>');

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
