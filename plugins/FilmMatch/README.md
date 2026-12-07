# FilmMatch for EffectCraft

`Win64/FilmMatch.ofx` is an OFX plug-in, and EffectCraft only loads WebAssembly effect plug-ins
(`.wasm`, ABI 1/2, see `docs/plugins.md` in storytold/effectcraft). `src/` rebuilds FilmMatch as
an EffectCraft `.wasm` effect with the same controls, in the same order of operations:

gate weave → input decode → exposure → dust → halation + film fill → MTF → negative
→ grain (negative stage) → printer lights → print → flicker → grain (print stage) → output display

- **Stocks**: Kodak Portra 400 and Vision3 5219 500T negatives; Vision3 2383, 2383 Classic, Fuji
  Crystal Archive and Kodak 16mm Film-out prints. These are characteristic curves built from maths
  (toe/shoulder negative, logistic print, interlayer cross-talk), calibrated so 18% grey prints
  neutral and scene white reaches display white. The OFX's `.fmlut` LUTs and `.grainprofile`
  files are AES-encrypted and licence-locked, so they are not used.
- **MTF**: the per-channel gaussian sigmas come from the plain-text profiles in
  `Resources/MTFProfiles` (HD fit below 2560 wide, 4K fit from 2560), scaled by
  `sigma × width / reference width`, as the OFX does.
- **Grain, halation, weave, flicker, dust**: procedural and seeded by layer time + `Seed`, so
  they change every frame and render the same every time.

Effect id `org.listeningkit.filmmatch`, category **Film Emulation**.

## Build and install

```sh
cd plugins/FilmMatch/src
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/filmmatch.wasm "$APPDATA/EffectCraft/Plug-ins/"
```

EffectCraft loads it on the next start (or now with Effect ▸ Load Effect Plug-in…).
`effectcraft-cli` doesn't load the Plug-ins folder, so start a `run` with
`effect.plugins.load {"path": ".../filmmatch.wasm"}`. Then:
`effect.apply {"effect": "FilmMatch", "layers": [...]}` and
`prop.set {"layer": L, "path": "effects/#1/<param id>", "value": v}`.

## Fast checks without EffectCraft

`examples/harness.rs` runs the same render natively on raw RGBA8 (about 0.3 s a frame at
1440×1078, against about 12 s in EffectCraft's wasm interpreter):

```sh
cargo build --release --example harness
ffmpeg -i in.png -f rawvideo -pix_fmt rgba in.raw
target/release/examples/harness in.raw W H out.raw <time> [slot=value ...]   # slots = param order
ffmpeg -f rawvideo -pix_fmt rgba -s WxH -i out.raw out.png
```
