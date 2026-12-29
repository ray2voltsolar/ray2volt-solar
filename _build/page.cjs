// Pages are kept in the form visitors get: their CSS is inside them and their
// scripts are the small copies in min/. This turns a built page back into the
// one people write, with plain <link> and <script> lines, for the build and
// for the tests.
const CSS = /[ \t]*<!-- css: ([^>]*?) \| built by _build[^>]*-->\n<style data-built>[\s\S]*?<\/style>\n/g;
const JS = /src="((?:\.\.\/)*)min\/([\w-]+\.js)\?v=[\w-]+"/g;

exports.source = html => html
    .replace(/<picture class="scene-picture">(<source data-built [^>]*><img [^>]*>)<\/picture>/g, '$1')
    .replace(/<source data-built type="image\/avif" [^>]*>/g, '')
    .replace(/^[ \t]*<link rel="preload" as="script" href="[^"]+" data-built>\n/gm, '')
    .replace(CSS, (all, files) => files.split(' ').map(file => `    <link rel="stylesheet" href="${file}">\n`).join(''))
    .replace(/<template data-widget="[\w-]+">(<script [^>]*><\/script>)<\/template>/g, '$1')
    .replace(JS, 'src="$1$2"');
