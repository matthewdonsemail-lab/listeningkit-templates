# Netflix-trailer rebuild (@_ganimate_, 44.4 s, 1080x1080)

matt asked on X for "a prompt so I can rebuild this exact video and then add it as a framework into my repository
... how we do the transitions with the text appear and then i like the exposure". The video:
[@_ganimate_, "POV: You're launch video looks like a Netflix Trailer"](https://x.com/_ganimate_/status/2126774415220429065)
(a launch film for wiive.it). This folder is the measured breakdown and the EffectCraft rebuild; the reusable builder
is [`video/netflixTrailer`](../../video/netflixTrailer/README.md), the technique write-up is
[`skills/netflix-trailer-style`](../../skills/netflix-trailer-style/README.md).

![rebuild](../../skills/_showcase/netflix_trailer.gif)

The footage in the rebuild is **placeholders** (matt's own stills from the Log films, labelled `PLACEHOLDER <what the
original showed>` in the bottom-left corner): the point is the timing, the type, the transitions, the exposure and the
grade. The audio is the source's own VO + music, laid in as `ref_audio` for timing only (kept local).

## Measured style (the short version)

- **Type**: one word per spoken word, ~72 px Satoshi Medium, cream, centred. The first word of a line **blooms in**
  (blurred + glowing, sharp after 7 frames = 0.233 s); the rest hard-cut in. Emphasis word in Bold. Opener and URL
  type on (50 and 12 characters/s). Words leave first-in-first-out, 0-2 frames before the cut.
- **Transitions**: 76 hard cuts; 10 cream **flash frames** (1-2 frames, `#F2EEDF` B&W / `#E5DAB8` colour) = 15 frames,
  all reproduced at 0-frame offset; one horizontal smear; one frame-in-frame with corner marks; one 300 px big-type scroll.
- **Exposure**: a ramp into every flash (+1.0 to +1.8 stops over 0.1-0.33 s; source luma x1.6 to x4), a slow +1.3 stop
  ramp under the logo (41.0-43.47 s, luma 32 -> 92), then a cut and a 0.13 s afterglow.
- **Grade**: B&W with cream highlights and heavy grain to 5.8 s, then muted teal/cream colour.

Full table with every number: [`video/netflixTrailer/README.md`](../../video/netflixTrailer/README.md#the-style-with-the-numbers).

## Shot list (source timings, reproduced 1:1 in `trailer.json`)

VO words come from AssemblyAI (`analysis/assembly_source.json`); cuts and flashes from `analysis/measure.json`.

| time (s) | grade | shot (original content) | text on screen | move / flash / ramp |
|---|---|---|---|---|
| 0.000–0.833 | B&W | card (bw) | Connection | flash 1f @ 0.800, ramp 0.633–0.8 +1.6st |
| 0.833–1.067 | B&W | rocket on the pad at night |  | push 1.0→1.04, flash 2f @ 1.000, ramp 0.9–1.0 +1.3st |
| 1.067–1.300 | B&W | lift-off, smoke column | Never been | push 1.05→1.0 |
| 1.300–1.500 | B&W | launch cloud blows out |  | push 1.0→1.06, ramp 1.3–1.5 +1.0st |
| 1.500–3.000 | B&W | Earth from orbit (pushes in) | Never been Faster | push 1.0→1.45 ease-in, flash 1f @ 2.967, ramp 2.733–2.967 +1.0st |
| 3.000–3.233 | B&W | light streak smear |  | horizontal smear, flash 2f @ 3.167 |
| 3.233–3.500 | B&W | man silhouetted at window |  | push 1.0→1.03 |
| 3.500–3.833 | B&W | hand writing on paper |  | push 1.0→1.05 |
| 3.833–4.333 | B&W | card (bw) | never never been | ramp 4.0–4.333 +1.8st |
| 4.333–4.633 | B&W | office desk from above |  | push 1.0→1.03, flash 2f @ 4.567 |
| 4.633–5.800 | B&W | office desk, framed with corner marks | further Apart | shrinks into a framed box + corner marks |
| 5.800–5.967 | film | newspaper: ON MOON |  |  |
| 5.967–6.133 | film | newspaper: SYSTEMS GO |  |  |
| 6.133–6.233 | film | newspaper: 3:56 am man steps on moon |  |  |
| 6.233–6.333 | film | newspaper: Apollo 11 |  |  |
| 6.333–6.500 | film | newspaper: Lunar Landing |  |  |
| 6.500–6.633 | film | vintage photo, two men |  |  |
| 6.633–7.333 | film | astronauts on the moon |  | push 1.0→1.04 |
| 7.333–9.000 | film | card (film) | wired the whole planet |  |
| 9.000–9.167 | film | newspaper: Internet of Things |  |  |
| 9.167–9.300 | film | newspaper: made me jittery |  |  |
| 9.300–9.467 | film | newspaper: HOW TO LOG ON |  |  |
| 9.467–9.567 | film | newspaper column |  |  |
| 9.567–9.667 | film | newspaper: internet may be a passing fad |  |  |
| 9.667–9.800 | film | newspaper: Columbus |  |  |
| 9.800–11.500 | film | card (film) | every pocket | flash 1f @ 11.467, ramp 11.133–11.467 +1.4st |
| 11.500–12.400 | film | card (film) — big type scroll | **There is nothing** (big scroll) | flash 2f @ 12.333 |
| 12.400–12.633 | film | machine close-up |  |  |
| 12.633–12.833 | film | gold disc / clock face |  |  |
| 12.833–13.733 | film | aerial city at night |  | push 1.0→1.05 |
| 13.733–14.567 | film | speaker on stage with mic | Every step | push 1.0→1.03 |
| 14.567–15.067 | film | card (film) | made us | flash 2f @ 15.000 |
| 15.067–15.833 | film | conference crowd outside the venue | faster |  |
| 15.833–16.733 | film | CEO walking on stage | Ever closer | push 1.0→1.03 |
| 16.733–16.967 | film | robot in a store aisle |  |  |
| 16.967–17.167 | film | robots in a lab |  |  |
| 17.167–17.333 | film | grid of screens |  |  |
| 17.333–17.567 | film | simulation figures on white |  |  |
| 17.567–17.800 | film | robots running | Nobody |  |
| 17.800–18.167 | film | robot race on a track | stopped | flash 1f @ 18.133 |
| 18.167–19.133 | film | card (film) | caring |  |
| 19.133–20.833 | film | man facing an evidence wall |  | push 1.0→1.06, flash 1f @ 20.800 |
| 20.833–21.333 | film | man sitting, hands clasped |  |  |
| 21.333–21.733 | film | papers on a bright desk |  |  |
| 21.733–21.967 | film | robots in a white lab |  |  |
| 21.967–22.133 | film | small toy robot |  |  |
| 22.133–22.333 | film | ground texture |  |  |
| 22.333–22.500 | film | green plane render | gave |  |
| 22.500–22.633 | film | landscape |  |  |
| 22.633–23.467 | film | office meeting | gave up on | push 1.0→1.03 |
| 23.467–24.133 | film | hands stacked, low angle | finally | push 1.0→1.04 |
| 24.133–24.900 | film | woman at a desk | happening. | push 1.0→1.03 |
| 24.900–25.667 | film | hands at sunset |  |  |
| 25.667–27.167 | film | motorbike POV, open road | knows they're free, | push 1.0→1.04 |
| 27.167–27.567 | film | feet in the surf | knows what |  |
| 27.567–27.833 | film | man on a beach | they |  |
| 27.833–28.667 | film | surfer | love. | push 1.0→1.03 |
| 28.667–31.000 | film | rocket launch watched by a crowd |  | push 1.0→1.06 |
| 31.000–31.900 | film | card (film) | beside you. |  |
| 31.900–32.667 | film | friends toasting at home |  |  |
| 32.667–32.900 | film | hourglass | no |  |
| 32.900–33.167 | film | clock face | time |  |
| 33.167–34.500 | film | skyline at sunset | has passed. | push 1.0→1.04 |
| 34.500–35.800 | film | freeway interchange from above |  | push 1.0→1.04 |
| 35.800–36.467 | film | card (film) | faster |  |
| 36.467–38.467 | film | friends' selfie, low angle |  | push 1.0→1.04 |
| 38.467–40.800 | film | card (film) | It's all possible. wiive |  |
| 40.800–43.467 | film | card (film) + foliage, fades up behind the logo | wiive.it request access at | ramp 41.0–43.467 +1.3st |
| 43.467–44.433 | film | card (film) |  | ramp 43.467–43.6 +1.5st |

## Files

| file | what it is | made by |
|---|---|---|
| `trailer.json` | the timeline: shots, text cards, flashes, ramps, style numbers | written by hand from the measurements |
| `analysis/measure.json` | per-frame luma, saturation, frame difference, cut and flash frames, audio onsets/beats | `video/netflixTrailer/analyze.py` |
| `analysis/text_track.json` | the bright type's bbox and brightness per frame | `video/netflixTrailer/text_track.py` |
| `analysis/assembly_source.json` | the VO transcript with word times | `video/streamerVertical/scripts/transcribe.py` |
| `netflix-trailer.build.json` | what the builder laid out (words with x/y/size, shots, flashes, ramps) | `build.py` |
| `netflix-trailer.ecproj` | the EffectCraft project (local, hooks keep it out of git) | `build.py` |
| `media/` | placeholder stills cut to 1350 px JPEG + the generated card backgrounds (local) | `build.py` |
| `source.mp4` | the reference video (local): `curl -L -o source.mp4 https://video.twimg.com/amplify_video/2126774266091933696/vid/avc1/1080x1080/1UcNJDT-JKmRI7yb.mp4` | |
| `projects/renders/netflix-trailer.mp4` | the rebuild render (local) | `render_chunks.py` |
| `projects/renders/netflix-trailer-side-by-side.mp4` | original \| rebuild, same timings, source audio (local) | ffmpeg hstack |

## Rebuild

```sh
cd projects/netflix-trailer && curl -L -o source.mp4 <url above> && cd ../..
uv run --no-project --with numpy --with librosa python video/netflixTrailer/analyze.py projects/netflix-trailer/source.mp4
uv run --no-project --with pillow --with numpy python video/netflixTrailer/build.py projects/netflix-trailer/trailer.json
uv run --no-project --with numpy python video/netflixTrailer/validate.py projects/netflix-trailer/netflix-trailer.ecproj
python video/streamerVertical/scripts/render_chunks.py projects/netflix-trailer/netflix-trailer.ecproj projects/renders/netflix-trailer.mp4
uv run --no-project --with numpy python video/netflixTrailer/validate.py projects/netflix-trailer/netflix-trailer.ecproj \
  --video projects/renders/netflix-trailer.mp4 --source projects/netflix-trailer/source.mp4
```

Last run: 0 failures; source and rebuild flash frames 15/15, mean offset 0.00 frames; build 10 s, render 2.1 min.

## What went wrong (and the fix)

- **Glow on Color Channels barely showed** on 72 px type; the bloom needs Glow *Based On Alpha*, threshold 0.
- **Typewriter showed the whole word**: the Range Selector's Ramp Up shape fades across the range instead of hiding
  it; Square works.
- **3-frame ramps never got bright**: with u = (t-a)/(b-a) the last frame before the flash sits at u = 0.67 and an
  expo curve is at 10 %. u now reaches 1 on the frame before the flash.
- **Ramp glow turned the type into a white blob** (threshold 45, radius 90): threshold 70 and a gamma lift on the
  ramp brighten the frame without eating the word.
- **Dark strips at the frame edges**: some placeholder stills have baked-in letterbox bars; the builder crops them.
- **Big scroll ahead of the source and blurred all over**: the source accelerates (u^1.6) and stops dead, and its
  centre stays sharp; the edge-blur masks were narrowed so they don't overlap in the middle.

## What doesn't match yet

- The footage (placeholders), so the luma curve correlates only 0.42 and the rebuild's mean luma is 48 vs 72.
- The source's 2-frame faint red ghost before some words ("whole") isn't reproduced.
- The B&W smoke swirl is a blurred Segoe Script "ee", close but not the source's exact shape.
- Word spacing in the source is slightly tighter than Satoshi's space.
- The 0.67 s ramp brightens the card as a centre glow; the source lifts the whole frame more evenly.
