# Kinahan true crime: how the effects work

This is a reference for the techniques used in this film, so they can be reused. [PRECOMPS.md](PRECOMPS.md) is the
history: what was asked for, each correction, and where each asset came from. This file covers how each effect is
built in EffectCraft. Every effect is made of editable layers, effects and expressions driven by a Python script over
the bridge (`effectcraft-cli run --commands steps.json --bridge 9877`). Nothing is baked.

## Building live

- **One script per precomp.** It deletes its own layers, rebuilds them, and saves:
  - `p01_cameras.py`, `p02_google.py` + `p02_cards.py`, `p03_cards.py`, `p04_reviews.py`, `p05_bust.py`
  - film pass: `tools/film_fx.py`
- **Run order:**
  1. `p02_google.py`, then `p02_cards.py`, then `p03_cards.py`. The card script remakes the card comps that P03 uses.
  2. `p04_reviews.py` and `p05_bust.py`.
  3. `tools/film_fx.py` last. It reads every precomp's cuts.
- **Steps go in one JSON batch per run.**
  - Every expression carries a `//` comment saying what it does and why.
  - In a Python f-string, write `\\n` for the JS newline. A real newline breaks the string. This happened many times.
- **Imports go one file per `file.import`.** Check each with `project.usage` before using it. A batched import of 36
  files dropped some, and the next steps failed on missing items.
- **Timing:**
  - Set `in` to 0, then `out`, then `in`, so the out-point is never before the in-point.
  - Moving a layer in time means its `start` too (`layer.timing {start}`), or its content plays from the wrong point.
- **Precomps and their layers must be at least as long as the precomp around them.** Layers inside a comp end at that
  comp's length. That blanked the screen in P02 and the cards at 10 s, and blanked P04's last close-ups.

## Cameras

Every shot is its own two-node camera, trimmed to the shot. The topmost active camera wins, so `layer.arrange front`
each new one. One camera does one move; a new angle is a new camera, never a zoom.

- **Position from an angle:** the camera sits at `poi + d * (sin(yaw)cos(pitch), sin(pitch), -cos(yaw)cos(pitch))`.
  `off()` in every script computes that unit offset. Both `poi` and `position` are expressions that share one `var`
  block, so distance, pan and drift stay in step.
- **Drift:** each shot moves a little:
  - `x = cx + dx * v * (time - mid)`, with the direction cycling `DIRS` (right, up-left, down, left, up-right, down-left)
    so consecutive shots never slide the same way.
  - The speed is in screen terms: `v ≈ 0.12 * d`, or a fixed px/s.
- **Rack focus:** depth of field is on, with the focus distance by expression:
  - `d * (1.6 - 0.6 * q)`, `q = 1 - (1 - t/r)^3`, `r = min(0.333, 0.75 * shot length)`.
  - Each shot starts soft at the cut and pulls sharp onto the subject within 10 frames, or within 3/4 of a short shot.
- **Depth-of-field look:** a steeper angle (yaw ×1.5, capped at 24°) with a wide aperture (60-300) blurs the page
  around the subject. Wide shots use about 30-40, so they stay readable.
- **Speed ramps:** curves for `p` (0 → 1 over the shot), used for distance, pan and roll:
  - **Expo in and out** (fast off the cut, slow middle, fast into the next cut, so cuts land on movement):
    `(sinh(a(2u-1)) / sinh(a) + 1) / 2`, with a = 3.5, or a = 2 for a gentler version.
  - **Exponential speed-up** (slow start, accelerating into a ramp cut): `(2^(6u) - 1) / 63`. Used for P02's pull-out.
  - **Expo push** (fast arrival, settling): `(1 - 2^(-6u)) / (1 - 2^(-6))`.
- **Framing for a time, not the end:** when a layout must be "in view at 5:15", compute where the camera is at that
  time from its own curve (`kong_pose()` in `p02_cards.py`), and place the layers for that framing.
- **Yaw to a target:** the pull-out leans its point of interest a fraction (`YAW_W`, 0.15) toward the newest card's
  live position (`thisComp.layer(card).transform.position`), easing card to card, then back to centre before the cut.
  The position stays on its path, so it reads as a yaw.
- **Following a moving layer:** `thisComp.layer(name).toWorld([x, y, 0])` gives a point on a (collapsed 3D) precomp
  layer in world space. Close-up cameras use it to track a card while it slides.
- **Canted push:** the camera's `transform/rotation` (roll on Z) by expression, from -28° toward -4° along the push.
  Combined with a small yaw and pitch, this gives a Dutch-angle push.

## Match cuts and the highlighter (P01, P03)

- **Lining up:** every headline or card is placed so its key word sits at the same screen spot. Cutting between them
  then holds the name still while everything else changes.
