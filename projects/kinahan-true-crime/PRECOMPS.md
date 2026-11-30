# Kinahan true crime: precomps

How this video is built: one main 9:16 comp, and each beat of the story is its own precomp. matt gives the directive for each one and it's built live in the open EffectCraft window (bridge on port 9877), one precomp at a time. When a precomp is right, it goes in this file as a directive we can reuse.

The work came from the Hermes session "True crime" (2026-11-29).

## Main comp cleanup (before P01)

- No podcast or YouTube footage or audio. The podcast was research only. The clips and `source/` were deleted.
- The music bed and the `crt_vignette` layer were removed, and the Vignette effect came off `crt_tube`.
- No Kinahan intro and no exponential ramp layers at the start. The video opens straight on the voice.
- **10-frame J-cut:** each line's voice starts 10 frames before its picture cut. The gaps between lines are 0.25 s.
- A backup from before the clip removal is at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-pre-cleanup.ecproj`.

## P01 `01 article christy` (comp 3589, 0 to 2.4 s in the main comp)

**Directive:** open on the news articles about Christy Kinahan. Quick match cuts across several real headlines, with the words CHRISTY KINAHAN highlighted. A different 3D camera on every shot. Then cut to his face, full frame.

### Headlines (real articles, screenshots in `clippings/raw/`)

| Layer | Article | Time |
|---|---|---|
| hl1_it0924 | Irish Times, 24 Sept, "Christy Kinahan snr may have to settle for living in Iran" | 0.0 to 0.2 s |
| hl2_bc0919 | Bellingcat, 19 Sept, "Christy Kinahan's UAE Residence Visa Cancelled" | 0.2 to 0.4 s |
| hl3_it0922 | Irish Times, 22 Sept, "...faces no cartel-related criminal charges" | 0.4 to 0.6 s |
| hl4_it0924 | 24 Sept again | 0.6 to 0.8 s |
| hl5_bc0919 | Bellingcat again | 0.8 to 1.0 s |
| hl6_it0922 | 22 Sept, held until the face cut | 1.0 to 1.64 s |

- Each headline is lined up so CHRISTY KINAHAN sits in the same spot at the same size, so the cuts match on the name.
- `highlight`: one yellow bar under the name across every cut. It sweeps on in 3 frames at the start.
- Dublin Live and Irish Mirror returned 403s, which is why there are only 3 articles.

### The cameras (the part matt said is exactly right)

- **Every shot gets its own camera.** It's a two-node camera with its own yaw, pitch, roll and distance. Cameras don't zoom; a new angle means a new camera.
- **Each article is cut into several shots** that switch between three framings:
  - **wide:** the whole page
  - **title:** the headline centred
  - **word:** an extreme close-up on CHRISTY or on KINAHAN

  The order changes per article, so the same pattern never repeats twice in a row.
- **Every camera drifts right.** Wide and title shots drift at 300 px/s and word close-ups at 900 px/s, with the subject centred mid-shot. That way each cut lands on moving words.
- **Last article:** the cuts follow the voice. CHRISTY lands on the spoken "Christy" (1.017 s) and KINAHAN on "Kinahan" (1.263 s). The KINAHAN close-up holds, easing to a stop on the word until the face cut at 1.64 s.
- **Depth of field** is on (aperture 70), with the focus distance set to each camera's distance, so the subject is always sharp.
- **Naming:** cameras are named `s##_<article>_<framing>` (for example `s01_it_christy`) so they're easy to find in the timeline.
- `p01_cameras.py` builds them. It deletes the old shot cameras and makes new ones live:

  ```
  python projects/kinahan-true-crime/p01_cameras.py fast     # 19 shots, 2 frames each: the approved pace
  python projects/kinahan-true-crime/p01_cameras.py slower   # 13 shots, 3 frames each: current
  ```

**Pace (2026-11-30):** matt approved the 19-shot fast version, then asked for fewer, slightly longer shots. `slower` (13 shots, 3 frames each) wasn't slow enough. `slowest` (7 shots, one per article) came next, then `curve`. In `curve` the middle was still too quick because it had to fit the voice.

The project now uses **`long`** (matt: "go off the audio, make it longer"):
- **Off the voice:** the precomp no longer fits the voice. It's 8.2 s, and the face cut moved from 1.63 s to 7.4 s.
- **Slow middle, per article:**
  - a long wide or title shot (20 to 24 f, drifting at 40 px/s)
  - then a depth-of-field close-up on his face in that article's photo (16 f). It uses a steeper angle and a wide aperture (300) so the page falls out of focus around the face.
    - Bellingcat: the portrait.
    - 22 Sept: him walking.
    - 24 Sept: no face shot, because its photo is Jim O'Callaghan.
  - then two held close-ups on that headline's own title words (10 to 14 f each). They use the same depth of field as the face shots (matt: "perfect"): the word stays sharp and the lines above and below blur.
    - **Rack focus:** each word close-up starts soft at the cut (focus 60% past the word) and pulls into focus on the word over 10 frames, with an ease-out.
    - **Drift:** each word close-up drifts its own way at 80 px/s: right, up-left, down, left, up-right, down-left. They no longer all slide the same way.
- **CHRISTY / KINAHAN name close-ups:** the quick 2-frame transition cuts and the final KINAHAN hold get the same treatment as the title words.
  - **Depth of field:** the same steeper angle and wide aperture.
  - **Rack focus:** over 3/4 of the shot when it's shorter than 10 frames, so a 2-frame cut goes soft to sharp within its 2 frames.
  - **Drift:** the 2-frame cuts each drift a different way, continuing the same direction cycle as the title words. The hold keeps its ease-to-a-stop on KINAHAN.
- **End: eyeline cuts (6.73 to 8.47 s), 12 cuts.** matt: "eyeline cuts of the shifting depth of field close-up of the subject's face", and no headline shots.
  - **Extra photos of Christy Sr** (matt: "get some other shots of Christy"), found on a Bing image search and downloaded to `clippings/christy_raw/`. Three made it in, saved as `media/christy_c03_conference.jpg` (smiling, at a conference), `christy_c04_tie.jpg` (younger, in a purple tie) and `christy_c16_looking.jpg` (three-quarter, looking right).
    - **Layout:** each sits on its own 3D layer `ph##_<key>` for just its shot. It's placed 6000 px to the right of the page (`PH_X`), so the highlight bar and the paper never overlap it.
    - **White-frame fix (matt: "a white clipping of the background on the new shots"):**
      - The motion-blur samples at each cut picked up the previous camera, and the white `paper` solid painted over the photo. `paper` and the photo layers now have motion blur off. The headline pages keep theirs for the slide smear.
      - Each photo layer gets a 1-frame handle on each side.
      - The c04 camera moved in to 420, because his eyes sit near the top of that small photo and the view ran off its edge.
    - **Left out:** shots of his son Daniel, the DEA reward posters (too small), the sunglasses shot (no eyes), and repeats of photos already in use.
  - **Order:** 22 Sept, c04, Bellingcat, c16, 22 Sept, c03, Bellingcat, c04, 22 Sept, c16, Bellingcat, c03. Frames: 8, 7, 6, 6, 5, 4, 4, 3, 3, 2, 2, 2.
  - **Eye match:** each camera is centred between his eyes. The distances are set so the eyes sit about the same width apart on screen (about 495 px; c04 is a little closer), so each cut matches on the eyes.
  - **Treatment:** the same depth of field, rack focus and per-shot drift direction as the word close-ups.
  - **Pace:** they speed up, then cut to the full face at 8.47 s.
  - **Layers:** each montage shot sits on its own duplicate headline layer, `hl7` to `hl15`. These are deleted and remade on every run.
  - **Rejected:** a first try that cut between the title words, names and faces at the end. matt didn't want headline shots there.
