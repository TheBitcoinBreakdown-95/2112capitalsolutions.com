---
what: Self-contained brief for a fresh session to design and render 2112 wallpapers in the Apex Constructivist theme, no logo
type: reference
---

# 2112 wallpaper brief

Written 2026-08-09 at GC's request as a hand-off for another session. Paste the block below into a fresh session. It is deliberately self-contained; it assumes no memory of any prior conversation.

Deliberately absent from the brief: any specific imagery. Every concrete idea named here would narrow the search to a first instinct, and the brand guide's structural vocabulary is a richer starting point. The banned list does the constraining instead.

---

```
Design and render a set of desktop and phone wallpapers for 2112 Capital Solutions.
No logo, no wordmark, no "2112" numerals anywhere. The theme only.

READ FIRST (this is the authority, do not design from vibes):
  TBB/2112-website/brand/master-design-guide.md
Read section 3 (Color), section 4 (Typography), the Background Texture CSS block,
and the "What's deliberately absent" line in the brand-rationale section.
The locked direction is Apex Constructivist v2.0. Anything in the repo referencing
emerald, Bodoni, gold, or a Bitcoin octagon is a SUPERSEDED direction. Ignore it.

THE PALETTE IS NON-NEGOTIABLE:
  #000000 pure black ground. Not soft black, not charcoal.
  #e63030 signal red. This is the ONLY chromatic color in the entire system.
  #f4f4f0 paper white, #908d85 secondary, #5a5752 tertiary.
  No second accent. No gradients on the red. No glow, no bloom, no neon.

THE REGISTER: Constructivist structure meets technical-document grammar. Heavy red,
black and white as a structural triad. Think compositional devices: rules, bars,
partitions, registration marks, indexed grids, classification blocks, measurement
ticks, plate numbers. The feeling is a printed technical plate or a classified
document cover, not a screensaver.

BANNED, from the guide's own list: lightning bolts, hexagonal patterns, coin logos,
gold accents, Roman columns, circuit-board traces, glitch effects. Also banned
because they are the generic AI default: neon cyberpunk cityscapes, particle
swarms, glowing grids receding to a horizon, purple-blue gradients.

PRODUCE THREE DISTINCT DIRECTIONS, not three variations of one. Render every
direction at every size so they can be compared as actual wallpapers.

SIZES: 3840x2160, 2560x1440, 1920x1080, 3440x1440 ultrawide, 1290x2796 phone,
1179x2556 phone. Composition must survive the aspect change, so do not center a
single motif and letterbox it. Rebuild the composition per aspect ratio.

METHOD: author as HTML with a canvas, render with Playwright, save PNGs.
Three things that will cost you time if nobody tells you:
  1. Playwright blocks the file: protocol. Serve the folder over localhost
     (python -m http.server) and navigate to 127.0.0.1, then kill the server after.
  2. Large flat dark fields band badly. Add a fine random grain pass at very low
     alpha over the whole canvas as the last draw step.
  3. Draw the canvas at 2x the CSS pixel size and scale it down in CSS, or the
     output is soft at 4K.
JetBrains Mono is at TBB/2112-website/brand/exports/fonts/JetBrainsMono-var.ttf if
you want mono micro-labels as texture. Space Grotesk is installed system-wide.
Any type must be non-identifying: no company name, no numerals reading as the mark.

SAVE TO: TBB/2112-website/brand/exports/wallpaper/<direction-name>/
Write a short README there naming each direction and the idea behind it.

VERIFY BY LOOKING. Open the rendered PNGs and actually judge them before reporting.
A file listing is not evidence that a wallpaper is good, or even that it rendered.
```
