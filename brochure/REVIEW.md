# Review & improve brief (per-chapter reviewers)

You own ONE chapter file of "Ray2Volt Solar — The Book" (A4 brochure PDF of the website in /home/user/ray2volt-solar).
Read `brochure/BRIEF.md` (writer rules) and `brochure/book.css` (the design system) first.

## Timeline (check `date -u` often)
- **Phase A — review, read-only (start now):** run `node brochure/tools/check.js brochure/chapters/<file>`, look at EVERY page
  PNG in `brochure/build/preview/<name>/` with the Read tool, and re-read the chapter's source pages on the site
  (they're listed in your task). Write down concrete fixes. Do NOT edit the chapter yet: a final editor is
  making cross-chapter fixes to all chapter files right now.
- **Phase B — improve:** start editing only once `/home/user/ray2volt-solar/brochure/build/.editor-pass1-done` exists
  (check between review steps; if your review is done first, poll for it, e.g.
  `timeout 600 bash -c 'until [ -f /home/user/ray2volt-solar/brochure/build/.editor-pass1-done ]; do sleep 10; done'`).
  Then **re-read the file** (it changed) and apply your fixes with the Edit tool (targeted edits — never rewrite the
  whole file with Write, so the editor's changes survive).
- **Hard stop 18:40 UTC:** by then your chapter must pass check.js (`Overflow: none`, `Images: all loaded`).
  Reply with 3–6 lines: what you fixed, page count, anything still imperfect.

## What to review and fix (in priority order)
1. **Accuracy vs the website**: every number, price, percentage, name, step, warranty term, address and claim must
   match the source page. Fix anything wrong. Add important content from the source pages that's missing
   (new pages are fine if they are full and well designed). Never invent facts.
2. **Broken/ugly layout**: clipped or crowded text, overlapping float-chips, awkward heading wraps (one orphan word
   on the last line — reword or use `<br>`), numbers/₹ figures wrapping (`.nowrap`), tables with cramped columns,
   images badly cropped (use `object-position` inline), tiny text.
3. **Balance**: no page more than ~1/3 empty; no half-empty last page; no page that's a wall of text — break it up with
   the site's components (stat-strip, cards, steps, tables, notes, quote, photo + float-chip, cta-band).
4. **Design-system consistency**: only book.css classes and tokens; headings use `.hl` highlights the way the site does;
   kicker/eyebrow/section-head patterns used consistently; CTA bands consistent (gold `btn-gold`, real phone/site).
   Indian number formats (₹1,02,000), en dashes for ranges (3–5 yrs), sentence-case headings.
5. **Copy polish**: tight, confident brochure copy in the site's voice; fix typos; no web-only phrasing
   ("click here", "fill the form below") — say "call", "WhatsApp", "visit ray2voltsolar.com/…".

## Do NOT change
- Chapter numbers, `data-toc-*`, `data-chapter` labels, the unified facts (1,000+ installations, +91 96660 68140,
  ray2voltsolar.com, contact email), or the shared per-post layout used in the guide chapters — the editor set these.
- `book.css`, `book.js`, tools, or any chapter file other than yours. Don't commit. Don't run build.js.
