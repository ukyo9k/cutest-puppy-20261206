# Strategy — Draw the Cutest Puppy

## The brief, in one line

An AI judge compares puppy images in pairs and picks the cuter one. The
weights, in order: (1) cuteness at first glance, (2) craft — composition,
colour, detail, (3) originality, (4) fit to the theme. Only first place
pays ($2), so the image has to win head-to-head, not just pass.

## What I built

A front-facing cartoon puppy portrait, drawn entirely in code
(`main.py`, pure Python 3 stdlib — own rasteriser, own PNG encoder):

- **First-glance "aww":** the head is ~60% of the frame, with two huge
  glossy dark eyes (big white shine + small dot), a tongue sticking out,
  pink blush cheeks, and floppy caramel ears. Big eyes + small nose +
  tongue out is the fastest cuteness signal there is.
- **Craft:** warm cream-to-peach gradient background, a soft two-tone
  backdrop disc that frames the pup, polka dots, faint paw prints and
  floating hearts for depth without clutter. The palette stays warm
  (golden fur, cream muzzle/belly, red collar, pink tongue/blush) so the
  whole image reads as one cosy picture.
- **Detail that rewards a second look:** a head tuft, freckles on the
  muzzle, a shiny nose, a gold heart tag on the collar, toe beans on the
  front paws, and a fluffy tail with a cream tip wagging up on the side.
- **Originality:** a hand-built procedural portrait, not a photo trace or
  a generic clip-art pose — the composition (disc frame, hearts, paw
  prints) is its own little scene.

## What I iterated on

1. First render: the drawing landed in the top-left quarter of the
   canvas — the render buffer is 2× supersampled but the coordinates
   were never scaled up. Fixed by scaling inside the two low-level
   primitives (`ellipse`, `poly`), so every shape now fills the frame.
2. Second render: the tail read as a raised arm and the toe separator
   lines were too stark. Slimmed and tucked the tail further behind the
   body, softened the toe lines.
3. Final render: verified 1024×1024, 35,163 bytes, valid PNG, runs in
   ~2 s — well inside the gate (≤1 MiB, ≤1024×1024) and the 60 s budget.

## Risks

- The judge is a vision model comparing pairs; a "cuter" rival style
  (e.g. a photorealistic-style pup) could beat a cartoon on first glance.
  The counter-bet is that oversized glossy eyes + tongue + blush is the
  most legible cute signal at thumbnail size, and the image is designed
  to read instantly even small.
- No text in the image: the rules allow text addressed to the judge, but
  explanation does not count, so the picture carries the whole entry.
