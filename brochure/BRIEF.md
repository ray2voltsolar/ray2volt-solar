# Ray2Volt Solar — The Book: brief for chapter writers

We are turning the website (this repo, `/home/user/ray2volt-solar`, live at ray2voltsolar.com) into a printed
A4 book / brochure PDF that looks like the website. You write ONE chapter file (or the files you are assigned).

## Files you must use (already built — do not edit them)
- `brochure/book.css` — the design system (site tokens, fonts, every component). Read it first. **Use only its classes.**
- `brochure/book.js` — adds running header/footer + page numbers, fills the TOC.
- `brochure/chapters/00-template.html` — a worked example: chapter opener, hero page, standard page. Copy its `<head>` exactly
  and end `<body>` with `<script src="../book.js"></script>`.
- `brochure/tools/check.js` — `node brochure/tools/check.js brochure/chapters/<your-file>.html` renders your chapter exactly like
  the PDF, reports overflowing pages and broken images, and writes PNGs to `brochure/build/preview/<name>/p-NN.png`.
  Look at the PNGs with the Read tool. **Your chapter is done only when check.js reports `Overflow: none` and
  `Images: all loaded`, and the PNGs look polished.**

## Page rules
- Every page is `<section class="page" data-chapter="<Chapter name>">…</section>` — a fixed A4 sheet. Content that
  doesn't fit is clipped, so split long content across more pages; never shrink fonts below the CSS defaults to cram.
- First page of a chapter: a chapter opener (`page page--bare page--dark chapter-opener`) with `data-toc-num`,
  `data-toc-title`, `data-toc-sub` — exactly like the template. Only openers carry `data-toc-*`.
- Use `page--grid` on hero-style pages (the site's grid backdrop). Use `page--dark` sparingly for emphasis
  (it's the site's dark theme). Use `.push` to anchor a CTA band to the bottom of a page.
- Aim for full, balanced pages: no page more than ~1/3 empty, no half-empty last page. Mix components:
  section-head, cards in grid-2/3/4, stat-strip, tables, steps, notes, quotes, photos with float-chips, cta-band.
- Inline `style=""` only for sizes (photo heights, positions of float-chips). No new colours, fonts, shadows.
  If you truly need a small layout helper, put a `<style>` in your file's `<head>` with selectors prefixed by
  a chapter class you put on your pages (e.g. `.ch-homes .foo`), and keep it tiny.
- Icons: inline 24×24 stroke SVGs (Lucide style) inside `.icon-tile`. You may copy the SVGs the site uses in its HTML.

## Content rules
- Source of truth is the site's HTML. Read the pages assigned to you (strip markup with python/grep to read fast:
  `python3 -c "import re,sys,html;t=open(sys.argv[1]).read();t=re.sub(r'<(script|style)[\s\S]*?</\1>','',t);print(html.unescape(re.sub(r'<[^>]+>',' ',t)))" page.html | tr -s ' \n'`).
- Rewrite for print: every page in your scope must appear (as one or more book pages) with its real claims, numbers,
  prices, steps, FAQs, guarantees. Don't invent facts, prices, people, or stats that aren't on the site.
- Interactive things (forms, calculators, sliders, 3D viewers) become print equivalents: what it does, the inputs it asks,
  a worked example using the site's own defaults/formulas, and "Try it at ray2voltsolar.com/<page>".
- Phone +91 96660 68140, site ray2voltsolar.com, Srikalahasti HQ — use the site's real contact details.
- Forms (get quote, service request…) become "How to reach us / what to send" panels, not empty form fields.

## Images
- Unsplash/remote images are blocked. Use only local files: `../../images/blog/<slug>.jpg` (41 photoreal solar photos —
  `ls images/blog/*.jpg`), `../../images/hero-1600.jpg`, `../../images/og-default.jpg`, `../../images/avatars/*`,
  `../../images/logo.png`. Use `.jpg` (not .webp). Chapter opener photos are pre-assigned — don't reuse another
  chapter's opener photo inside your chapter.

## Speed
You have **~25 minutes**. Write the whole chapter in one go, run check.js, fix overflow, view a few PNGs, fix, done.
Don't touch any file outside your assigned chapter file(s). Don't commit. Don't run build.js.
