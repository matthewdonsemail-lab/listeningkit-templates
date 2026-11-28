# The scripts: what each one does and how

The pipeline, in run order. Every script is headless (no EffectCraft GUI) and prints what it did. Long ones are
resumable.

| # | Script | In → out | Time |
| --- | --- | --- | --- |
| 1 | `yt-dlp` (no script) | LSF clip URL → `CLIP.mp4` | seconds |
| 2 | [`scripts/transcribe.py`](transcribe.py) | `CLIP.mp4` → `assembly_CLIP.json` (words + speakers) | ~30 s |
| 3 | [`../../findPerson/findPerson.py`](../../findPerson/README.md) | `CLIP.mp4` → his eye point | ~2 min |
| 4 | [`scripts/edl.py`](edl.py) | transcript + audio → `edl.json` (beats, J-cuts) | seconds |
| 5 | [`build.py`](../build.py) | clip config → `.ecproj` in the full style | ~2.5 min |
| 6 | [`resync_captions.py`](../resync_captions.py) | `.ecproj` → captions re-timed to the cut (run by `build.py`) | ~40 s |
| 7 | [`validate.py`](../validate.py) | `.ecproj` (+ frames, + video) → pass/fail per rule | ~1 min |
| 8 | [`scripts/upscale.py`](upscale.py) | clip → Real-ESRGAN close-ups / full-frame 2x (optional) | 1 s-2 h |
| 9 | [`scripts/render_chunks.py`](render_chunks.py) | `.ecproj` → final `.mp4` | ~20 s per output second |
| IRL | [`scripts/irl_faces.py`](irl_faces.py) | clip + transcript → who's who, who talks when, framing per frame | ~6 min (1 cached) |
| IRL | [`scripts/irl_build.py`](irl_build.py) | faces plan → `.ecproj` with whip pans between faces | ~1 min |

Streamer clips (webcam overlay, fixed eye point) use steps 1-9. **IRL clips** (one handheld camera, people moving)
replace steps 3-5 with `irl_faces.py` + `irl_build.py`; see the IRL section at the end.

## 2. `transcribe.py`: words and who said them

AssemblyAI over plain HTTPS (stdlib `urllib`, no SDK). The key comes from `$ASSEMBLYAI_API_KEY` or
`~/.buzz/.secrets/assemblyai.key` and is never printed.

1. ffmpeg pulls the audio as 16 kHz mono WAV, which keeps the upload small.
2. `POST /v2/upload`, then `POST /v2/transcript` with `speaker_labels`, `format_text` and `punctuate`.
3. It polls every 3 s until the status is `completed`, then saves the whole response. The parts we use:
   `words[]` (`text`, `start`/`end` in ms of the source, `speaker`) and `utterances[]` (speaker turns).

This transcript only places the shots and the first-pass captions. The final captions come from step 6.

## 3. `findPerson.py`: where his eyes are

See its own README. In short: YOLO11 finds every person (including GTA characters), CLIP scores "real webcam
person" against "3D game character", and the spot that holds a person in the most frames is the facecam. We
take **one fixed eye point per clip** (`--task pose --pick left`), never a per-frame track. That point goes in
the clip config as `"eyes": [x, y]`. Every face framing puts the eyes at y = 680, just under the 33.33 % eyeline
guide.

## 4. `edl.py`: the cut plan

Follows matt's awesome-video-editing guides (`filmcraft/examples/pacing`, `jcut`, `audio`).

1. **Loudness envelope**: RMS of the source audio in 10 ms frames, in dBFS (16 kHz mono PCM, cached).
2. **Beats**: kept words split at sentence ends with a ≥ 0.10 s gap, at any gap ≥ 0.25 s, and at range
   boundaries. A beat under 1.0 s merges into the next if the gap is under 0.5 s.
