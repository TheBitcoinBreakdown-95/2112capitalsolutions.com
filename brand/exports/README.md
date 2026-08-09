---
what: Exported 2112 logo assets (V14 Apex Constructivist), how they were built, and the rules for using them
type: reference
---

# 2112 logo exports

Generated 2026-08-08. **38 files.** Everything here is the **V14 mark** from the current locked direction, Apex Constructivist v2.0 (`../master-design-guide.md`). Nothing here is from the superseded Bodoni / emerald editorial direction.

## Use this one

| Need | File |
|---|---|
| Anything that scales, print, merch, a design tool | `svg/2112-primary-light.svg` on dark, `svg/2112-primary-dark.svg` on light |
| Website header, presentation, doc | `compact/2112-compact-light-512.png` |
| Favicon and app icon | `icon/2112-icon-32.png`, `icon/2112-icon-512.png` |
| Social avatar | `social/2112-avatar-black-1024.png` |
| Link preview card | `social/2112-og-card-1200x630.png` |

## What is in here

**`svg/`** is the source of truth. Six files: primary lockup, compact wordmark and the iconic "21" alternate, each in a light version (for dark backgrounds) and a dark version (for light backgrounds). **The letterforms are real vector paths, not text**, so these render identically anywhere with no font installed.

**`primary/`** is the full lockup: bar + 2112 + CAPITAL SOLUTIONS. Transparent at 512, 1024 and 2048 wide, plus framed versions on black and on white.

**`compact/`** is bar + 2112 with the sub-line dropped, at 256, 512 and 1024 wide, light and dark, all transparent.

**`icon/`** is the square app-icon and favicon set built from the iconic "21" alternate, at 16 through 1024, transparent and on black, plus dark-on-white at the larger sizes.

**`social/`** is the avatar and the 1200x630 link-preview card.

**`fonts/`** holds the JetBrains Mono variable font (OFL, from google/fonts) that the build script reads. The exports do not depend on it at runtime; it is here so the build is reproducible.

## Rules that travel with the mark

- **Clear space** on every side is at least the cap-height of "2112". Nothing encroaches. The PNGs with a background already have it baked in; the transparent ones do not, so give it to them in layout.
- **Drop the sub-line below 24px numerals.** "Capital Solutions" cannot fit inside the numeral width at a legible size, and the mark reads stronger as bar plus numerals. That is why `compact/` exists.
- **The sub-line's right edge aligns with the right edge of "2112".** This is binding and it is already correct in these files, verified at 0.72px on a 261px-wide mark. If you ever rebuild the lockup by hand, this is the rule that breaks first.
- **Signal red `#e63030` is the only chromatic colour in the whole system.** No emerald, no gold, no gradients on the mark.
- **Text is `#f4f4f0` on dark and `#0a0a0a` on light.** The sub-line is `#908d85` on dark, `#6b6862` on light.
- **Below 32px use the iconic "21" alternate**, which is what `icon/` already uses. Full V14 goes sub-pixel and the bar reduces to 1px, which glitches on some displays.

## Two flags before this ships externally

1. **Twenty One Capital, Inc. (NYSE: XXI)** is a Bitcoin-native public company in the same conceptual namespace (Twenty One = 21; 2112 = 21 reflected), co-founded by Tether, Bitfinex, Jack Mallers and SoftBank. `../logo-precedent-research.md` calls this the single most important due-diligence item before V14 ships externally, and recommends a USPTO search in classes 35 and 36. That has not been done.
2. **The aesthetic risk is that a red vertical bar plus mono type reads as a documentation callout box** rather than a logo, especially small. The precedent research names this as the biggest unflattering comparison. Bar weight and the Bold numerals are the mitigation, which is why the bar is 6px at hero scale and not 3px.

## How these were built

`build-logo-exports.py` in this folder. It does not invent geometry. The hero-scale layout was measured off the live render of `../logo-scale-test.html` with `getBoundingClientRect`, so the exports match the shipped implementation. Glyph outlines are pulled from the variable font at weight 700 (numerals) and 500 (sub-line) with fontTools and written as SVG paths. The computed baseline lands within 0.16px of the browser's.

Re-run with `python build-logo-exports.py` to regenerate the SVGs. The PNGs were rasterised from those SVGs in a browser canvas.

**Still not produced:** an `.ico` multi-resolution favicon bundle, and the letterhead and business-card artboards. Say the word.
