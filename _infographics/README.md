# Infographics

Every chart, diagram and scene on the site comes from here. Nothing in this
folder is published (Jekyll skips folders that start with an underscore).

| File | What it makes |
|---|---|
| `iso.py`, `scenes.py` | `python3 _infographics/scenes.py [name…]` writes `images/iso/*.svg` |
| `icons.py` | `images/ig-icons.svg`, used as `<use href="images/ig-icons.svg#name">` |
| `cta.py` | `images/cta-art.svg`, the art in the navy call-to-action panel |
| `kit.py` | Python functions that return the HTML for a page |
| `examples.py` | `scratchpads/examples.html`, one of everything |

`visual.css` styles it all and is the **last** stylesheet on every page.
`script.js` adds `is-in` to each figure as it scrolls into view.

## Using the kit

```python
import sys; sys.path.insert(0, '_infographics')
from kit import Kit, put, swap
k = Kit('')        # root pages; Kit('../') in blog/ and te/

block = k.fig(k.bars([('1 kW', 30, '₹30,000', 'sun'), ('2 kW', 60, '₹60,000', 'sun'),
                      ('3 kW and above', 78, '₹78,000', 'green')]),
              'Subsidy by system size', 'PM Surya Ghar, home systems', note='As of 23 Sep 2026')
put('page.html', '<h2 id="slabs">…</h2>', block)               # after (or where='before') a unique string
swap('page.html', '<figure>\n  <img src="https://images.unsplash', '</figure>', block, keep_end=False)
```

`k.fig(body, title, sub, note, cls)` is the card. Look at `examples.py` for a
working call of each body:

- **Numbers** `stats(items)`; `bars([(label, value, display, colour)])`; `ranges([(label, from, to, display, colour)], top, ticks)`;
  `columns([(label, value, display, colour)], alt)`; `stack([(label, value, colour)])`; `donut([(label, value, colour, display)], big, small)`;
  `gauge(value, top, big, caption)`; `picto(filled, total, icon, label)`; `lines(series, alt, xticks, yticks, marks=, bands=)`; `daycurve(25 hourly loads 0-1, peak, alt)`; `formula([...])`
- **Processes and choices** `steps([(icon, title, text, badge)])`; `flow([(icon, title, text, colour), 'label', …])`; `versus(dict, dict, vs)`; `tree(question, (answer, title, text), …)`; `matrix(head, rows)` with True/False for tick/cross; `layers([(name, text, colour)])`; `checks([...], good=True)`; `tiles([(icon, title, text, colour, href)])`; `mini([...])`
- **Pictures** `scene(name, alt, pins)`; `callouts(name, alt, [(x%, y%, title, text)])`; `map(focus, only)`
- **Layout** `<div class="ig-grid">` (add `is-3`, `is-wide-left`, `is-wide-right`); `more(summary, html)` folds the long text away

Icon names are the keys in `icons.py`. Scene names are the files in `images/iso`.

## Rules

1. **Never invent a number.** Every figure must already be on the page or in `blog/_SPEC.md`. A curve or split that only shows a shape says "Illustrative" in its subtitle.
2. Colours have one meaning: `sun` solar, `sky` grid and information, `green` savings and batteries, `coral` diesel and warnings, `navy` your load, `violet` money and finance, `red` danger, `grey` the rest.
3. No inline `style=`. Positions and widths use the `x0–x100`, `y0–y100`, `w0–w100` classes the kit writes.
4. Keep legal caveats, sources, forms, ids, `data-` attributes and links. Fold long text with `k.more`; do not delete facts.
5. One axis per chart, short labels (they must fit a phone), plain words, sentence case.
6. Vary the forms. A page with five bar charts is as dull as a page of paragraphs.