- The precomp is now 9.2 s.
- **Known issue (since the 19-shot version):** the first frame after each camera cut blends in the previous camera's view, probably from motion blur sampling before the cut. On frame 0 there's no previous camera, so it blends in the plain flat page.
  - Bellingcat: VISA, CANCELLED. 22 Sept: CRIMINAL, CHARGES. 24 Sept: LIVING, IRAN.
  - The word positions are in `WORDS` in `p01_cameras.py`. They were measured from a straight-on render, where a camera at distance 1500 with zoom 1500 gives 1 px per comp px.
- Then the Bellingcat title, 14 f.
- **Quick shots:** a 2-frame word close-up sits between each one.
- **Pace:** the start is quick (three 2-frame word cuts). The end speeds up: title 4 f, then 2-frame cuts, then KINAHAN held 8 f into the face.
- **Face shot:** `cam_face` and `article` moved with the cut. `paper` and `highlight` end on it.
- **Main comp:** the P01 layer in the main comp still ends at 2.4 s.

The `curve` version is kept below for reference:
- **Long shots:** wide and title shots are held longer and drift slowly.
- **Quick shots:** 2-frame word close-ups are the transitions between them.
- **Pace:** fast at the start, slow in the middle, fast again at the end.
- **Headlines:** retimed to fit: hl1 4 f, hl2 11 f, hl3 11 f (one long title shot), hl4 2 f, hl5 2 f, hl6 to the face cut.
- **Start:** CHRISTY 2, KINAHAN 2, CHRISTY 2.
- **Middle (matt: "middle even slower"):** Bellingcat wide 9 f, then the 22 Sept title 11 f. Both drift at 120 px/s instead of 300.
- **End:** KINAHAN 2, CHRISTY 2, CHRISTY 2 (on the spoken "Christy"), title 4, CHRISTY 2, KINAHAN 2 (on the spoken "Kinahan"), wide 2, then KINAHAN held 7 f into the face cut.
- 13 shots in all.

The 19-shot project is backed up at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-p01-19shots.ecproj`.

### Face shot (1.64 to 2.4 s)

- `cam_face` frames his face from the 22 Sept article photo so it fills the frame, then pulls out, easing out on the last frame.
- The cut lands on the end of "Kinahan".

### Look (adjustment layer `look`)

- Exposure base -0.4.
- Exposure flash of +0.35 over 2 frames on every camera cut, and +1.0 over 0.2 s on the face cut.
- Soft glow on the brightest parts only.
- Grain, and contrast 20.
- Posterize Time at 12 fps.
- Motion blur with a 90° shutter, so the slide smears but the letters stay readable.
- Not blown out. The black type has to read. matt pushed back twice on too much blow-out.

### What matt corrected along the way (don't repeat these)

- An angle that was too steep: keep it around 15° or less.
- Zooms or push-ins inside a shot: use separate cameras instead.
- Static cameras: the camera has to move across the words.
- Too much blow-out.
- Shots that weren't on a single word.
- Too few cuts per article.

## EffectCraft note

EffectCraft crashed twice at about 48 GB of RAM while idle. "Cache Frames When Idle" is turned off in its prefs. The prefs backup is at `C:/Users/0/AppData/Local/hermes/cache/scratch/ec-prefs-backup.json`.

## Main comp (2026-11-30)

matt: "fuck off everything in the main comp". The voice, captions, footage, flashes, CRT, grain and grade layers are all deleted.
- It now holds P01 at its full 9.23 s, then P02 from 9.23 s. It's 13.7 s long.
- A backup from before the clear is at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-before-main-clear.ecproj`.

## P02 `P02 google search` (main comp 9.23 to 13.7 s)

**Directive:** the google.com home screen, then "Best hotel in Hong Kong" typed into it, on a 25° angled OLED screen. Then close-ups on the typed words: one shot per word, cutting when each word is finished and following it along as it's typed.

