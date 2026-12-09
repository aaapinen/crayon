# crayon

Photo in, hand-drawn wax crayon out. On a transparent background, so it drops onto any page, card or slide.

Strokes follow the shape of what they draw, colours come from a 12-crayon box picked from the photo, and every stroke has mottled wax coverage. The drawing ends on purpose: dense until a short ragged edge, then nothing.

## Run

```bash
uvx --from git+https://github.com/aaapinen/crayon crayon photo.jpg out --mode scene
```

Or install it:

```bash
pip install git+https://github.com/aaapinen/crayon
crayon photo.jpg out --mode portrait
```

Writes `out/photo-crayon.png`, a transparent PNG at 1000px on the long edge.

## Options

| Option | What it does |
|---|---|
| `--mode portrait` | Cuts out the person, square crop, upright strokes on skin. If the cutout misses the person, set the subject box with `--rect x0,y0,x1,y1` (fractions of the photo). |
| `--mode scene` | The whole photo as a landscape postcard. Horizontal dashes for sky and water, an extra fine pass so landmarks stay readable. |
| `--sparse 0-8` | How much paper shows between strokes. 0 is full coverage, 4 is mostly lines. 5 to 8 thin the detail strokes too, for abstract or soft sources. Decimals work (`1.5`). Defaults: scenes 1, portraits 0. |
| `--sparse all` | Renders levels 1 to 4 (`NAME-sparse1.png` ... `NAME-sparse4.png`) so you can compare them and pick. |
| `--length X` | Stroke length multiplier. 1 is the default look; 2 to 4 gives long, loose lines. |
| `--width X` | Stroke width multiplier. 1 is the default look; 2 to 4 gives broad crayon, with fewer strokes so coverage stays about the same. |
| `--name NAME` | Output file name. |
| `--seed N` | Same seed, same drawing. Change it for a different hand. |
| `--size PX` | Long edge of the output. Default 1000. |
| `--preview` | Also writes `NAME-preview.png` on paper, for looking at it. |

A PNG with transparency is drawn in its own shape: only the opaque part gets crayon, and its outline is the edge of the drawing.

Use a different folder for output than for input, or a render can overwrite its own photo.

## Three rules, checked on every render

1. **Never cut off.** Nothing is drawn near the image edge.
2. **Never too sparse at the edge.** The last band of the drawing keeps most of the coverage of the middle. No trail of scattered dashes.
3. **Never a background.** Every pixel off the drawing is fully transparent. White crayon stays white and solid.

Each render prints the three checks and exits with code 1 if any fails.

## For agents

`skill/SKILL.md` is an agent skill (Claude Code and others) that wraps this tool: when to use each mode, the rules, and what to check before showing a result. Copy the `skill` folder into your agent's skills folder.

## License

MIT
