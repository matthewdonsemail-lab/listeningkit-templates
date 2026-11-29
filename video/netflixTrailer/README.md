# Netflix-trailer launch video (the @_ganimate_ style)

A launch video that cuts like a film trailer: a voice-over, one or two words on screen at a time, cream flash frames on
the cuts, the picture's exposure ramping up into each flash, a B&W opening that turns into a muted teal/cream colour
grade. Measured frame by frame from [@_ganimate_'s "POV: your launch video looks like a Netflix trailer"](https://x.com/_ganimate_/status/2126774415220429065)
(44.43 s, 1080x1080, 30 fps) and rebuilt in EffectCraft. The worked example, shot list and comparison:
[`projects/netflix-trailer`](../../projects/netflix-trailer/README.md). The technique write-up:
[`skills/netflix-trailer-style`](../../skills/netflix-trailer-style/README.md).

## Make a new one

1. Record or get the voice-over. Transcribe it for word times: `python video/streamerVertical/scripts/transcribe.py vo.wav`.
2. Copy `projects/netflix-trailer/trailer.json` to `projects/<name>/trailer.json` and edit it:
   - `shots`: one entry per cut, `{t, media, label, push}` or `{t, card: "bw"|"film"}` (a text card on the dark
     background). A shot ends where the next starts. Put cuts on the voice-over's words (the source cuts land on the
     word, 0-0.35 s before it is spoken).
   - `cards`: the words. One entry per line of type; each word has its own in time `t` (put it on the spoken word,
     the source shows words up to ~0.3 s early) and optional `out`, `bloom`, `style` (Bold for the emphasis word),
     `type: "typewriter"`.
   - `flashes`: the cuts that get a flash frame (1 or 2 frames).
   - `ramps`: an exposure ramp into each flash (`a` = start, `b` = the flash time).
   - `audio`: the VO + music mix (it's laid in as `ref_audio`).
3. Build, validate, look, render:

```sh
uv run --no-project --with pillow --with numpy python video/netflixTrailer/build.py projects/<name>/trailer.json
uv run --no-project --with numpy python video/netflixTrailer/validate.py projects/<name>/<name>.ecproj
uv run --no-project --with pillow python video/netflixTrailer/sheet.py projects/<name>/<name>.ecproj REF.mp4 sheet.jpg 0.4 7.7 11.6 ...
python video/streamerVertical/scripts/render_chunks.py projects/<name>/<name>.ecproj projects/renders/<name>.mp4
uv run --no-project --with numpy python video/netflixTrailer/validate.py projects/<name>/<name>.ecproj --video projects/renders/<name>.mp4
```

The build is headless (`effectcraft-cli run --commands`), ~10-20 s; the full 44 s render is ~2 min.

## The style, with the numbers

All measured from the source with `analyze.py` (per-frame luma, frame-difference cuts, flash frames, audio onsets) and
`text_track.py` (where the bright type is in every frame). Raw data: `projects/netflix-trailer/analysis/`.

### Text appear

| rule | number (source) | in the builder |
|---|---|---|
| font | geometric grotesk, sentence case, cream `#F5F1E4`-ish (text pixels 236-250) | Satoshi Medium, `textColor` |
| line size | "Connection" is 358 px wide, cap height ~50 px = **70-72 px** Satoshi; emphasis cards 80-160 px | `baseSize` 72, per-card `size` |
| position | one line, centred on the frame (cap centre at y 540) | baseline = 540 + 0.375 x size |
| words | **one word at a time, on the spoken word**; one text layer per word | `cards[].words[]` |
| layout | "fill" (most lines): the whole line is laid out centred and words appear in place; "recentre" (every / pocket, It's all possible.): the visible words re-centre on each new word, a hard jump | `layout` |
| first word of a line | **blooms in**: lands soft and glowing, sharp after **7 frames (0.233 s)**; halo pixel count 27.6k, 18.8k, 16.9k, 16.9k, 12.5k, 7.6k, 7.6k, 1.1k | Gaussian blur 6 x (1-u)^2 + Glow (Based On Alpha, threshold 0, radius 70) 5 x (1-u)^1.5 |
| later words | **hard cut in**, no fade | plain layer in point |
| emphasis | the key word one weight up ("every **pocket**", "Every **step**", "**wiive**") | `style: "Bold"` |
| typewriter | the opening word and the URL type on: "Connection" 10 chars in 0.2 s (50/s), "wiive.it" 8 chars in 0.67 s (12/s) | text animator, opacity 0, Range Selector start 0 -> 100 % (Square shape) |
| exit | words leave first-in-first-out as hard cuts, 0-2 frames before the cut/flash; the rest stay where they are | per-word `out` |
| big type | "There is nothing" ~300 px, scrolls left accelerating (x 198 -> -330 -> -750 at 11.5 / 11.7 / 11.8 s) and stops dead, edges out of focus | `layout: "bigscroll"`, x = u^1.6 over 0.3 s, directional blur from speed, two feathered blur adjustments on the edges |

### Transitions

| rule | number |
|---|---|
| hard cuts | 76 cuts in 44 s; shots 0.1-2.3 s, median ~0.33 s in the montages, 1-2 s on the hero shots |
| flash frame | **1 or 2 frames** of solid cream on the cut: `#F2EEDF` (luma 235) in the B&W half, `#E5DAB8` (RGB 229,218,184) in the colour half; 10 flash events = 15 frames |
| exposure ramp into the flash | 0.1-0.33 s before the flash the frame brightens x1.6 (every pocket: luma 25 -> 40) to x4 (Connection: 13 -> 55) with bloom; the flash follows |
| smear | one 0.17 s horizontal light-streak shot between B&W shots (3.0 s) |
| frame-in-frame | "further Apart": the shot shrinks (expo-out, 0.33 s) into a 546 px box, four 36 px cream squares mark its corners |

### Exposure

| ramp | shape | measured |
|---|---|---|
| pre-flash (5 of them) | expo-in `S x 2^(10(u-1))`, u reaching 1 on the frame before the flash; "step" when the source jumps (0.67 s: 13 -> 51 in one frame) | +1.0 to +1.8 stops, Glow (threshold 70, radius 70) riding it, gamma lifted 1 + 0.35 x S x k so the dark card comes up too |
| logo end | slow `S x u^1.8` over 2.47 s (41.0 -> 43.47 s): luma 32 -> 92 | +1.3 stops, no glow (the URL stays crisp) |
| afterglow | after the last cut the card decays `(1-u)^2` in 0.13 s (luma 64 -> 28 -> 22 -> 18 -> 16) | +1.5 stops decaying |

### Grade

| part | look | in the builder |
|---|---|---|
| 0-5.8 s | B&W, cream highlights, crushed blacks (luma 2-5 on cards), heavy grain; cards have a huge out-of-focus cursive swirl behind the type | Black & White -> Tritone (#F4F0E2 / #77746B / #030303) -> contrast +28; Noise 7 |
| 5.8 s on | muted colour, teal-black shadows (cards RGB 15,17,18), cream highlights, soft centre light on cards | Tritone (#ECDFBB / #6A6E66 / #0C1517) blended 30 % with the original; Noise 3.5 |
| letterbox / vignette | none / soft radial centre light on cards only | generated card PNGs |

## Files

- `build.py`: JSON -> `.ecproj` (+ `<name>.build.json` for the validator). Stack: card backgrounds < shots < grade <
  grain < words < edge blur < ramps < placeholder labels < flashes.
- `validate.py`: the rules above (T1-T4 type, X1-X3 flashes and ramps, G1 grade, C1 coverage; `--video` checks the
  render's flash frames, black frames and ramp brightening; `--source` compares flash timing and the luma curve).
- `analyze.py`, `text_track.py`: measure a reference video (cuts, flashes, luma, onsets; text bbox per frame).
- `sheet.py`: source | rebuild frame pairs at given times. `plot_luma.py`: the luma curves of both.