### The screen: comp `02 google screen` (4800x2700)
- **Page:** a real google.com screenshot, `clippings/raw/google_home_raw.png`. It was taken with headless Chrome at 1920x1080 ×2, with `hl=en&gl=us` so no country or language lines show. It's Google's dark theme, which suits the OLED.
- **Background:** the `screen bg` solid (#22242a) fills the margin, so angled shots never see an edge.
- **`typed`:** Arial Regular 32, colour (232,234,237), left-justified at (1912,1085), so it sits in the search box like real input.
  - It types "Best hotel in Hong Kong" from 1.0 s at 8 characters a second, with a blinking `|` caret.
  - The expression builds the string with `charAt`, because `substr` isn't callable in EffectCraft expressions.
- **OLED:**
  - `oled_mask_4800x2700.png` (from `tools/make_oled_mask.py`: 3 px pitch, 1 px R/G/B bars, a dark row every 3rd line) sits on top in Multiply.
  - `OLED drive` is an adjustment layer with Levels (input white 0.42) and Glow (threshold 55, radius 8, intensity 0.5).
  - The pitch was 6 px at first, which broke the letters into blocks in the word close-ups.

### The shots (`p02_google.py` rebuilds the cameras and look)
- **Room:** a near-black solid, with the screen as one 3D layer at the comp centre.
- **Collapse transformations** is on for the screen layer, so the typed text renders sharp through the camera. Without it the word close-ups were an 11× blow-up of the 32 px text.
- **camA_home (0 to 1.0 s):** 25° from the right on the Google logo and search box, pushing in from distance 1300 to 1150.
- **cam1 to cam5 (BEST, HOTEL, IN, HONG, KONG):**
  - **Timing:** each runs from the moment the previous word is finished to the moment its own word is. KONG then holds 0.6 s.
  - **Angle:** they alternate 25° left and right, with pitch ±6 to 8°.
  - **Distance:** 150 to 205, so each word fills most of the frame.
  - **Pan (replaces the caret follow):** each one pans slightly across its word, alternating left and right.
  - **Focus:** depth of field, racking into focus over the start of each shot.
- **Speed ramp (matt):** every shot's move is exponential in and out, `p = (sinh(3.5(2u-1))/sinh(3.5) + 1)/2`. It's fast off each cut, slow in the middle and fast into the next cut, so the cuts land on movement. The home shot pans right while it pushes in.
- **KONG (last shot):** pulls out from the word (distance 205) to the whole search line (900) on the same ramp.
- **Look:** a copy of P01's `look` layer, so it has the same grain and Posterize Time. Base exposure is +0.6 instead of P01's -0.4, because the screen is dark. There's an exposure flash on every cut.

### P02 additions (2026-11-30, later)
- **Mouse pointer:** a vector arrow (`mouse pointer`, an editable shape layer from SVG) inside `02 google screen`, under the OLED grid.
  - It comes in from the bottom right onto the search box (0 to 0.75 s, ease-out) and clicks at 0.8 s (a dip to 85%).
  - It hides at 1.0 s when typing starts, as Chrome does.
- **Long pull-out:** KONG (`cam5_kong`, 3.25 to 9.73 s) pulls out from the word to the whole page (distance 205 to 2000, aimed at (540,930)) on a gentler ramp (a=2), so it keeps moving for 6.5 s. P02 is now 9.73 s, and the main comp is 18.97 s.
  - `02 google screen` and its layers run to 10.2 s. When they ended at 5 s, the screen went black behind the cards.
- **Google Maps location cards** (`p02_cards.py`): the places Kinahan Sr reviewed on Google Maps as "Christopher Vincent".
  - **Research:** `~/.buzz/RESEARCH/KINAHAN_GOOGLE_REVIEWS.md` (Bellingcat / Sunday Times, via The Olive Press, 1 Apr 2024).
  - **The seven cards:** Hyatt Regency Barcelona Tower, Aurea Ana Palace (Budapest), Tasha's (Dubai), Asador Tehuelche (Costa del Sol, 5 stars), Lancet Laboratories (Johannesburg, 1 star), Tricky Ricky's (Guadalmina), Hong Kong.
  - **Each card** is its own comp of editable layers: a white rounded card, the real Google Maps crop, and Roboto title / place / stars / reviewer / quote / source.
  - **Maps:** `clippings/maps/` holds headless-Chrome screenshots, and `tools/crop_maps.py` crops them around the pin into `media/map_*.png`.
    - Tasha's uses a city-level Dubai map, because the article doesn't say which branch.
    - Lancet shows its Johannesburg labs.
  - **Ratings:** stars appear only where the article gives a rating. No ratings are invented.
  - **Depth:** in P02 each card is a collapsed 3D layer at its own depth between the camera and the screen, framed for the end of the pull-out.
  - **Pop-ins:** 4.4 to 8.1 s, farthest first, each with a damped-spring overshoot on scale.
  - **Focus:** the KONG camera's focus racks onto each card as it pops (0.35 s ease), with aperture 25.
  - **Run order:** `p02_google.py`, then `p02_cards.py`.
- **Cards face the camera (matt):** they were tilted at the screen's angle and cut into each other.
  - Each card's orientation is now square to the end camera (X 8°, Y 25°), plus a slight tilt of its own (`TILT` in `p02_cards.py`: a few degrees in X/Y and a 1.5 to 3° roll).
  - They're framed for the end of the pull-out.
- **Fade to black:** a `fade to black` solid on top fades P02 out over its last 0.8 s while the pull-out keeps going.
- **Smaller cards, background fade instead of a fade to black (matt):**
  - **Size:** cards are about 60% of the size they were (290 to 300 px wide on screen at the end, Hong Kong 380), so they all fit and read as the camera pulls out.
  - **No fade to black.** Instead the Google screen layer fades from 100% to 30% opacity (`BG_TO`) over the pop-ins (4.4 to 8.6 s), so the cards are what stands out.
  - **Focus:** the KONG camera's aperture is now 10. Focus still racks onto each new card, and the others stay readable.
- **Tighter cluster that moves with the pull-out (matt: "too spread out", "make them move with the camera"):**
  - **Layout:** the end layout is alternating ±150 px either side of centre, stacked 160 px apart down the frame, with Hong Kong last in the middle (`PLACE`).
  - **Motion:** each card's position slides in from 650 screen px outside the frame (`IN_PX`, outward from the centre) to its place, on a cubic ease-out from its pop to the end of P02. They come into frame as the camera pulls back instead of sitting still.
- **P01 highlighter on each card's name, with a close-up camera per card (matt):**
  - **Highlight bar:** each card comp has a `highlight` solid in P01's yellow (#ffe600), Multiply, behind the title. It sweeps on left to right over 0.25 s (cubic ease-out) and stays on.
  - **Pop timing:** pop-ins now start at 3.7 s and come every 0.85 s (`POP0`, `POP_STEP`), so each one is seen landing.
  - **Close-up camera:** 0.3 s after each pop, P02 cuts to that card's own camera (`hl_<key>`, 0.45 s), then back to the pull-out.
    - It's angled 20° either side of square-on (alternating), slightly from above, with depth of field (aperture 60) focused on the name.
    - It follows the card as it slides (`toWorld` on the card layer) and pushes in 12%.
    - **Distance:** set so the highlight bar is about 120 px tall on screen, with a long name allowed to run up to 15% past the frame width. Sizing by name width alone made the long names far and the short ones extreme.
  - **Length:** P02 is now 10.37 s (`HOLD` 6.5 in `p02_google.py`) and the main comp is 19.6 s. The card comps run 12 s; at 10 s they ended and the cards vanished.

### P02 reworked (matt, 2026-11-30: "at 5:15 all the cards in view, at 6:00 the close-up cuts, in a BRAND NEW precomp")
- **No close-ups or highlights in P02.** matt deleted the `hl_` cameras himself. P02 now ends at 6.0 s (`HOLD` 2.125).
- **Pop-ins** come every 0.25 s from 3.5 s (`POP0`, `POP_STEP`).
- **5:15 framing:** the layout is framed for where the KONG camera is at 5.5 s (0:00:05:15): ramp p 0.727, distance 1509.6, aimed at (485.7, 862.8). Every slide finishes at 5.5 s, so all seven cards are in view then. The camera keeps pulling out to 6.0 s, so the cluster shrinks a little into the cut.
- **Yaw to each card (matt):** the KONG camera's point of interest leans 35% of the way (`YAW_W`) toward each card as it pops (0.3 s ease), moving card to card. It eases back to centre between 5.0 and 5.6 s (`RECENTRE`), then cuts. The camera position stays on its path, so it reads as a yaw.
- **Run order:** `p02_google.py`, then `p02_cards.py`, then `p03_cards.py`. `p02_cards.py` remakes the card comps, which removes them from P03, so P03 has to be rebuilt after it.

## P03 `P03 card cuts` (main comp 15.23 to 20.9 s)

**Directive:** P01's treatment, with P02's Google Maps cards in place of the headlines.
- **Match cuts:** one card on screen at a time, each at the same spot (540,960). Every name lands in the same place, as CHRISTY KINAHAN did across P01's headlines.
- **Highlighter:** as in P01, a separate 3D Multiply solid in #ffe600 sits on each name (`hl_<card>`, 1 px in front of the card). It sweeps on left to right over 0.2 s at the start of that card's name shot.
- **Cameras:** 18 shots (`s##_<card>_<shot>`), with P01's angle cycle and drift directions.
  - `pin`: a close-up on the map pin, aperture 90.
  - `name`: the name with the highlight, sized so the bar is about 120 px tall, aperture 60.
  - `wide`: the whole card, aperture 30.
  - `pullback`: the last card, Hong Kong, pulling back.
  - Every shot racks focus in from soft at the cut.
- **Pace:** Hyatt and Aurea are fast (pin then name). Tasha's, Tehuelche and Lancet are slower (wide, pin, name). Tricky Ricky's is fast again. Hong Kong gets pin, name, then the pull-back. 5.67 s in all.
- **Look:** P01's `look` layer is copied in (base -0.4), with a +0.35 flash over 2 frames on every cut. The Google screen sits far behind (z 2500) at 25% opacity, for continuity with P02.
- **Script:** `p03_cards.py` rebuilds all of P03's layers on each run and keeps P03 in the main comp after P02. The main comp is 20.9 s.
- **White background and place photos (matt):**
  - **Background:** P03's background is a white `paper` solid, as P01. The dimmed Google screen is out.
  - **Photos:** rounded, white-bordered photos of each actual place float at different Z in front of its card, filling the empty space above and below it.
    - **Source:** the place's own photo from its Google Maps side panel, cropped by `tools/crop_place_photos.py` into `media/photo_<card>_a.png` (wide) and `_b.png` (detail). The crops stay clear of the price tags.
    - **Tasha's** uses the Dubai skyline, because the article doesn't say which branch. **Lancet** has none (its Maps page is a list of labs).
    - **Each photo** is its own comp (`photo_<card>_<a|b>`): a white rounded border, the image with a rounded mask, and a Drop Shadow in P03.
    - **Placement:** A sits above the card at z -260 (75%), and B below it at z -420 (85%, so it falls soft in the depth of field). Sides alternate card to card.
    - **Pop:** each pops in with a small overshoot at the card's cut.
  - **Wide shots:** Hyatt and Aurea now open on a short wide shot (0.2 s) so their photos are seen. P03 is 5.93 s, and the main comp is 21.16 s.
- **P02 cards cover the frame at 5:15 (matt: they were gathering small in the middle):** the 5:15 layout is now a two-column collage of big cards (580 px wide on screen, Hong Kong 660 across the bottom), zig-zagging down the whole 1080x1920 frame. The camera still pulls out to 6.0 s, so the collage shrinks a little into the cut.
- **P03 photos (matt: no shadow, way more, faster pop):**
  - **Shadow:** the Drop Shadow is gone.
  - **Crops:** each place now has six crops (`photo_<card>_a`-`f`).
  - **Placement:** ten photos sit round each card (`SLOTS`, x1.6 `PH_SCALE`), above it, below it and peeking in at the sides, from z -120 to z -600. They mirror left and right card to card.
  - **Pop:** each pops in fast (0 to full in about 0.12 s, a quick overshoot), 0.025 s apart, so it suits the quick cuts.
  - **Imports:** the photos are imported one by one and checked before the comps are built. A batched import left some missing.
- **P02 round 3 (matt):**
  - **Ramp cut:** the KONG pull-out is now an exponential speed-up, `p = (2^(6u) - 1) / 63` (`EXPO_OUT`, `PULL_K` in `p02_google.py`). It's slow off the typing, then accelerates out into the cut to P03.
  - **5:15 pose:** `p02_cards.py` now works out the camera's pose at 5:15 from that same curve (`kong_pose()`: distance about 1033, aimed at (444, 797)) instead of a hard-coded number.
  - **Depth:** cards are 100 apart in depth (950 to 350 from the camera, all in front of the screen) so they don't cut into each other.
  - **Yaw:** less of it. `YAW_W` is 0.15, down from 0.35.
  - **Photos round the cards:** the place photos also appear round the cards in P02 (`p2ph_<card>_<n>`, four per card).
    - Each is parented to its card, so it slides and yaws with it.
    - They sit outside the card's edges, a little in front, at about the card's own size.
    - Each pops in fast just after its card lands.
    - `p03_cards.py` places them, because it rebuilds the photo comps.

## 16mm film burns and grain (matt, 2026-11-30)

Source: Ezra Cohen, "16mm Film Grain + Textures Pro 4K" (`C:/Users/0/Downloads/Ezra Cohen – 16mm Film Grain + Textures Pro 4K.zip`, 4.6 GB).
- **What was pulled out:** only the clips in use, one at a time, each made into a 1080x1920 H.264 copy in `media/film/`. Each 4K ProRes original was deleted straight after to save disk.
  - From `04_Burns`: Burn1-3 and Transition1-2.
  - From `01_Grain`: `16mmGrain_Fine_Color_HardLight`, its first 10 s.
- **Burns** (`tools/film_fx.py`):
  - **Where:** on every exposure-flash cut: 30 in P01 (the face cut included), 5 in P02, 19 in P03. The cut lists are read from each comp's `look` exposure expression.
  - **Which:** one of five white-burn windows, found by a per-frame brightness scan (near-white peaks, Y 170-184): Burn2 frames 41-48, Burn3 61-73 and 78-86, Transition1 1-19, Transition2 2-17. Picked at random with a fixed seed, so a rerun gives the same picks.
  - **How:** Soft Light (`burn_<n>` layers), time-remapped so the whole burn plays inside its shot: as long as the shot, at most 0.33 s, 2 frames on the quickest cuts. Burn1 is left out because it's dark, not a white burn.
  - **Look:** on P03's white cards Soft Light only tints a little. On P02's dark screen it reads as a warm/green flare.
- **Grain:**
  - The `Noise` effect is removed from the `look` layer in P01, P02 and P03.
  - The film grain clip is the top layer of the main comp (`film grain`), in Hard Light at 70% and looping (time remap `time % 9.95`).
- **Run order:** `film_fx.py` goes last, after `p01_cameras.py` / `p02_google.py` / `p02_cards.py` / `p03_cards.py`, because those rebuild the cuts and `p03_cards.py` wipes P03.
- **Backup:** the project from before this pass is at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-before-filmfx.ecproj`.
- **Stronger burns (matt: "an exposure ramp under each cut, stronger on white"):** each cut now also gets:
  - `exp_<n>`: an adjustment layer under the burn with Exposure up to +1.4 over the first 20% of the burn, then falling away (`EXP_PEAK`).
  - `burntint_<n>`: a Multiply copy of the same burn at 45% (`TINT_OPACITY`), so the burn's colour washes over white, which Soft Light alone barely changes.
  - On P03's white cards the cut now flashes up and washes orange / yellow / cyan before clearing.
- **Fixed: it kept going darker (matt):**
  - **Cause:** the Multiply burn copy was at full strength for the whole burn, and Multiply only darkens. The exposure ramp also only reached its peak 20% in, so the cut frame dipped darker (P03: 222 before the cut, 202 on it), and every shot ran darker than its base.
  - **Fix:** the exposure ramp now peaks on the cut frame itself (+1.4, easing down over the burn). The Multiply copy fades out with it from 30% (`TINT_OPACITY`, down from 45).
  - **Measured on P03:** about 236-238 between cuts (it was 222). The cut frame is a bright warm wash at 226, then back to clean.
- **Google in light mode (matt):**
  - **Screenshot:** `clippings/raw/google_home_light.png` (`tools/shot_google_light.py`), the same layout at 1920x1080 ×2 with `hl=en&gl=us`, swapped in for the dark one in `02 google screen`.
    - Windows is in dark mode, so headless Chrome's theme flags didn't work. The script drives Chrome over the DevTools protocol, emulates `prefers-color-scheme: light`, and sends `Sec-CH-Prefers-Color-Scheme: light`, which Google uses server-side to choose its theme.
  - **Background:** `screen bg` is white.
  - **Typed text:** `typed` is #202124, Google's light-mode input colour.
  - **Look:** the OLED subpixel grid shows strongly on white in the close-ups.
- **OLED brighter on the light page (matt: too dark):**
  - The subpixel mask is at 50% opacity, down from 100%, so its Multiply only takes half the light.
  - `OLED drive` Levels input white is 0.75, up from 0.42, since there's less to recover.
  - **Measured on the BEST close-up:** brightness 108 → 214. The home page measures 200. The subpixels still show up close.

## Main comp finishing stack (matt, 2026-11-30)

Top to bottom: `film grain` (Hard Light 70%) > `halation` > `OLED drive` > `OLED subpixels` > P03 / P02 / P01.

- **OLED over the whole film (matt: "it has to be above all of them"):**
  - **Moved:** the subpixel mask and `OLED drive` were moved out of `02 google screen` into the main comp, above all three precomps. `OLED subpixels` is the 4800x2700 mask, Multiply at 50%. `OLED drive` is Levels with input white 0.86.
  - **Washout:** its Glow came off, because over the whole film it washed P01 and P03 out to near-white.
  - **Trade-off:** P02's word close-ups no longer have the magnified macro subpixels. The grid is flat on the frame now, not filmed in 3D on the screen.
- **Halation / bloom bleed (matt: the light-leak, grain, bloom bleeds of the wiive.it trailer, `projects/netflix-trailer/source.mp4`):**
  - The reference has type and highlights blooming with soft halos and bright areas bleeding into the dark around them.
  - The `halation` adjustment layer has two Glows, both in Screen:
    - Bloom: threshold 62, radius 45, intensity 0.55, original colours.
    - Halation: threshold 70, radius 140, intensity 0.6, A & B colours warm orange (1,0.62,0.36) to red-orange (1,0.35,0.18).
- **Backup:** the project from before the move is at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-before-global-oled.ecproj`.
- **OLED dominant, a little mid-tone halation (matt):**
  - **Grid:** `OLED subpixels` is now its own full-frame mask (`tools/make_oled_mask_global.py` → `media/oled_mask_global_1080x1920.png`, 6 px pitch so it reads at frame size), Multiply at 100%.
    - The first version used hard R/G/B bars (zero in the other two channels) with black gap rows. That threw away two thirds of the light and was far too dark ("that LCD effect is too dark").
    - **Now:** each bar is its colour at 255 with the other two at 90, and the gap row is grey 150. The grid costs about 40% of the light.
  - **`OLED drive`:** Levels input white 0.62 (a ×1.6 lift), plus a small Glow (threshold 75, radius 4, intensity 0.35) so the subpixels look lit.
  - **`halation`:** just one warm Glow on the mid-tones: threshold 45, radius 80, intensity 0.25, A & B orange colours. The big bloom is gone.
- **Fake screen, from the tutorial matt sent ("Create a fake screen effect - After Effects Tutorial!", the Craters / ProductionCrate, https://youtu.be/prDU1YkayPY):**
  - **Replaced:** `tools/fake_screen.py` replaces the mask-based `OLED subpixels` / `OLED drive` with the tutorial's native-effect rig, expressions included. It sits in the main comp over P01-P03, under `halation` and `film grain`.
  - **`center` null:** the one control everything follows.
  - **`fake screen` adjustment layer:**
    1. Grid ×3 (3×3, border 2) in R / G / B, Soft Light, anchors offset 0 / 1 / 2 px so they interleave as subpixels.
    2. A black Grid (4×4) in Darken for the pixel gaps. It's at 60% here (the tutorial uses 28%) so the OLED dominates.
    3. Gaussian Blur 2.
    4. Bulge (radii 540×960, height 1.5).
    5. Craft Chromatic (Radial, amount 15) in place of ProductionCrate's plugin.
    - Bulge and Chromatic centres follow the null by expression: `thisComp.layer("center").transform.position` divided by the comp size, because EffectCraft takes those centres as 0-1.
  - **Left out:** the tutorial's fake depth of field (a radial Gradient Ramp as Camera Lens Blur's blur map), because our 3D cameras do real depth of field.
  - **Not downloaded:** the "assets" in the video description are ProductionCrate After Effects plugins (LaForge, CRT Factory, the free Chromatic Aberration behind an account sign-up). They don't run in EffectCraft, and the tutorial itself uses only native effects.
  - **Backup:** the project from before is at `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-before-fakescreen.ecproj`.
- **Back to the soft-grid OLED (matt: "before the backup it looked better"):** the project was restored from `kinahan-before-fakescreen.ecproj`. The fake-screen version is kept as `C:/Users/0/AppData/Local/hermes/cache/scratch/kinahan-with-fakescreen.ecproj`, and `tools/fake_screen.py` can rebuild it.
- **Google whites blown out (matt: "you can't make out what's on the screen"):**
  - **Cause:** P02's `look` still lifted exposure +0.6, a lift left over from the dark-mode page. On the white page, that lift plus the OLED drive pushed the page, logo and text into clipping.
  - **Fix:** P02's base is now -0.3 (`p02_google.py` and the live project). The Google logo is full colour again, and the buttons, cursor and typed text are crisp. The page itself stays white.

## Main comp edit (matt, 2026-11-30, later)
- **P02 ends on its 0:00:05:13** (`P02_LEN` 5.4667 in `p03_cards.py`). P03 follows at 14.7 s, with its layer start moved too.
- **P03 ends on s18:** Hong Kong's pin. The `_19` name and `_20` pull-back are gone.
  - Every P03 shot is 25% longer (`DUR_SCALE`), so P03 is 6.04 s.
  - The main comp is 20.73 s.
- **Transitions between precomps** (`tools/film_fx.py`, `TRANSITIONS`):
  - **P01 → P02:** `transition_1` (16mmTransition1) at 9.23 s. **P02 → P03:** `transition_2` (16mmTransition2) at 14.7 s.
  - **Blend:** matt took them for transparent clips, but they're ProRes 422 Standard with no alpha, built for Color Dodge, so they go on in Color Dodge.
  - **Placement:** each is positioned so its whitest frames land on the cut, then trimmed to 0.25 s either side (`TR_HALF`) at 55% (`TR_OPACITY`). The whole clip in Color Dodge whited out about half a second either side of each cut.
- **Burns:** `film_fx.py` was rerun for P03's new cuts (17 burns there, 52 in all), and the grain now covers 20.73 s.

## P04 `P04 real reviews` (main comp 20.73 to 25.23 s)

**Directive (matt):** the actual photos from Christy's reviews of the hotels, not rebuilt. A new precomp at the very end, with a canted camera rotating on Z, pushing forward on an exponential curve from very far away into the reviews.
- **Source:** Bellingcat's screenshots, saved in `clippings/bellingcat/`. They come from "Kinahan Cartel: Wanted Narco Boss Exposes Whereabouts by Posting Google Reviews" (30 Mar 2024) and "Cartel King Kinahan's Google Reviews Expose Travel Partners" (6 Apr 2024).
  - `steak_review`: his review text with five stars, "Christopher Vincent — Google review".
  - `tashas_reflection`: tashas Dubai Marina Mall, with his face in the window.
  - `aurea_photo`: Aurea Ana Palace, the man in the beige jacket.
  - `orange_tshirt`: Hyatt Regency Barcelona Tower, the man in the orange T-shirt.
  - `yacht_review`: "Fishing Adventures", Motor Yacht A.
  - `thetford_estate`: Thetford Estate, Harare, "Christopher Vincent · 2 years ago".
  - Left out: images of his son, of other named people, and the FaceCheck results.
- **The wall:** the six screenshots as 3D layers on white paper, at different depths (z -90 to 80), with the steak review in the middle.
- **`cam_push`:** starts 9000 away, ends 1480 from the steak review, on a curve `p = (1 - 2^(-6u)) / (1 - 2^(-6))` that keeps moving the whole 4.5 s.
  - It's canted, rolling on Z from -28° to -7°.
  - It's slightly off-axis (yaw 12°, pitch -8°).
  - Depth of field follows the distance (aperture 40).
- **Look:** P01's `look` layer, at a steady -0.4.
- **Script:** `p04_reviews.py` builds P04, puts it after P03 in the main comp, and stretches the grain, halation and OLED layers to the new 25.23 s end.
- **P04 reworked (matt):**
  - **First frame:** where the old far-away push was at 0:00:03:27 (distance 1568.6, roll -7.25°). From there `cam_push` pushes in slowly to 1150 over 2 s, rolling to -4°.
  - **Close-ups:** then six depth-of-field close-ups on the details inside the screenshots, P03 style, each with its own angle, drift and rack focus from the cut (aperture 70):
    1. tashas window reflection
    2. Aurea, man in the beige jacket
    3. Hyatt, man in the orange T-shirt
    4. Motor Yacht A
    5. Thetford Estate
    6. the steak review's text and stars, as the last shot
  - **Length:** 5.7 s. The main comp runs to 26.43 s.
  - **Look:** P04's `look` flashes on every cut, and `film_fx.py` now includes P04, so its six cuts get burns and exposure ramps.
  - **Fix:** the wall and paper layers run the full 5.7 s. They had ended at the old 4.5 s, and the last two close-ups went blank.

## P05 `P05 bust` (main comp 26.43 to 30.43 s)

**Directive (matt):** a new precomp with a bust of him, the actual Christy Kinahan, in black and white on a dark grey background, slowly pushing in.
- **Cutout:** `tools/cutout_bust.py` takes the conference photo (`clippings/christy_raw/c06.img`, 3333x2498, the sharpest of him), crops it to head and shoulders, and cuts him out with rembg `isnet-general-use`. The person model let the screen behind his head through. Output: `media/bust_christy.png`, RGBA.
- **`bg`:** a dark grey solid (#2a2a2c) with a soft radial Gradient Ramp (lighter behind his head, darker at the edges), 3D, behind the bust.
- **`bust`:** a 3D layer with these effects, all editable:
  - Black & White.
  - Levels: in black 0.08, in white 0.88, gamma 0.9, for crushed blacks and bright whites.
  - A feathered Linear Wipe (completion 22, feather 500) from the bottom, so the photo's cut-off at mid-chest fades into the grey.
- **`cam_push`:** one camera, a slow push from 1700 to 1150 onto his face over 4 s (ease-out, `1 - (1-u)^2.2`), with a cant from -3° easing to 0 and gentle depth of field (aperture 25).
- **Look:** P01's `look` layer, steady.
- **Script:** `p05_bust.py` builds P05, puts it after P04 in the main comp, and stretches the finishing layers. The main comp is 30.43 s.

How each effect works is written up in `EFFECTS.md`.
- **P05 round 2 (matt):**
  - **`gradient`:** a dark grey solid in front (2D). A Linear Wipe from the top (angle 180, completion 68, feather 900) makes it transparent at the top and full at the bottom, so his chest and the grid sink into the grey.
  - **15° push:** the camera sits at 15° yaw (`ANGLE`), pushing 1900 → 1150.
  - **`grid`:** a Grid effect (60 px cells, light grey lines at 70%) on a 3D solid at z 300, between the bust (z 0) and the background (z 400). It's farther from the camera, so it scales slower than him as the camera pushes: parallax. At z 700 it was hidden behind the background.
  - **Shifting depth of field:** focus starts on the grid (`d + GRID_Z`) and racks onto his face over the first 60% of the push (smoothstep), at aperture 60.
- **P05 round 3 (matt: squares too small; fade the grid itself at the top and bottom; the gradient over him was wrong):**
  - **Front gradient:** removed. He's clean in front of the grid.
  - **Grid cells:** 220 px with 2.5 px lines (were 60 / 1.5), so only a few big squares show.
  - **Grid fade:** a band mask (layer px y 880-1280, vertical-only feather 520) fades the grid at the top and bottom of frame, centred on his head. The layer is at 230%, so the camera only sees about y 350-1570 of it, and the first, wider band never faded within view.
- **P05 round 4 (matt: shifting depth of field round his face, halation bleeding in the lower quadrants, darker, the LCD look on it so it stands out):**
  - **Depth of field:** `cam_push` aperture 130, so only his face holds focus. The focus still racks from the grid onto him.
  - **`halation low`:** an adjustment layer with a warm Glow (Screen, A & B orange to red-orange; threshold 22, radius 140, intensity 2.2), masked to the lower half (layer px y 1150-2050, vertical feather 600). It bleeds up through his shirt, and his face stays neutral.
  - **Darker:** the background ramp is 0.17 → 0.06 (was 0.24 → 0.11), and the `look` exposure is -0.3.
  - **LCD on P05:** `lcd` (the full-frame subpixel mask, Multiply 100%) plus `lcd drive` (Glow: threshold 60, radius 5, intensity 0.6) in P05 itself, on top of the main comp's grid, so the display look reads on the dark frame.

## P06 `P06 corroboration` (main comp 30.43 to 36.68 s)

**Directive (matt):** get the other people who corroborate the story, and make canted-angle shots of them, the same kind of shot as P04.
- **Source:** Bellingcat's own evidence images from "Cartel King Kinahan's Google Reviews Expose Travel Partners" (6 Apr 2024), saved in `clippings/bellingcat/`:
  - `thetford_compare`: Kinahan Sr's Thetford Estate review photo next to a YouTube video of the same house (the geolocation).
  - `lilac_zoom`: the man in the lilac shirt in his photo, whom Bellingcat identify as Quentin Richard Reynolds.
  - `reynolds_sidebyside`: Bellingcat's facial comparison of public photos of Reynolds.
  - `mtk_lawsuit`: the US court document line "Quentin Richard Reynolds, MTK Global's Head of Global Operations".
  - **Left out:** the FaceCheck results screenshot, because it shows search results for other, unrelated people.
- **Build:** `p06_people.py` (made from `p04_reviews.py`).
  - **The wall:** the four images as a 3D wall on white.
  - **The push:** a canted push from 3200 in to 1250, rolling -16° → -6° over 2 s.
  - **Close-ups:** seven angled depth-of-field close-ups with rack focus and varied drift: his Thetford photo, the YouTube house, the lilac-shirt man, the three comparison faces, then the court-document line (tightened to 560 source px so the name reads).
- **Film pass:** `film_fx.py` includes P06 (7 burns, 65 in all).
- **Length:** the main comp is now 36.68 s.
- **Wording:** the identification is Bellingcat's ("appears to"). On screen, keep it attributed to them.

## P07 `P07 fight` (main comp 36.67 to 44.47 s)

**Directive (matt):** cut up Tyson Fury v Deontay Wilder, with different camera angles, the OLED look and halation.
- **Footage:** TNT Fight Sports, "The FULL Tyson Fury v Deontay Wilder Trilogy In 23 Minutes" (youtube `8mCRT-T3oDg`). `pullFootage.py scan` (a 144p copy, 7 MB) and the commentary track found the knockdowns. Then `pull` took only four 8-10 s ranges in HD into `source/clips/` (25 MB). The footage is local only, gitignored.
- **Shots:** eight, each its own time-offset layer of a clip and its own canted camera (`p07_fight.py`):
  1. Fury flat on the canvas (fight 1, round 12)
  2. the count
  3. Fury rising
  4. back up, facing Wilder
  5. Wilder down with Fury over him
  6. Fury's arms up
  7. the fight 3 clinch
  8. Wilder down at the finish
- **Fitting 16:9 into 9:16:** the footage layers are scaled 1.6×, and each shot frames about 480 source px wide, about as wide as a 9:16 window on 16:9 allows. Action points are clamped to source y 430-650, and the tilts are kept mild (yaw ≤ 13°, pitch ≤ 7°, roll ≤ 7°). At full width with steeper angles, the cameras saw past the footage's top and bottom.
- **Camera moves:** each shot pushes in 10%, drifts its own way, and racks focus in from the cut.
- **Look:** `halation low`, then `lcd` and `lcd drive` as in P05, then P01's `look` (base 0) with a flash on every cut. `film_fx.py` includes P07, so its seven cuts get burns and exposure ramps.
- **Length:** the main comp is 44.47 s.
- **P07 depth of field (matt: "it needs that depth of field, not just a canted angled camera"):**
  - **Cause:** on a flat footage plane, mild angles and aperture 50 left everything in focus.
  - **Fix:** the cameras now yaw 21-25° (safe sideways, since the footage is 3072 px wide at 1.6×) with pitch ≤ 3°, and the aperture is 260. Each shot is sharp on the action and falls into blur across the frame.
- **FilmMatch on the fight footage (matt):** the FilmMatch plug-in (`org.listeningkit.filmmatch`, rebuilt as `filmmatch.wasm` in the "FilmMatch plugin integration" session, in Effects & Presets → Film Emulation) is applied to every fight layer `f01`-`f08`.
  - **Settings:** Rec.709 in, Kodak Portra 400 negative, Kodak Vision3 2383 print, its own halation, and grain and MTF set to 16 mm to sit with the 16 mm burns.
  - **Result:** deeper blacks, a richer blue canvas, warmer skin and film grain.
  - **Caveat:** its stock looks are the rebuild's approximations. The original plug-in's LUTs are encrypted and weren't cracked.

### FilmMatch over the whole film (matt, 2026-11-30)
- The Ezra Cohen grain layer ("film grain", Hard Light 70%) is gone from the main comp. In its place `tools/film_fx.py`
  puts one **FilmMatch** adjustment layer over every precomp (Portra 400 -> 2383, 16 mm grain and MTF), under the
  halation and OLED layers, so P01-P07 all get the same film look and FilmMatch's grain is the only grain.
- P07 no longer has FilmMatch on each fight clip (it would have doubled up).

### Transitions on every cut, MTK logo on the fight (matt, 2026-11-30)
- `tools/film_fx.py` now puts a 16mm Color Dodge transition on **every** precomp cut (6: 9.23, 14.7, 20.73, 26.43,
  30.43, 36.67 s), alternating Transition1 / Transition2. The cut times are read from the main comp, so they follow any
  retiming.
- P07: the **MTK Global logo**, 2D and centred (760 px wide), above the fight footage and under the halation and LCD.
  `tools/mtk_logo.py` makes `media/mtk_global.png` from `clippings/mtk/mtk_global_src.jpg` (gold on white, the largest
  clean copy that downloads) with colour-to-alpha and a x3 upscale.

### MTK logo white, three MTK shots under it (matt, 2026-11-30)
- The MTK logo is now **white** (a Tint effect mapping both ends to white, so the alpha stays).
- Under it, three MTK-related press photos layered round the centre, each angled its own way (-8°, 6°, -3°), **no
  shadow**, duotoned with Tint (deep navy -> mid blue, dark enough that the white logo reads): Fury and Daniel Kinahan's
  selfie, the two of them in Dubai, Daniel Kinahan in the hoodie. Crops are in `clippings/mtk/mtk_photo1-3.jpg` (kept
  local, like the other clippings); `MTK_PHOTOS`, `PHOTO_W` and `DUO` in `p07_fight.py` set them.

### Red MTK shots popping in, burning hole from the logo (matt, 2026-11-30)
- The MTK shots are a **red** duotone now (Tint: near-black -> red), and there are **eight** (`clippings/mtk/mtk_photo1-8`,
  cropped from press photos of Fury and Daniel Kinahan). They **pop in one at a time through all of P07** (from 0.3 s,
  one every 0.75 s, a 0.12 s overshoot pop), scattered and angled round the logo, no shadow.
- **Burning hole:** from 1.0 s a hole opens out from the MTK logo and passes the corners by 7.0 s (an ellipse mask whose
  expansion is driven by an expression, `R = 1250 * u^1.5`). It's three layers under the shots: `burn rim` (orange,
  70 px bigger, feathered, so it reads as the burning edge), `burn hole` (black), both with Turbulent Displace for a
  ragged, flickering edge; `MTK logo bg`, the logo big in red on the black, masked to the hole. `burn lens` is a Bulge
  adjustment whose radius follows the hole (`R*1.35+60`), the lens distortion pushing the fight outwards round it.
  The white MTK logo stays on top. `HOLE`, `LENS_H`, `POP_T0` / `POP_GAP`, `MTK_PHOTOS` and `DUO` in `p07_fight.py`.

### Solid logo, no overshoot, a camera cutting round the MTK shots (matt, 2026-11-30)
- The MTK logo was see-through (colour-to-alpha left the pale gold at 30-60% alpha). `tools/mtk_logo.py` now ramps the
  alpha so anything clearly logo is fully opaque; `p07_fight.py` reloads the PNG.
- The shots come in straight, with no pop or overshoot.
- The MTK overlay is its own precomp, **"P07 MTK"**, sitting over the fight in P07 with **its own camera**: the eight
  shots are 3D at different depths (`PHOTO_Z`), and the camera cuts to a canted depth-of-field close-up of each one as
  it appears (P04 style: `A_CU` angles, drift, rack focus, aperture `CU_AP`, the shot filling `CU_FILL` of the frame).
  The burning hole and the white logo are 2D in the precomp, so they hold still through the cuts. The `burn lens`
  Bulge stays in P07 over the footage, under the precomp.

### Prism meld between the MTK shots and the fight (matt, 2026-11-30)
- "P07 MTK" sits over the fight in **Hard Light** (`MELD_MODE`), so the fight comes through the shots.
- **`prism meld`**, an adjustment over both in P07: **Craft Displacer** (a flowing warp, 120 px at scale 5, with a 70
  RGB split on it, evolving over time) so the same warp crosses the edges and pulls each into the other, then **Craft
  Chromatic** (radial prism split, amount 50) growing toward the frame edges. `PRISM` in `p07_fight.py`.
- Both are .wasm plug-ins, like FilmMatch: `effectcraft-cli render-frame` skips plug-ins, so frames are checked with a
  `run` that loads them (`effect.plugins.load`) and renders through the render queue. The app loads them itself.
- The white MTK logo is kept sharp: it moved out of "P07 MTK" into P07, above `prism meld` (still under the halation and
  LCD), so the warp and RGB split don't touch it.

## P08 "family tree" (matt, 2026-11-30)
`p08_tree.py`, 5 s after P07 (44.47-49.47 s). Christy Kinahan Sr at the top, his sons Daniel and Christopher Jr under
him (the two sons every source names; a fourth person can be added to `PEOPLE`).
- **Cards:** a precomp per person (`P08 card christy / daniel / christy_jr`, 440x520): grey -> darker grey gradient,
  P05's grid fading at its top and bottom, the bust in black and white (Black & White + Levels) fading out at the chest.
  Busts: P05's `bust_christy.png`; `bust_daniel.png` and `bust_christy_jr.png` from `tools/cutout_sons.py` (rembg
  isnet-general-use, run with `uv run --with "rembg[cpu]"`), from the MTK hoodie press photo and the US State
  Department reward page photo (`clippings/sons/`).