- **The highlighter:** a yellow solid (#ffe600) in Multiply, its anchor at the left edge.
  - The scale X expression sweeps it on: `100 * (1 - (1 - u)^3)` over 0.2-0.25 s.
  - In 3D comps it's its own 3D layer, 1 px in front of the card.
  - Word widths come from `PIL.ImageFont.getlength` in the real font (Roboto Medium 42 on the cards), so the bar fits
    the word.
- **Pace:** fast, then slow, then fast. Quick 2-frame word close-ups sit between long, slowly drifting wide shots.

## Eyeline cuts (P01 end)

- **Centring:** each close-up camera is centred between the subject's eyes, measured from a straight-on render with a
  grid overlay.
- **Matching:** the distance is chosen so the eyes sit the same width apart on screen in every photo:
  `d = 1500 * eye_spacing * k / 495`. Each cut lands on the eyes.
- **Extra photos:** they sit far off to the side (`PH_X`) so the highlighter and paper never overlap them.
- **Motion blur:** off on those photo layers, and on the white paper. Motion-blur sub-frame samples reach across a cut
  into the other camera, and painted white frames over the photos.

## OLED screen (P02 and the whole film)

- **Screen comp (`02 google screen`):**
  - The real google.com screenshot, at 2× resolution, with a white margin so steep angles never show an edge.
  - The search text is a real text layer. `sourceText` builds the typed string with `charAt` in a loop (`substr` isn't
    callable in EffectCraft), plus a blinking `|` caret.
  - The mouse pointer is an SVG pasted as a shape layer (`edit.pasteSvg`), with its anchor on the tip. Position comes in
    on an ease, there's a click dip in scale, and it hides when typing starts.
  - **Collapse transformations** on the screen layer keeps the text sharp in the word close-ups.
- **Light-mode Google:** headless Chrome over DevTools (`tools/shot_google_light.py`). It needs
  `Emulation.setEmulatedMedia(prefers-color-scheme: light)` and the header `Sec-CH-Prefers-Color-Scheme: light`, because
  Google picks its theme server-side from that client hint. `hl=en&gl=us` keeps country lines off the page.
- **Subpixel grid** (`tools/make_oled_mask_global.py`): a numpy mask, Multiply at 100%, over the whole main comp.
  - Each 6 px pixel is three 2 px bars. Each bar is its colour at 255 and the other two channels at 90. The gap row is
    grey 150.
  - Hard bars (0 in the other channels, a black gap) cost two-thirds of the light and looked far too dark.
  - `OLED drive`, an adjustment layer above it, has Levels (input white 0.62) and a small Glow (threshold 75, radius 4)
    so the subpixels look lit.
- **Exposure on light pages:** P02's look is at -0.3. A +0.6 lift left from the dark page clipped the logo and text
  on the white page.
- **The tutorial rig** (`tools/fake_screen.py`, from "Create a fake screen effect", the Craters / ProductionCrate):
  - Grid ×3 (R/G/B, Soft Light, anchors 1 px apart) plus a black Darken grid, then Gaussian 2, Bulge, and Craft
    Chromatic.
  - Bulge and Chromatic centres follow a `center` null: `pos / [thisComp.width, thisComp.height]`, because those
    centres are 0-1.
  - It's kept as an option. matt preferred the mask version.

## Cards and photos (P02, P03, P04)

- **Card comps:** each card is its own 900×720 comp of editable layers: a white rounded card, a real Google Maps crop,
  and Roboto title / place / stars / reviewer / quote / source.
  - Maps come from headless Chrome. `tools/crop_maps.py` crops around the red pin.
  - Stars appear only where the source gives a rating.
- **In 3D:** each card is a collapsed 3D layer at its own depth (100 apart, so cards never intersect), oriented to face
  the camera (`orientation` X 8, Y 25), plus a few degrees of tilt of its own.
- **Pop-in:** a damped spring on scale, `s * (1 - e^(-7k) cos(16k))`. For quick cuts it's faster:
  `e^(-28k) cos(34k)`, about 0.12 s.
- **Slide-in:** position eases out from 650 screen px outside the frame to its place, so the cards move with the pull.
- **Place photos:** each is its own comp: a white rounded border plus the image with a rounded mask. No shadows.
  - P03 places ten round each card in `SLOTS` (x, y, z, scale, crop, roll), mirrored card to card.
  - P02 parents four to each card (in the card's own px), so they ride its slide and yaw.

## Film pass (`tools/film_fx.py`)

- **Cuts:** read from each precomp's `look` exposure expression (`cuts = [...]`).
- **Burns:** each cut gets a white 16mm burn (Ezra Cohen pack). The burn windows were found by a per-frame brightness
  scan, `signalstats YAVG`, for near-white peaks.
  - It plays in Soft Light, time-remapped so the whole window fits the shot (at most 0.33 s):
    `w0 + u * (w1 - w0)`, `u = (time - inPoint) / (outPoint - inPoint)`.
  - **Exposure ramp:** an adjustment layer under each burn, `+1.4 * (1 - u)^2`, peaking on the cut frame. When it
    ramped up instead, the cut frame dipped darker.
  - **Tint:** a Multiply copy of the burn fades out with it (30%), so the burn reads on white. Soft Light alone barely
    changes white.
- **Grain:** the `Noise` effect is removed. The pack's fine colour grain goes on top of the main comp in Hard Light 70%,
  looping by time remap (`time % 9.95`).
- **Transitions:** on the precomp cuts. The pack's clips are ProRes 422 with no alpha, built for Color Dodge.
  - They're placed so their whitest frames land on the cut, then trimmed to 0.25 s either side at 55%.
  - The whole clip in Color Dodge whited out about a second.

## Halation

`halation` is an adjustment layer near the top of the main comp. It has one warm Glow on the mid-tones: threshold 45,
radius 80, intensity 0.25, A & B colours orange to red-orange. Bigger bloom or lower thresholds turned the white comps
into solid white.

## Black-and-white bust (P05)

How P05 was built, in stacking order, back to front. Everything except the cutout is live layers and effects.

1. **Cutout (the one baked step):** `tools/cutout_bust.py` takes the sharpest photo of him (3333×2498), crops it to
   head and shoulders, and runs rembg `isnet-general-use`. The person model `u2net_human_seg` let the screen behind his
   head through. Output: an RGBA PNG.
2. **`bg`:** a dark solid with a radial Gradient Ramp (0.17 grey behind the head → 0.06 at the edges), 3D at z 400 and
   scaled 260% so the angled camera never sees its edge. Gradient Ramp start / end are 0-1 fractions of the layer, not px.
3. **`grid` (parallax):** a Grid effect (Width & Height Sliders, 220 px cells, 2.5 px light grey lines at 70%) on a 3D
   solid at z 300, between him and the background.
   - **Parallax:** it's farther from the camera than he is, so it scales slower as the camera pushes.
   - **Fade:** a band mask with a vertical-only feather (`masks/mask/feather` = [0, 520]), centred on his head, fades
     it at the top and bottom. The mask is in layer px, and the layer is at 230%, so size the band to the part the
     camera sees.
   - **Order:** put the grid in front of the background solid, or it's hidden.
4. **`bust`:** a 3D layer at z 0 with:
   - Black & White.
   - Levels (in black 0.08, in white 0.88, gamma 0.9), for crushed blacks and bright whites.
   - A feathered Linear Wipe from the bottom (completion 22, feather 500), so the photo's cut-off fades out.
5. **`halation low` (lower-quadrant bleed):** an adjustment layer with a warm Glow (Screen, A & B colours orange →
   red-orange, threshold 22, radius 140, intensity 2.2), masked to the lower half with a vertical feather of 600. The
   glow bleeds up through his shirt and dies out before his face.
6. **`lcd` + `lcd drive` (display look):** the full-frame subpixel mask (`media/oled_mask_global_1080x1920.png`) in
   Multiply at 100%, plus a small Glow above it (threshold 60, radius 5, intensity 0.6) so the subpixels look lit. It
   sits on top of the main comp's grid, so the display look reads on a dark frame.
7. **`look`:** P01's look layer, steady, exposure -0.3, which makes it darker while still letting the LCD mask
   through.
8. **`cam_push`:** one two-node camera at 15° yaw (`ANGLE`).
   - **Push:** from 1900 to 1150 onto his face, ease-out `1 - (1-u)^2.2`, the cant easing from -3° to 0.
   - **Shifting depth of field:** the focus distance starts on the grid (`d + GRID_Z`) and racks onto his face over the
     first 60% (smoothstep). Aperture 130, so only the face holds focus.

## Rendering

- **Memory:** full renders of the whole film run out of memory on this machine. C: is nearly full, so the pagefile
  can't grow, and allocations fail even with 46 GB of RAM free.
  - Close the EffectCraft window (about 14 GB).
  - Render in pieces with `--start/--end`. Render the heaviest second frame by frame with `render-frame`, one process
    per frame.
- **Joining:** join with ffmpeg's concat **filter** (`fps=30, setpts=N/30/TB` per piece). The concat demuxer broke
  timing when a frame-by-frame piece was in the mix (7253 s, 427 frames).
- **Phone copies:** anything over 30 MB needs a copy at a set bitrate to reach the phone.
