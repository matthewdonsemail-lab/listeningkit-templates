# neon-irl

**Neon, IRL icebreaker on the street: "Kylie Jenner?"**, a 41.5 s 9:16 vertical from a 43 s 1920×1080 60 fps clip
([x.com/GambleStorage](https://x.com/GambleStorage/status/2105056525114921098)). The first **IRL** clip in the house
style. One handheld camera, no webcam overlay, and four people walking in and out of shot. Instead of cutting
between fixed shots, the frame follows whoever is talking and **whip-pans between faces** when the speaker changes.

Built end to end by the scripts with no hand edits. The source, `.ecproj` and render stay local; the transcript,
the face plan and the build records are committed.

## Who's who (found by the scripts, checked by eye)

| Voice (AssemblyAI) | Person | Tracks joined | How it was decided |
| --- | --- | --- | --- |
| A | the woman (pink) | 1, 33, 54, 66 | speaker map: lip movement while A talks (z up to 2.0) |
| B | Neon (bleached hair, glasses) | 2, 35, 58, 63 | speaker map: lip movement while B talks (z ≈ 1.0) |
| C | off camera (the cameraman: "Who just got out of that car?…") | none | no face moves with C, so the shot holds |
| D | the bodyguard ("That's crazy") | 3, 7, 8, 53, 60, 68 | speaker map: z 2.4 |
| (none) | curly-haired guy, 39-40 s | 61 | kept separate from Neon (identity similarity < 0.90) |

ByteTrack split the four people into 15 tracks, because each time the camera swings away the person comes back
with a new id. The identity step joined them using CLIP face embeddings, never merging two tracks that are on
screen at the same time.

## The edit

- **Intro**: the same opener as the GTA clips, done right for IRL. The Motion Tile is on the clip layer itself,
  so the wall is made of **whole, uncropped street frames**. The tile size expo-zooms 15 % → 100 % in 0.5 s about her
  eyes, and the layer pushes from full height (178 %) into the close-up (220 %) by 0.97 s, holding her eyes on the
  eyeline the whole way. The adjustment layer `intro_flash` keeps only the exposure +4 → 0. The flickering
  vignette and the intro whoosh and flash come with it.
- One layer of the clip at 220 %. Its position is a per-frame path that puts the framed person's eyes on
  (540, 680), smoothed over 0.4 s while they walk and clamped so the frame never leaves the picture.
- **16 whip pans** (0.2 s, expo in-out, layer motion blur at a 360° shutter, a whoosh on each), at
  1.67, 7.53, 13.17, 15.03, 16.20, 18.47, 21.27, 22.23, 26.87, 27.90, 30.23, 31.63, 35.20, 35.93, 38.53 and 39.27 s.
- Framing rules:
  - the person speaking now;
  - an off-camera voice holds the shot;
  - if the speaker has been out of shot for 0.3 s, frame the biggest visible face, or the centre of the camera's
    view if no one is in shot;
  - targets that last under 0.7 s are absorbed into the one around them, so there are no double whips.
- 102 caption words from the cut's own dialogue, in the **lower third** (y 1380), because handheld street faces sit
  high in the frame.
- Unsharp, and the exposure ramp-out loop ending, both from the template.

## Files

| File | What it is | Made by |
| --- | --- | --- |
| `neon.mp4` (local) | source, 1920×1080, 60 fps, 43.1 s | `yt-dlp --no-update "https://x.com/GambleStorage/status/2105056525114921098"` |
| `assembly_neon.json` | transcript with speakers A-D | `scripts/transcribe.py` |
| `neon.faces.tracks.json` | every head per frame (30 Hz) + lip gap (cache) | `scripts/irl_faces.py` |
| `neon.faces.json` | speaker map, per-line decision, per-frame framing target | `scripts/irl_faces.py` |
| `neon-irl.ecproj` (local) | the EffectCraft project | `scripts/irl_build.py` |
| `neon-irl.build.json`, `neon-irl.captions.json` | whip times; caption words | `irl_build.py`, `resync_captions.py` |
| `../renders/neon-irl.mp4` (local) | the render | `scripts/render_chunks.py` |

## Rebuilding

From `video/streamerVertical/`:

```bash
P=../../projects/neon-irl
(cd $P && yt-dlp --no-update -o "neon.%(ext)s" "https://x.com/GambleStorage/status/2105056525114921098")
python scripts/transcribe.py $P/neon.mp4
# heads, lip gap, identities, speaker map, framing plan (~6 min first run, ~1 min from the cache)
(cd $P && uv run --no-project --python 3.11 --with ultralytics --with lap --with opencv-python --with numpy \
   --with transformers --with mediapipe==0.10.14 python ../../video/streamerVertical/scripts/irl_faces.py neon.mp4 assembly_neon.json)
uv run --no-project --with pillow python scripts/irl_build.py clips/neon-irl.json
python validate.py $P/neon-irl.ecproj --render "$TMPDIR/frames"
python scripts/render_chunks.py $P/neon-irl.ecproj ../../projects/renders/neon-irl.mp4
python validate.py $P/neon-irl.ecproj --video ../../projects/renders/neon-irl.mp4
```

## What went wrong on the way

- **Pixel-difference mouth energy was too weak** (z under 1) and swapped Neon and the bodyguard. Replaced by the
  MediaPipe lip gap, which needs Python 3.11 (`--python 3.11`; no MediaPipe wheels for 3.14).
- **One person, many tracks.** Without the identity join, the speaker map can't carry over a camera swing.
  CLIP embeddings with a "never on screen together" rule fixed it. At 0.86 it also folded the curly-haired guy into
  Neon; 0.90 keeps them apart.
- **Empty frames when the speaker left the shot** (holding their last position while the camera moved on), fixed
  by the 0.3 s fallback.
- **Captions over faces.** Moved to the lower third for IRL.
- **numpy float32 in JSON** crashed the first save after a 3-minute track; tracking is now cached first.
