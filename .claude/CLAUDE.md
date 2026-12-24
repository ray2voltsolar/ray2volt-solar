# Ray2Volt Solar website

Static HTML, CSS and JavaScript, served by GitHub Pages from `main`. No framework.

## After any edit, run the build

```
cd _build && npm install      # once
node _build/build.mjs         # from the site root, about 10 seconds
```

Visitors get pages with their CSS already inside and small copies of the scripts,
which is what makes the site open fast. The build makes both from the files you edit:

- Edit `styles.css`, `theme.css`, `visual.css`, `script.js` and so on as usual.
- Edit pages as usual, but never the `<style data-built>` block or anything in `min/`.
- **An edit to a CSS or JS file does not show on the site until the build has run.**
  `node --test tests/build.test.cjs` fails when it has been forgotten.
- A new page starts from `<link rel="stylesheet">` lines and plain `<script src="script.js" defer>`;
  the build converts them.

Other parts of the speed work: fonts are in `fonts/` (cut to the letters in use; a new
script or symbol needs a new cut), `sw.js` keeps copies of pages on the visitor's device,
and Tag Manager loads after the page has opened.

## House rules

- Facts, warranty terms and wording: `blog/_SPEC.md`, section 5. Infographics: `_infographics/README.md`.
- `visual.css` loads last and holds the one scale for headings, buttons and corners.
- Privacy: a new form field, saved item or outside service must be covered in `privacy-policy.html`, with a new
  "Last updated" date. `node --test tests/privacy.test.cjs` fails until it is, and says what to change.
- Run all tests before publishing: `for f in tests/*.cjs; do node --test $f; done`
