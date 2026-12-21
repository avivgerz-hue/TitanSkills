# Brand guidelines

TitanSkills is an independent community project. Its identity must never suggest an xAI product, endorsement or partnership. Grok is a trademark of its owner and is named only to describe compatibility. The assets live in `website/src/brand/`; tokens live at the top of `website/src/styles.css`.

## Idea: "Titan Instrument"

A precise, quiet instrument panel, not a sci-fi poster. Warm graphite, bone-coloured type, one ember signal colour, monospaced index labels and thin rules. The visual promise is the same as the written one: measured, labelled, honest about what is not known. No robots, glowing brains, lightning bolts, gradients of purple, fake terminals or invented dashboards.

## Mark and wordmark

* **Mark:** a lintel over a column of three modules, read as a "T". The bottom module is ember: the one signal in an otherwise neutral structure. Files: `mark.svg` (colour), `mark-mono.svg` (single colour, uses `currentColor`), `favicon.svg`.
* **Wordmark:** `wordmark.svg`, the mark followed by "TitanSkills" in one word, capital G and T.
* Keep clear space of at least the lintel's height around the mark. Do not rotate, outline, add effects or recolour the modules individually. Do not combine the mark with any xAI or Grok logo.
* **Social preview:** `social-preview.svg` is the source; `social-preview.png` (1200 × 630) was rendered from it with a local Chromium and committed. Re-render it after changing the SVG. Fonts in the PNG are those installed where it was rendered.

## Tagline and voice

"Same model. Greater power." is a brand line, not a measurement. Write plainly: short sentences, concrete nouns, numbers only from the repository, limits next to claims. Never write "official", "certified", "supercharge", "10×" or any comparison with stock Grok.

## Colour

| Token | Hex | Use | On `#0E0F0C` | On `#181915` |
|---|---|---|---|---|
| `--text` | `#ECE8DC` | Body and headings | 15.69:1 | 14.42:1 |
| `--text-2` | `#C2BDAD` | Secondary text | 10.23:1 | 9.40:1 |
| `--text-3` | `#9B9683` | Labels, captions | 6.49:1 | 5.96:1 |
| `--ember` | `#FF7A3D` | The one signal: primary action, active state, over-target | 7.42:1 | 6.82:1 |
| `--sage` | `#9CCB93` | Supported, within target | 10.42:1 | 9.57:1 |
| `--steel` | `#93B8DE` | Documented | 9.29:1 | 8.54:1 |
| `--sand` | `#DCC790` | Unverified, open | 11.55:1 | 10.61:1 |
| `--rose` | `#E8A093` | Rejected, unsupported | 9.05:1 | 8.31:1 |
| `--static` | `#B9B3E0` | Statically validated | 9.69:1 | 8.91:1 |

Ratios from `python3 skills/titan-design/scripts/contrast.py FG BG`. Text on an ember button uses `#1A0B03` (7.41:1). Every pair above passes WCAG AA for normal text. Status colour is never the only signal: each status also has a symbol (●, ◆, ○, ✕) and a word.

## Type

* Sans: Inter, then system UI fonts. Display: Inter Display, then Inter. Mono: JetBrains Mono, then system monospace.
* These are local-first stacks: nothing is bundled or downloaded, so visitors without the fonts see their system fonts. Bundling fonts would need their licences recorded in `THIRD_PARTY_NOTICES.md` first.
* Scale: 0.75, 0.875, 1, 1.1875, 1.5 rem, then fluid sizes for section titles and the hero. Mono labels are uppercase with wide tracking; never set body text in mono.

## Layout and motion

* Content width 1240 px, reading measure 68 characters, a 4 px based spacing scale, 3 px radius.
* Sections open with a mono index ("01 ····") and a plain title. One idea per section.
* Motion explains or draws the eye to real data; it never carries meaning on its own. The home hero's route monitor turns slowly, sends pulses along the spokes of the selected route and runs a tour of four routes every 4.5 s. The tour has a visible Pause button, stops when you pick a route, and holds while the pointer or focus is on the monitor (WCAG 2.2.2).
* Sections and cards rise in as they scroll into view; numbers count up; context bars grow from zero; the request anatomy lights its six steps in order; the installer session replays line by line with a Replay button. All of it ends in the same state the page has without motion.
* `prefers-reduced-motion: reduce` turns every animation and transition off, shows everything at once and hides the tour button. Without JavaScript nothing is hidden: the script adds the `motion` class only after it has set up its observers.
* Motion uses CSS keyframes and transitions only; no animation library, no inline styles (custom properties are set through the CSSOM, which the Content Security Policy allows).

## Do not

* Imply a website, download, signature, partnership, audit or verification that does not exist.
* Use photographs of people, testimonials or user counts.
* Add stock imagery, icon fonts or third-party illustrations.
