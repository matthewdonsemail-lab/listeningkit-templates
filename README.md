# listeningkit-templates

ListeningKit's motion templates for [EffectCraft](https://artcraft.ai): text animations, title cards and
backgrounds in the ListeningKit look. Every template is built from EffectCraft layers, effects and
expressions, so each one is editable in Essential Graphics. None of them is a baked image.

## Videos made with this

**Log, the launch film** (15 Nov 2026), [watch on X](https://x.com/matthewsoldit/status/2122065041843478886)

![Log launch film: the drop, the cyberpsycho cut](skills/_showcase/log_launch_film.gif)

The drop: two men go cyberpsycho over 12 steps, glitch-cutting on the beat, with the eye echo and lines, words in
the negative space and a thermogram flash, all under the CRT.

**Log x Hermes Agent, the intro** (12 Nov 2026), [watch on X](https://x.com/matthewsoldit/status/2120938715820474690)

![Log x Hermes intro](skills/_showcase/log_hermes_intro.gif)

The anime noir cut: genre-swap match cuts and collage cut-ups, words in the empty space, under the CRT.

**/rea-looksmaxxing** (7 Nov 2026), [watch on X](https://x.com/matthewsoldit/status/2118876082409725989)

![rea-looksmaxxing](skills/_showcase/rea_looksmaxxing.gif)

Neon handwritten type over halftone cut-outs, built on [treg](https://treg.to/?ref=matthewdonse-aebsh), subquadratic
and Log.

**How they were made:** every technique is written up as a skill, with pictures and the assets to run it again, in
[`skills/`](skills/README.md). Start a new one with [`skills/new-video-project`](skills/new-video-project/README.md).

## Content

### Gaming content

Stream clips cut into 9:16 verticals in the house style, from clips on
[r/LivestreamFail](https://www.reddit.com/r/LivestreamFail/). The whole style is written down as rules, with a
builder that applies it to a new clip and a validator that checks every rule:
[`video/streamerVertical`](video/streamerVertical/README.md).

**NickEh30, GTA 6: "a great family-friendly experience"** (27 Nov 2026), 36.6 s

![NickEh30 GTA 6 vertical](skills/_showcase/nickeh30_gta6.gif)

Cut word by word between his face, the gameplay and a split of both, with J-cuts on the audio. Includes:

- word-by-word captions in SFC Signsmith;
- whip pans on every cut and a punch-in that opens each split shot;
- picture-in-picture boxes with rounded crops that slide up and down;
- Real-ESRGAN upscaled close-ups;
- a sound effect on every move;
- an exposure ramp-out at the end so it loops.

Project: `projects/nickeh30-gta6-v2.ecproj`, kept local (the hooks keep projects out of git). It's also the template that `build.py` clones the style from.

**NickEh30 plays fetch with dogs in GTA 6** (28 Nov 2026), 41.7 s

![NickEh30 dog fetch](skills/_showcase/nickeh30_dogfetch.gif)

Built end to end by the scripts with no hand edits, from
[`clips/nickeh30-dogfetch.json`](video/streamerVertical/clips/nickeh30-dogfetch.json): 14 beats, 65 caption words timed to
the cut's own dialogue, 13 whip pans, 10 picture-in-picture boxes, 46 sound effects, no AI upscale. Passes all 21
validator rules. The cut, files and rebuild steps: [`projects/nickeh30-dogfetch`](projects/nickeh30-dogfetch/README.md).

How every script works (transcription, cut planning, the builder, caption re-sync, Real-ESRGAN AI upscaling, chunked
rendering): [`video/streamerVertical/scripts/README.md`](video/streamerVertical/scripts/README.md).

Make a new one:

```sh
cd video/streamerVertical
uv run --no-project --with numpy --with pillow python build.py clips/<name>.json
python validate.py ../../projects/<name>.ecproj --render <tmpdir>
```

The streamer's eye point comes from [`video/findPerson`](video/findPerson/README.md).

### IRL content

Street and IRL stream clips, one handheld camera and people walking in and out, cut into 9:16 verticals in the
same house style (intro zoom, word-by-word captions, unsharp, sound effects, loop ending). There's no webcam to cut
to, so the frame follows whoever is talking and **whip-pans between faces** when the speaker changes. How the style
works, step by step: [IRL clips in `video/streamerVertical/scripts/README.md`](video/streamerVertical/scripts/README.md#irl-clips-irl_facespy--irl_buildpy).

**Neon, IRL: "Kylie Jenner?"** (28 Nov 2026), 41.5 s

![Neon IRL: intro zoom and whip pans between faces](skills/_showcase/neon_irl.gif)

Four people on the street. AssemblyAI says who speaks when; MediaPipe lip movement says which face is talking;
CLIP joins ByteTrack's broken-up tracks back into people. The edit has:

- an intro: a wall of whole street frames zooming onto the first speaker's face;
- 16 whip pans (0.2 s, motion blur, a whoosh on each);
- an off-camera voice holds the shot instead of jumping to a random face;
- 102 caption words in the lower third;
- the exposure loop ending.

It passes all 21 validator rules. Who's who, the cut and the rebuild steps: [`projects/neon-irl`](projects/neon-irl/README.md).

Make a new one:

```sh
cd video/streamerVertical
python scripts/transcribe.py <clip>.mp4
uv run --no-project --python 3.11 --with ultralytics --with lap --with opencv-python --with numpy \
  --with transformers --with mediapipe==0.10.14 python scripts/irl_faces.py <clip>.mp4 assembly_<clip>.json
uv run --no-project --with pillow python scripts/irl_build.py clips/<name>.json
python validate.py ../../projects/<name>.ecproj --render <tmpdir>
```

### Trailer content

Launch videos cut like a film trailer: a voice-over, one word on screen per spoken word, cream flash frames on the
cuts and the exposure ramping up into each flash, a B&W opening turning into a muted teal/cream grade. The style is
measured frame by frame and written down as rules, with a builder (JSON timeline -> EffectCraft project) and a
validator: [`video/netflixTrailer`](video/netflixTrailer/README.md). The technique write-up:
[`skills/netflix-trailer-style`](skills/netflix-trailer-style/README.md).

**Netflix-trailer rebuild of @_ganimate_'s launch video** (30 Nov 2026), 44.4 s, 1080x1080

![Netflix-trailer rebuild](skills/_showcase/netflix_trailer.gif)

A 1:1 rebuild of [@_ganimate_'s "POV: your launch video looks like a Netflix trailer"](https://x.com/_ganimate_/status/2126774415220429065)
at the source's own timings, with matt's stills as labelled placeholders. It has:

- 54 word layers on the voice-over, the first word of each line blooming in over 7 frames;
- 69 shots, 10 flash frames (all 15 flash frames land on the source's exact frames);
- 8 exposure ramps (+1 to +1.8 stops into the flashes, a slow ramp under the logo);
- a 300 px big-type scroll and a frame-in-frame with corner marks;
- the B&W-to-colour grade with grain.

It passes every validator rule. Shot list, measurements and rebuild steps: [`projects/netflix-trailer`](projects/netflix-trailer/README.md).

Make a new one:

```sh
uv run --no-project --with pillow --with numpy python video/netflixTrailer/build.py projects/<name>/trailer.json
uv run --no-project --with numpy python video/netflixTrailer/validate.py projects/<name>/<name>.ecproj
python video/streamerVertical/scripts/render_chunks.py projects/<name>/<name>.ecproj projects/renders/<name>.mp4
```

## What's in it

Everything lives in [`textAnimations/`](textAnimations). Open `textAnimations/textAnimations.ecproj` in
EffectCraft to see every comp, or import a single `.ectemplate` from `textAnimations/effects/<name>/`.

| Template | What it does |
| --- | --- |
| `typewriterOvershoot` | Types on letter by letter. Each letter and the whole line scale from 0 with overshoot, then out again. |
| `typewriterOvershootFast` | The same, quicker, with a bigger overshoot. |
| `typewriterOvershootWords` | The same, word by word. |
| `typewriterOvershootRotate` | The same, each letter also swinging in from -20°. |
| `continuousScale` | The overshoot typewriter with the text growing steadily while it's on screen. |
| `typewriter` | The plain hard-cut typewriter. |
| `fadeUpCharacters` | Letters fade up into place. |
| `cvBluekey` | The ListeningKit sticker: pops in over 4 frames, wobbles and bobs. |
| `introCard` | A title card: "Introducing", "listening kit" and a word-by-word subtext with highlighted, dash-underlined words. |
| `blackHighlightFocus` | Typography on black: a kicker, a big word with a brand-blue pill snapped in behind it, and the word under it, each focusing up out of a blur. |
| `claudeCode` | The Claude Code window from the landing page, playing a prompt, a log tool call and the reply. |
| `codex` | The Codex window from the landing page, playing the same session. |
| `terminal` | The Claude Code CLI window: welcome box, then a typed prompt, a log tool call, its result and the reply. |
| `cloudBackground` | 3D clay clouds drifting in depth layers, clay-dithered white and light blue, over the ditherGradientBackground sky. |
| `ascii3D` | One 3D clay cloud drawn in ASCII characters, on the ditherGradientBackground sky held mostly blue with the dither just creeping in at the bottom. |
| `tiktok` | Nine 9:16 TikTok tiles — clip, the like / comment / save icons and counts down the right edge — in three columns with gutters between them, scrolling up at different speeds. |
| `brickTextBackground` | A wall of blue word bricks built from your sentence: Build pops them in until they fill the frame, Scramble swaps the words. |
| `ditherGradientBackground` | Brand blue breaking into light blue, then white, in big square pixels, wiping from fully blue to fully white on a Wipe slider. |
| `brandBlueGradient` | Smooth blue gradient with slow motion and editable light/deep blue colours. |
| `logResearchDepth` | Terminal → Treg context → SubQ matching → shortlist, with zoom-out/pan/zoom-in camera moves and white 3D connections. |
| `logThreeStepsTrack` | Website Step 1–2–3 on dither: ask Hermes, run the play, land on Discord; fluid swings, longer pushes and overshoot scale-outs. |
| `hermesAgentTerminal` | Native Hermes Agent terminal with editable prompt, Treg tool result and SubQ handoff. |
| `expositionStudy` | Full-screen website premise and positioning, with original ear artwork, quiet page motion and editable word cues. |

Every text template uses the cv-bluekey look: Schoolbell in brand blue `#2a8cff`, a white outline inside a navy
`#0d2a4c` outline, a -3° tilt and a blue glow.

### Controls

- **Markers:** the text layers have `in` and `out` markers. A marker's position is when that half starts, and
  its length is how long it takes. Drag a marker to retime, stretch it to speed up or slow down, delete
  `out` to keep the text on screen.
- **Sliders** (on the layer and in Essential Graphics): Letter Overshoot, Pop Time, Whole Overshoot and
  Continuous Scale, plus Wobble and Bob on cvBluekey and Word Spacing on the intro card's subtext.

[`textAnimations/README.md`](textAnimations/README.md) has every template's settings in detail.

## Requirements

- **EffectCraft**, with its command-line tool `effectcraft-cli` for rebuilding.
- **Fonts:** Schoolbell and Satoshi are included in `textAnimations/fonts`. Install both before opening the project.
- **Craft plug-ins:** the backgrounds use the "Craft Halftone & Dither" effect plug-in (by qwertyonek).
  Without it they show the plain gradients, with no dither.

## How it works

Nothing here is drawn by hand. Every template is generated from code, then built by EffectCraft's own command-line
tool, so the whole project can be rebuilt from scratch and every change is reviewable in git.

```
typewriterVariations.mjs ──► effects/<name>/effect.json ──► build.sh ──► textAnimations.ecproj
   (the templates, in JS)      (EffectCraft CLI commands)     (effectcraft-cli)   + effects/<name>/<name>.ectemplate
```

1. **`typewriterVariations.mjs`** describes every template. It writes each one as a list of EffectCraft CLI commands
   (new comp, new layer, set a property, add an expression, add a marker, add an Essential Graphics control…) to
   `effects/<name>/effect.json`. Random-looking layouts (clouds, bricks) use a fixed seed, so every build is the same.
2. **`build.sh`** runs those commands with `effectcraft-cli`:
   - builds the precomps other templates use first (`ditherGradientBackground` → `cloudBackground` → `introCard`),
     then everything else, into one `textAnimations.ecproj`;
   - runs `nameControls.jsx`, which names the slider controls (the expressions read them by name, e.g.
     `effect("Pop Time")`) and re-applies the expressions so they pick the names up;
   - closes every comp tab and leaves the light `typewriterOvershoot` open, so the project opens fast;
   - sorts the Project panel into folders with `organize.json` (Text Animations, Title Cards, Backgrounds, Agent
     Windows, Assets);
   - exports each comp as `effects/<name>/<name>.ectemplate`, with its Essential Graphics controls.
3. **The templates are driven by expressions**, not keyframes, wherever they need to react to their controls: `in` /
   `out` markers set timing, sliders set overshoot, speed, spacing and colours, and text layers read their words
   from Essential Graphics. Change a control and the animation follows.

House rules the generator follows:

- **Stagger the motion.** Follow [`textAnimations/MOTION.md`](textAnimations/MOTION.md): rounded card,
  logo, then label, with overshoot and a delay between each. Use a top adjustment layer with a Transform
  effect for a slow page push-in and slight rotation. Size containers for the animated text and logo.
- **Review in EffectCraft.** Close and reopen the app after project changes so the updated comp is visible
  for review. Commit and push only when requested.

- **Keep comps light.** No per-frame layout chains (a layer re-measuring other layers' text every frame), no
  full-frame plug-in effects on busy comps, and keep layer counts low. `effects/brickTextBackground/NOTES.md` is
  the case study of a version that broke this and was removed.
- **Build from layers, not images.** Backgrounds and windows are shapes, text, solids and effects; the only files
  imported are the brand marks in `textAnimations/assets/`, plus the nine TikTok clips the `tiktok` wall uses (those
  are referenced from the rea-looksmaxxing project, not copied in).
- **Edit open projects in place.** When a project is open in EffectCraft, change only the layers an edit needs;
  never clear a comp and rebuild it. A rebuild throws away the preview cache and keeps a full copy of the comp per
  edit, which runs the app out of memory. The rules for agents are in [`AGENTS.md`](AGENTS.md).
- **ASCII command files.** `effectcraft-cli` reads command files in the Windows code page, so the generator writes
  every non-ASCII character (✻, ·, “ ”…) as a `\u` escape.

## Rebuilding

Each template is a list of EffectCraft CLI commands in `textAnimations/effects/<name>/effect.json`, so the
whole project can be rebuilt from scratch:

```bash
cd textAnimations
node typewriterVariations.mjs   # writes every effect.json
bash build.sh                   # builds textAnimations.ecproj and exports each .ectemplate
```

`build.sh` runs in Git Bash on Windows. It uses `cygpath` and looks for the CLI at
`C:\Users\0\effectcraft\target\release\effectcraft-cli.exe`. Set `EFFECTCRAFT_CLI` to use another path.
Close the project in EffectCraft before rebuilding.

To change a template or add one, edit `typewriterVariations.mjs` and run both commands again. A new template also
needs its comp added to `organize.json`, and its slider names to `nameControls.jsx` if it has sliders.

## Projects

- [`projects/netflix-trailer`](projects/netflix-trailer/README.md): the Netflix-trailer rebuild, measured shot list
  and rebuild steps for `video/netflixTrailer`.
- [`projects/neon-irl`](projects/neon-irl/README.md): the Neon IRL street clip, whip pans between whoever is talking.
- [`projects/nickeh30-dogfetch`](projects/nickeh30-dogfetch/README.md): the NickEh30 GTA 6 dog-fetch vertical, built
  end to end by `video/streamerVertical`: the cut, the files and how to rebuild it.
- [`projects/cyberpunk`](projects/cyberpunk/README.md): the cyberpunk pre-comp at the end of Intro 1, and how it is
  made: generating match-cut stills, the glitch collage, the cut-out walk-in, the cyberpsycho lines plug-in, the CRT.

## Git hooks

[lefthook](https://github.com/evilmartians/lefthook) runs the checks in `scripts/hooks/` (`lefthook.yml`). Install
once after cloning: `lefthook install` (or `npx lefthook install`). Never skip them with `--no-verify`.

- **pre-commit:** commits go out as `matthewdonsemail-lab` (from an agent session, prefix git with
  `GIT_CONFIG_COUNT=0`); no renders, projects, audio or files over 20 MB; staged Python compiles; every skill in
  `skills/` is complete, with working links and images, and treg linked with the referral URL.
- **pre-push:** only the owner pushes main (others push `template/*` branches); `lefthook.yml` is valid and every
  check script is wired in; the skills check again.

## Vendored

[`vendor/rea-video`](vendor/README.md) — JuneYaooo's [rea-video](https://github.com/JuneYaooo/rea-video), the tool that
reverse-engineers a reference video shot by shot. Its skill is installed for agents at `.claude/skills/rea-video`.

## Credits

- Schoolbell font by Font Diner, from Google Fonts, under the Apache License 2.0.
- Satoshi font by the Indian Type Foundry, from [Fontshare](https://www.fontshare.com/fonts/satoshi), under the ITF Free Font License.

## License

MIT for everything else in this repository. See [LICENSE](LICENSE).
