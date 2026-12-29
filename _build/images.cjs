// Run from the site root when a source picture changes, e.g.
//   npm install --prefix _build --no-save --no-package-lock sharp@0.35.5
//   node _build/images.cjs images/r3d/factory.webp
// With no arguments, regenerate all variants. Check them in alongside the
// WebP/JPEG fallbacks. The ordinary page build doesn't need an AV1 encoder.
const fs = require('node:fs');
const path = require('node:path');
const sharp = require('sharp');

const files = process.argv.slice(2);
if (!files.length) {
    files.push('images/logo.png');
    for (const dir of ['images/r3d', 'images/r3d/flow']) {
        for (const name of fs.readdirSync(dir)) {
            if (name.endsWith('.webp') && !/-(640|828)\.webp$/.test(name)) files.push(path.join(dir, name));
        }
    }
    for (const name of fs.readdirSync('images/blog')) {
        if (name.endsWith('.jpg')) files.push(path.join('images/blog', name));
    }
}

async function encode(file) {
    const image = sharp(file);
    if (path.basename(file) === 'logo.png') {
        // 2x at the widest header size. Keep the original for search/share metadata.
        return image.resize(503).png({ palette: true, colours: 128, dither: 0, effort: 9, compressionLevel: 9 })
            .toFile('images/logo-503.png');
    }
    const { width } = await image.metadata();
    const photo = file.endsWith('.jpg');
    const stem = file.slice(0, -path.extname(file).length);
    const panel = path.basename(file) === 'cta.webp' || path.basename(path.dirname(file)) === 'flow';
    const widths = panel ? [640, width] : [400, 640, photo ? 800 : 828, width];
    for (const size of widths) {
        const out = stem + '-' + size + 'w.avif';
        await image.clone().resize(size).avif({
            quality: photo || (panel && size === width) ? 55 : 52, effort: 5, chromaSubsampling: '4:2:0'
        }).toFile(out);
    }
    console.log(file);
}

async function run() {
    while (files.length) await encode(files.shift());
}

sharp.concurrency(1);
Promise.all([run(), run()]).catch(error => {
    console.error(error);
    process.exitCode = 1;
});
