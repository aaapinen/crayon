---
name: crayon
description: Turn a photo (a portrait or a scene) into a hand-drawn wax-crayon picture on a transparent background, rendered locally from the real photo. Use when asked for a crayon, crayon painting, drawn avatar, hand-drawn portrait, or "make this look drawn/crayon like my avatar" for a photo or canvas image.
---

# Crayon

Renders a photo as wax crayon, on transparency so it drops onto any surface: strokes follow the form, a 12-colour crayon box, mottled wax, and a drawing that ends on purpose. Tuned by hand on a portrait and seven city postcards.

## Hard rules

1. **Never cut off.** No stroke may reach the image edge. The drawing always keeps an empty margin all round.
2. **Never too sparse at the end.** Where the drawing ends, it stays dense until a short ragged band, then stops. No trail of scattered dashes.
3. **Never a background.** The output is the crayon alone: no paper, no photo, no fill. Every pixel off the drawing is fully transparent, so it works anywhere.

`crayon` checks all three on every render and exits non-zero if either fails. Never ship a render that failed.

## Run

```bash
uvx --from git+https://github.com/aaapinen/crayon crayon INPUT OUT_DIR --mode portrait|scene [--name NAME] [--seed N] [--sparse 0-8|all]
```

- `--mode portrait`: cuts out the person (largest shape only, soft edge, not eroded), square crop, upright strokes on flat skin, few detail strokes so it reads human. This is the approved portrait recipe. Override the subject box with `--rect x0,y0,x1,y1` (fractions) if the cutout misses the person.
- `--mode scene`: whole photo, landscape crop, horizontal dashes for sky and water, an extra fine pass so landmarks stay legible.
- Writes `NAME.png`, transparent. `--preview` also writes `NAME-preview.png` on paper, only for looking at it; never ship the preview. Transparency comes from real wax coverage, so white clouds and pale skies stay solid.
- `--sparse LEVEL`: how much paper shows between strokes, 0 (full) to 4 (sparse), decimals ok (`1.5`). 5 to 8 also thin the detail strokes: use them for abstract or soft-gradient sources, where 4 still fills in. Defaults: postcards 1, portraits 0. Higher levels thin the block-in strokes most and keep detail, so landmarks stay legible.
- `--sparse all`: renders levels 1 to 4 (`NAME-sparse1.png` ... `NAME-sparse4.png`) to compare and pick. Postcards look best at 1, sometimes 2: when unsure, render all and show them side by side.
- `--length X`: stroke length multiplier, default 1 (the approved look). 2 to 4 gives long, loose lines; pair with a high `--sparse` so it doesn't fill in.
- `--width X`: stroke width multiplier, default 1. 2 to 4 gives broad crayon; it draws fewer strokes so coverage stays about the same.
- A transparent PNG input is drawn in its own shape (its alpha replaces the portrait cutout and the rectangle fade). Use it for abstract shapes and pre-cut subjects.
- OUT_DIR must not be the input folder: a same-name output overwrites the photo and the next run paints a painting.
- Source images on a canvas: export them with `export_image` (stay under the size limit, about 780px long edge is enough) and copy the saved blob into a source folder.

## Do not change without the owner

The recipe constants at the top of `src/crayon/cli.py` are the approved look: `FLOW 0.7`, `PALETTE 12`, the three passes, the wax values, `EDGE_SIDE 0.09`, `EDGE_BOTTOM 0.14`, `EDGE_EXP 0.3`, `MARGIN 0.12`. Rejected along the way: dense pastel grain (reads as noise), snapped crosshatch dashes (loses likeness), any background behind the drawing (paper or photo), a more detailed portrait pass (reads less human), edges that fade into sparse dashes, crops through the body.

## Check before reporting

- Read the output image yourself: likeness or landmark legible, no stray shapes (portrait cutouts can pick up a tree trunk).
- All three QA checks say ok.
- On a canvas, show the source next to the result.