3. **Edges**: each in/out snaps to the quiet instant (≥ 12 dB under that beat's median speech) nearest its
   first/last word, then 0.04 s further out. Neighbouring beats never replay source.
4. **J-cuts**: measure the outgoing line's tail (after it last comes within 6 dB of its speech level). The next
   beat starts over that tail: 3 frames at the cold open, up to 6 in the body, capped by the tail and 1/3 of the
   beat. The outgoing layer stays on top, so the picture cuts late while the next voice already leads.

For gameplay clips, keep the action around each line by hand (the `ranges` in the clip config). The plan is
speech-only and would drop the payoffs.

## 5. `build.py`: the edit

It **clones** every style layer from the finished template project (`projects/nickeh30-gta6-v2.ecproj`), so the
look can't drift from the original. It never rebuilds effects from numbers. Everything runs through
`effectcraft-cli run --project P --save`, because the GUI crashes under bursts of edits.

1. **Template layers** are found by role: a face beat (its scale expression says "Slow push"), a game beat (scale
   266.67), the split top and bottom (300 / 133.33), a caption, the L and R swishes, a split punch-in, both box kinds
   with their borders, an upscaled close-up, and each SFX kind. The SFX offsets are measured relative to their
   events on the template (e.g. the whoosh peak sits on the cut).
2. **Beats**: each kept range splits at sentence ends (≥ 1 s apart, no time removed inside a range). Shot per beat:
   - `game` if the beat has a game-world word;
   - `face` if it has `!`/`?` or an emphatic word;
   - otherwise `split`.

   Never the same shot twice in a row (rotate split → face → game). Beat 0 is always the intro.
3. **Beat layers**: duplicate the template beat, then `layer.replaceSource` to the new clip.
   - Start = comp time minus source time. In/out are set as in, out, in, out (a single out before in is
     silently clamped).
   - Face beats get one slow push, alternating in (700→790) and out (790→700). Their position expression holds
     the eye point at (540, 680).
   - Split tops keep the template's anchor method: anchor = (webcam centre x, eye y), position = (540, 680).
4. **Intro**: the template's intro precomp gets the new source and beat 0's span. Its eye-point expression is
   rewritten with the new eyes.
5. **Captions** (first pass): one duplicated caption per word.
   - The font size fits the 10-90 % guides: measured with the real SFC Signsmith font in PIL, capped at 260.
   - Stroke is about 21 % of size; the anchor is `[0.078·size, -0.39·size]`.
   - In/out markers drive the overshoot.
   - Each word leaves 0.12 s after it's spoken, or when the next word starts.
6. **Swish** per cut (0.15 s, centred on the cut, alternating L/R) and a **split punch-in** per split beat.
7. **Boxes**: face beats get the same-moment gameplay box (bottom, 900 px); game beats get the face box
   (bottom-left, 440 px). The template's rounded masks are kept untouched; never `layer.mask.shape rect`.
8. **Close-up upscale** (if `upscaleCloseups`): see step 8.
9. **SFX**: a whoosh per cut, a zoom whoosh per split, slide-up + pop + slide-down per box, each at its measured
   offset.
10. **Loop ending**: comp duration = the end of the last range. `exposure_out_loop` ramps
    `4·2^(10(u−1))` over the last 0.6 s, to +4 on the last frame, which is the intro's first value, so it loops.
    The riser ends on the last frame.
11. **Cleanup and stack**: delete every template layer that wasn't kept, then order top → bottom: captions,
    unsharp, exposure, swishes, punch-ins, boxes, borders, upscaled close-ups, beats, intro.
12. Runs `resync_captions.py`.

## 6. `resync_captions.py`: captions from the cut's own dialogue

Why: the full clip's transcript splits repeated words differently and counts game sounds ("Boom!") as words. On
the first preview that put captions up to 0.3 s off and showed words he never said in the cut.

1. Copy the project, mute every `sfx_` layer, render comp 1's audio to WAV. That's exactly what the viewer hears,
   minus the effects.
2. `log transcribe file WAV --json` (AssemblyAI).
3. One caption per spoken word, at its time in the cut:
   - it leaves 0.12 s after the word ends, at the next word, or after at most 1.2 s (ASR stretches shouts over
     game noise);
   - it stays up at least 2 frames.

   Caption layers are added or removed so the count matches. Size, stroke, anchor, timing and markers are rewritten.
4. Writes `<project>.captions.json`. The validator checks it exists.

Re-run it after ANY change to the cut.

## 7. `validate.py`: does it follow the rules

It reads the saved `.ecproj` (no GUI) and checks 20 rules (see the style README). `--render DIR` renders one frame
per second and fails if the face band (28-50 % of the height) or the bottom half is pure black. Limited-range
video: black reads 16, not 0. `--video FILE` measures the delivered loudness (−16…−13 LUFS) and true peak
(≤ −1 dBFS). Exit 0 = everything passes.

## 8. `upscale.py`: AI upscaling with Real-ESRGAN

The stream's webcam is small (about 224×312 px of a 1280×720 frame). Blown up to a 1080-wide close-up it turns to
mush. Real-ESRGAN redraws detail instead of stretching pixels.

- **Engine**: `realesrgan-ncnn-vulkan` with the `realesrgan-x4plus` model, in `%LOCALAPPDATA%/listeningkit/realesrgan/`
  ([xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) releases, the Windows zip). It runs on Vulkan, so
  any GPU works, including the AMD 780M iGPU here.
- **Always 4x.** `-s 2` with this model scrambles tiles (it cost a 25-minute run). For 2x, run 4x and then
  Lanczos-downscale.
- **`crop` mode** (close-ups): ffmpeg pulls the exact frames (`select=between(n,a,b)`) cropped to the webcam rect,
  upscales them 4x and encodes at CRF 14. In EffectCraft the result goes above its beat with the same push
  expression at scale/4, anchored on the eyes ×4. A 1 s close-up takes about 20 s.
- **`full` mode** (whole frames, as on the GTA edit): only the frames the cut uses are upscaled. Every other frame
  is Lanczos-scaled 2x, so the output has the same frame count and timing as the source and drops in with
  `file.replaceWithPrecomp`, no re-cut. It works in batches of 60 frames, and `done.json` makes it resumable (the GTA
  run survived a machine restart this way). About 7 s per 1280×720 frame on the 780M; the GTA clip took ~112 min for
  1,201 frames.
- **Tested**: crop 224×312 → 896×1248, 31 frames in 19 s; full 1280×720 → 2560×1440, frame count kept, 16 frames
  upscaled, no tile errors, visibly sharper than Lanczos.

## 9. `render_chunks.py`: the final render

A one-shot full-res render of the GTA comp (deep glows plus 2560×1440 footage) built up memory until it died
("memory allocation of … failed", the mp4 had no moov atom).

1. Render 4 s chunks (`--start/--end`, h264 at 16 Mbit, audio off), each in its own process: memory is freed
   between chunks, a failure is retried 3 times, and a rerun skips finished chunks.
2. Render the comp audio once as WAV. Chunked audio would click at every join.
3. Join with ffmpeg's concat demuxer (stream copy, no re-encode) and mux the WAV as AAC 256k through
   `volume=<gain>dB,alimiter=limit=0.79:level=disabled`. Peaks stay under −1 dBFS after AAC; `--gain` lifts quiet
   clips into −16…−13 LUFS.

Then `validate.py --video`.

## IRL clips: `irl_faces.py` + `irl_build.py`

Street/IRL footage has no webcam spot: one handheld camera, several people walking in and out. So there are no
fixed shots to cut between. The frame **follows whoever is talking** and **whip-pans between faces** when the
speaker changes. Example: [`projects/neon-irl`](../../../projects/neon-irl/README.md).

### `irl_faces.py`: who's who, who talks when, where to point

Run it with Python 3.11 (MediaPipe has no 3.14 wheels):
`uv run --no-project --python 3.11 --with ultralytics --with lap --with opencv-python --with numpy --with transformers --with mediapipe==0.10.14`.

1. **Heads**: YOLO11-pose + ByteTrack on every 2nd frame (30 Hz). A head is the square around the face keypoints
   (nose, eyes, ears). Both eyes must be visible, because a face turned away can't be read. The eye point is the
   midpoint of the eyes. Cached to `<clip>.faces.tracks.json` (tracking is the slow part).
2. **Lip gap** (MediaPipe FaceMesh): inner-lip gap (landmarks 13-14) over face height (10-152) for every head.
   Speaking = the gap flickering, so `talk` = its standard deviation over a rolling 0.5 s. (The older OpenCV pixel
   difference of the mouth band against the eye band is still computed, but it was too weak to decide; z under 1.)
3. **Identities**: ByteTrack gives a new id whenever someone leaves and re-enters. CLIP image embeddings of up to
   8 head crops per track are averaged. Groups merge greedily when cosine ≥ 0.90 **and they are never on screen
   together** (one person can't be two tracks at once). The person id is the group's longest track.
4. **Speakers → people**: per AssemblyAI utterance, each visible person's mean `talk` is z-scored against their
   own clip-wide level. Votes are z × duration, summed per (speaker, person). Greedy: one person per speaker,
   needing a total of at least 1.0. A voice that never matches a face (the cameraman) stays unmapped.
5. **Per-line decision**:
   - the mapped person, if they're in shot;
   - otherwise someone whose mouth is clearly moving (z ≥ 1);
   - otherwise **hold** the current shot (off-camera voice, or the speaker out of shot).
6. **Per-frame target** (30 Hz):
   - the current line's person; silences stay on the last speaker;
   - out of shot for over 0.3 s: the biggest visible face, or the camera's centre if no one is in shot;
   - targets shorter than 0.7 s are absorbed into the one around them (no double whips);
   - eyes are smoothed with a 0.4 s centred average within each target.

   Writes `<clip>.faces.json`.

### `irl_build.py`: the edit

- Clones captions, unsharp, the exposure loop ending, the whoosh and the riser from the template; deletes the rest.
- **Intro** (same as every clip): Motion Tile goes **on the clip layer**, so it tiles the full uncropped frame,
  never the cropped close-up (an adjustment layer above would tile what's already cropped: wrong). The tile size goes
  15 % → 100 % expo in 0.5 s. The tile centre is driven so the zoom is about the first speaker's eyes,
  `P + (C − P)·z`, which is exactly the frame centre at 100 %, so the effect is an identity for the rest of the clip.
  The layer scale pushes from full height (1920/1080) into `scale` over the intro (0.97 s). The position keeps the
  path's eye point at the current scale, clamped to the picture. Tile size, not a 700 % canvas: same look,
  without a 1.6 GB frame buffer. The `intro_flash` adjustment keeps only exposure +4 → 0; the vignette and the intro
  whoosh and flash come along.
- One layer of the clip at `scale` (2.2 = a close-up on one face; 16:9 needs ≥ 1.78 to fill 9:16). Its position
  is **one expression with two arrays** (X, Y per comp frame), interpolated between frames so motion blur sees a
  continuous path.
- Per frame, the target eyes go to (540, 680), clamped to the picture edges, so the frame never goes black.
- **Whip pan** at each target change: hold, then 0.2 s expo in-out to the new face. The middle of the move is
  very fast, and layer motion blur (360° shutter) turns it into a real whip smear. Changes that move the frame
  under 60 px aren't whips. A whoosh goes on each whip, its peak at the middle (offset measured on the template).
- Captions go in the **lower third** (`captionY`, default 1380), because handheld faces sit high. They're rebuilt
  from the cut's own dialogue by `resync_captions.py`.