- **Tree:** the cards 3D in P08, each with a **square** 6 px white border (a white solid behind it), joined by 6 px white
  lines (dad down to a bar at y 960, the bar down to each son). Behind: the same gradient and grid, further back.
- **Open:** the white MTK logo carries over from P07 and fades out (0-0.5 s); the tree comes in with **Block Dissolve**
  (fine soft blocks, not an opacity fade): dad 0.45 s, lines 0.85 s, sons 1.15 / 1.27 s.
- **Camera:** canted **15 degrees**, pushing in on the tree's centre (2500 -> 1600, ease-out, roll -4 -> 0), DOF.
- P05's halation low, LCD and look (-0.15); the main comp's FilmMatch, halation and OLED; `film_fx.py` adds the 16mm
  transition on the P07 -> P08 cut.

## P09 "daniel" and P10 "christy jr" (matt, 2026-11-30)
`p09_p10_sons.py`, B-roll on each son to cut between after the family tree: P09 49.47-55.77 s, P10 55.77-62.07 s
(6.3 s each, whole-frame shot lengths so they butt up).
- **Articles** (real screenshots, `tools/shot_articles.py`: headless Chrome at 1080x1500 @2x, cookie banners hidden with
  CSS, nothing accepted; `clippings/articles/`): Olive Press 2010 "'Godfather' arrested in huge Spain raid" (both sons
  arrested at his home), Olive Press 2026 "From Marbella mansions to a Dublin cell", InSpain News "Daniel Kinahan arrest
  puts Spain crime links back in focus", Irish Times "Cartel leader Daniel Kinahan arrested in Dubai", The National on
  the Dubai arrest, Bellingcat "Welcome to Dubai: Kinahan Cartel's Visas Revealed" (Christopher Jr's new visa), Irish
  Times "The Kinahans in Dubai: is their empire beginning to crumble?" and "In pursuit of the Kinahans: to Dubai's Palm
  Jumeirah". (The Spanish Eye and ICIJ block headless Chrome, so they aren't used.)
- **Recipe (P04's):** the articles as a 3D wall on white paper at different depths; a canted push from far away rolling
  on Z onto the main headline (1.2 s, exponential ease-out); then 9 depth-of-field close-ups, 17 frames each, on the
  headline words, the lines naming them and their faces in the article photos, each with its own canted angle, drift and
  rack focus. P01's look flashing on each cut; `film_fx.py` adds the burns (now on P09 / P10 too) and the 16mm
  transitions on every scene cut (its scene match is now `P\d\d`, so P10 counts).
