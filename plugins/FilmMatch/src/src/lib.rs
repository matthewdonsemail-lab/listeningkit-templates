// FilmMatch for EffectCraft (WASM effect plug-in, ABI 1).
//
// Same controls and order of operations as the FilmMatch OFX:
//   gate weave -> input decode -> exposure -> dust -> halation -> MTF -> negative
//   -> grain (negative stage) -> printer lights -> print -> flicker -> grain (print stage) -> output.
// The negative / print stocks are constructed characteristic curves (the OFX's LUTs are
// encrypted and not used). The MTF sigmas come from the plain-text MTF profiles in
// ../Resources/MTFProfiles (plugin_profile.per_channel_gaussian_sigma_pixels_at_source_resolution).
// No imports; deterministic; premultiplied RGBA f32 in place.

use std::vec::Vec;

const MANIFEST: &str = r#"{"api":1,"id":"org.listeningkit.filmmatch","name":"FilmMatch","category":"Film Emulation","version":"1.0.0","author":"listeningkit","description":"Negative-to-print film emulation: input decode, exposure, halation and film fill, MTF, negative stock, printer lights, print stock, temporal grain, gate weave, flicker and dust.","params":[
{"id":"input","name":"Input Gamma","type":"popup","options":["Rec.709 Gamma 2.4","sRGB","Linear","Cineon (FilmMatch negative)"],"default":0},
{"id":"negStock","name":"Negative Stock","type":"popup","options":["Kodak Portra 400","Kodak Vision3 5219 500T"],"default":1},
{"id":"printStock","name":"Print Stock","type":"popup","options":["Kodak Vision3 2383","Kodak Vision3 2383 Classic","Fuji Crystal Archive","Kodak 16mm Film-out"],"default":0},
{"id":"output","name":"Output Display","type":"popup","options":["Rec.709 Gamma 2.4","sRGB","Linear"],"default":0},
{"id":"negative","name":"Negative","type":"checkbox","default":true},
{"id":"exposure","name":"Exposure","type":"slider","default":0,"min":-6,"max":6,"sliderMin":-3,"sliderMax":3,"decimals":2},
{"id":"saturation","name":"Saturation","type":"slider","default":0,"min":-1,"max":1,"decimals":2},
{"id":"print","name":"Print","type":"checkbox","default":true},
{"id":"printExposure","name":"Print Exposure","type":"slider","default":0,"min":-60,"max":60,"sliderMin":-24,"sliderMax":24,"decimals":1},
{"id":"printRed","name":"Red","type":"slider","default":0,"min":-60,"max":60,"sliderMin":-12,"sliderMax":12,"decimals":1},
{"id":"printGreen","name":"Green","type":"slider","default":0,"min":-60,"max":60,"sliderMin":-12,"sliderMax":12,"decimals":1},
{"id":"printBlue","name":"Blue","type":"slider","default":0,"min":-60,"max":60,"sliderMin":-12,"sliderMax":12,"decimals":1},
{"id":"printBlackLevel","name":"Black Level","type":"slider","default":0,"min":0,"max":2,"decimals":2},
{"id":"grainEnabled","name":"Grain","type":"checkbox","default":true},
{"id":"grainFormat","name":"Grain Format","type":"popup","options":["35 mm","16 mm"],"default":0},
{"id":"amount","name":"Amount","type":"slider","default":1,"min":0,"max":4,"sliderMax":2,"decimals":2},
{"id":"grainScale","name":"Size","type":"slider","default":1,"min":0.25,"max":4,"sliderMax":2,"decimals":2},
{"id":"grainMatchTimeline","name":"Match Timeline Resolution","type":"checkbox","default":true},
{"id":"grainStage","name":"Grain Stage","type":"popup","options":["On the Negative","After the Print"],"default":0},
{"id":"mtfEnabled","name":"MTF","type":"checkbox","default":true},
{"id":"mtfFormat","name":"MTF Format","type":"popup","options":["35 mm","16 mm"],"default":0},
{"id":"mtfStrength","name":"Strength","type":"slider","default":1,"min":0,"max":1,"decimals":2},
{"id":"halationEnabled","name":"Halation","type":"checkbox","default":true},
{"id":"halationMode","name":"Mode","type":"popup","options":["Portra","500T / 2383"],"default":1},
{"id":"halationAmount","name":"Halation Amount","type":"slider","default":1,"min":0,"max":4,"sliderMax":2,"decimals":2},
{"id":"halationColor","name":"Color","type":"slider","default":0.5,"min":0,"max":1,"decimals":2},
{"id":"halationFilmFill","name":"Film Fill","type":"checkbox","default":true},
{"id":"halationFillStrength","name":"Fill Strength","type":"slider","default":1,"min":0,"max":4,"sliderMax":2,"decimals":2},
{"id":"weaveEnabled","name":"Gate Weave","type":"checkbox","default":false},
{"id":"weaveAmount","name":"Weave Amount","type":"slider","default":2,"min":0,"max":8,"sliderMax":4,"decimals":2},
{"id":"flickerEnabled","name":"Flicker","type":"checkbox","default":false},
{"id":"flickerAmount","name":"Flicker Amount","type":"slider","default":1,"min":0,"max":4,"sliderMax":2,"decimals":2},
{"id":"dustEnabled","name":"Dust","type":"checkbox","default":false},
{"id":"dustModel","name":"Dust Model","type":"popup","options":["V1 (35 mm)","V2 (16 mm)"],"default":0},
{"id":"dustAmount","name":"Dust Amount","type":"slider","default":1,"min":0,"max":10,"sliderMax":4,"decimals":2},
{"id":"gateSeed","name":"Seed","type":"slider","default":0,"min":0,"max":9999,"decimals":0}
]}"#;

// flattened parameter slots (every param above takes one f64)
const P_INPUT: usize = 0; const P_NEG: usize = 1; const P_PRINTSTOCK: usize = 2; const P_OUT: usize = 3;
const P_NEG_ON: usize = 4; const P_EXP: usize = 5; const P_SAT: usize = 6; const P_PRINT_ON: usize = 7;
const P_PEXP: usize = 8; const P_PR: usize = 9; const P_PG: usize = 10; const P_PB: usize = 11; const P_BLACK: usize = 12;
const P_GRAIN: usize = 13; const P_GFMT: usize = 14; const P_GAMT: usize = 15; const P_GSIZE: usize = 16;
const P_GMATCH: usize = 17; const P_GSTAGE: usize = 18;
const P_MTF: usize = 19; const P_MFMT: usize = 20; const P_MSTR: usize = 21;
const P_HAL: usize = 22; const P_HMODE: usize = 23; const P_HAMT: usize = 24; const P_HCOL: usize = 25;
const P_FILL: usize = 26; const P_FILLS: usize = 27;
const P_WEAVE: usize = 28; const P_WAMT: usize = 29; const P_FLICK: usize = 30; const P_FAMT: usize = 31;
const P_DUST: usize = 32; const P_DMODEL: usize = 33; const P_DAMT: usize = 34; const P_SEED: usize = 35;
const NPARAMS: usize = 36;

static mut ARENA: Vec<u64> = Vec::new();

#[no_mangle] pub extern "C" fn ec_api_version() -> i32 { 1 }
#[no_mangle] pub extern "C" fn ec_manifest_ptr() -> i32 { MANIFEST.as_ptr() as i32 }
#[no_mangle] pub extern "C" fn ec_manifest_len() -> i32 { MANIFEST.len() as i32 }
#[no_mangle] pub extern "C" fn ec_alloc(bytes: i32) -> i32 {
    if bytes < 0 { return 0; }
    let words = (bytes as usize + 7) / 8;
    unsafe {
        let a = &mut *core::ptr::addr_of_mut!(ARENA);
        if a.len() < words { a.resize(words, 0); }
        a.as_mut_ptr() as i32
    }
}

// ---------- small maths ----------
#[inline] fn clampf(x: f32, a: f32, b: f32) -> f32 { if x < a { a } else if x > b { b } else { x } }
#[inline] fn hash(mut x: u32) -> u32 {
    x ^= x >> 16; x = x.wrapping_mul(0x7feb352d); x ^= x >> 15; x = x.wrapping_mul(0x846ca68b); x ^= x >> 16; x
}
#[inline] fn h2(a: u32, b: u32) -> u32 { hash(a ^ hash(b.wrapping_add(0x9e3779b9))) }
#[inline] fn u01(h: u32) -> f32 { (h >> 8) as f32 * (1.0 / 16777216.0) }
/// approx. unit gaussian from a hash (Irwin–Hall, 4 terms)
#[inline] fn gauss(h: u32) -> f32 {
    let h = hash(h);
    let s = (h & 255) + ((h >> 8) & 255) + ((h >> 16) & 255) + (h >> 24);
    (s as f32 * (1.0 / 255.0) - 2.0) * 1.7320508
}
/// fast log10 (bit trick + cubic on the mantissa, |err| < 2e-4)
#[inline] fn flog10(x: f32) -> f32 {
    let x = if x < 1e-12 { 1e-12 } else { x };
    let b = x.to_bits();
    let e = ((b >> 23) & 255) as i32 - 127;
    let m = f32::from_bits((b & 0x007f_ffff) | 0x3f80_0000); // [1,2)
    let t = m - 1.0;
    let l2 = t * (1.4425449 + t * (-0.7181452 + t * 0.2799763));
    (e as f32 + l2) * 0.30103
}
/// tabulated 1-D function with linear interpolation, clamped at the ends
struct Lut { lo: f32, k: f32, v: Vec<f32> }
impl Lut {
    fn new(lo: f32, hi: f32, n: usize, f: impl Fn(f32) -> f32) -> Lut {
        let v = (0..n).map(|i| f(lo + (hi - lo) * i as f32 / (n - 1) as f32)).collect();
        Lut { lo, k: (n - 1) as f32 / (hi - lo), v }
    }
    #[inline] fn at(&self, x: f32) -> f32 {
        let t = (x - self.lo) * self.k;
        let last = self.v.len() - 1;
        if !(t > 0.0) { return self.v[0]; }
        if t >= last as f32 { return self.v[last]; }
        let i = t as usize; let f = t - i as f32;
        self.v[i] + (self.v[i + 1] - self.v[i]) * f
    }
}
struct Rng(u32);
impl Rng {
    fn next(&mut self) -> f32 { self.0 = hash(self.0.wrapping_add(0x9e3779b9)); u01(self.0) }
    fn gauss(&mut self) -> f32 { self.0 = hash(self.0.wrapping_add(0x632be5ab)); gauss(self.0) }
}

fn gaussian_kernel(sigma: f32) -> Vec<f32> {
    let r = (sigma * 3.0).ceil().max(1.0) as i32;
    let mut k: Vec<f32> = (-r..=r).map(|i| (-(i * i) as f32 / (2.0 * sigma * sigma)).exp()).collect();
    let s: f32 = k.iter().sum();
    for v in k.iter_mut() { *v /= s; }
    k
}

/// separable gaussian blur of one plane (clamped edges)
fn blur_gauss(p: &mut [f32], w: usize, h: usize, sigma: f32) {
    if sigma < 0.05 || w == 0 || h == 0 { return; }
    let k = gaussian_kernel(sigma);
    let r = k.len() / 2;
    let mut line = vec![0.0f32; w.max(h) + 2 * r];
    for y in 0..h {
        let row = &mut p[y * w..y * w + w];
        for i in 0..r { line[i] = row[0]; line[r + w + i] = row[w - 1]; }
        line[r..r + w].copy_from_slice(row);
        for x in 0..w {
            let mut s = 0.0;
            let src = &line[x..x + k.len()];
            for j in 0..k.len() { s += src[j] * k[j]; }
            row[x] = s;
        }
    }
    for x in 0..w {
        for i in 0..r { line[i] = p[x]; line[r + h + i] = p[(h - 1) * w + x]; }
        for y in 0..h { line[r + y] = p[y * w + x]; }
        for y in 0..h {
            let mut s = 0.0;
            let src = &line[y..y + k.len()];
            for j in 0..k.len() { s += src[j] * k[j]; }
            p[y * w + x] = s;
        }
    }
}

/// wide blur: box-average down, three box passes, bilinear back up
fn blur_wide(p: &[f32], w: usize, h: usize, sigma: f32) -> Vec<f32> {
    let ds = ((sigma / 3.0) as usize).clamp(1, 16);
    let (sw, sh) = ((w + ds - 1) / ds, (h + ds - 1) / ds);
    let mut small = vec![0.0f32; sw * sh];
    let mut cnt = vec![0.0f32; sw * sh];
    for y in 0..h { for x in 0..w { let j = (y / ds) * sw + x / ds; small[j] += p[y * w + x]; cnt[j] += 1.0; } }
    for j in 0..sw * sh { if cnt[j] > 0.0 { small[j] /= cnt[j]; } }
    blur_box3(&mut small, sw, sh, sigma / ds as f32);
    let mut out = vec![0.0f32; w * h];
    let inv = 1.0 / ds as f32;
    for y in 0..h {
        let sy = ((y as f32 + 0.5) * inv - 0.5).max(0.0);
        let y0 = (sy as usize).min(sh - 1); let y1 = (y0 + 1).min(sh - 1); let fy = sy - y0 as f32;
        for x in 0..w {
            let sx = ((x as f32 + 0.5) * inv - 0.5).max(0.0);
            let x0 = (sx as usize).min(sw - 1); let x1 = (x0 + 1).min(sw - 1); let fx = sx - x0 as f32;
            let a = small[y0 * sw + x0] + (small[y0 * sw + x1] - small[y0 * sw + x0]) * fx;
            let b = small[y1 * sw + x0] + (small[y1 * sw + x1] - small[y1 * sw + x0]) * fx;
            out[y * w + x] = a + (b - a) * fy;
        }
    }
    out
}

/// three box passes ~ gaussian; O(1) per pixel, for the wide halation / fill blurs
fn blur_box3(p: &mut [f32], w: usize, h: usize, sigma: f32) {
    if sigma < 0.5 { return; }
    let r = ((sigma * sigma * 4.0 + 1.0).sqrt() * 0.5).round().max(1.0) as usize; // 3 boxes of width 2r+1
    let mut tmp = vec![0.0f32; w.max(h)];
    for _ in 0..3 {
        for y in 0..h {
            let row = &mut p[y * w..y * w + w];
            box1(row, &mut tmp[..w], r);
        }
        let mut col = vec![0.0f32; h];
        for x in 0..w {
            for y in 0..h { col[y] = p[y * w + x]; }
            box1(&mut col, &mut tmp[..h], r);
            for y in 0..h { p[y * w + x] = col[y]; }
        }
    }
}
fn box1(v: &mut [f32], tmp: &mut [f32], r: usize) {
    let n = v.len(); if n == 0 { return; }
    let norm = 1.0 / (2 * r + 1) as f32;
    let at = |i: isize| -> f32 { v[clampf(i as f32, 0.0, (n - 1) as f32) as usize] };
    let mut s = 0.0;
    for i in -(r as isize)..=(r as isize) { s += at(i); }
    for i in 0..n {
        tmp[i] = s * norm;
        s += at(i as isize + r as isize + 1) - at(i as isize - r as isize);
    }
    v.copy_from_slice(&tmp[..n]);
}

// ---------- stocks (constructed characteristic curves) ----------
struct Neg { gamma: [f32; 3], dmin: [f32; 3], dmax: f32, base_stops: f32, cross: f32 }
struct Print { gamma: [f32; 3], dmin: f32, dmax: f32, tint: [f32; 3] }

fn neg_stock(i: usize) -> Neg {
    match i {
        0 => Neg { gamma: [0.56, 0.62, 0.66], dmin: [0.24, 0.58, 0.86], dmax: 2.6, base_stops: -0.5, cross: 0.07 }, // Portra 400
        _ => Neg { gamma: [0.60, 0.63, 0.67], dmin: [0.21, 0.55, 0.80], dmax: 2.8, base_stops: 0.0, cross: 0.10 },  // Vision3 500T
    }
}
fn print_stock(i: usize) -> Print {
    match i {
        0 => Print { gamma: [3.25, 3.15, 3.05], dmin: 0.06, dmax: 3.9, tint: [0.0, 0.0, 0.0] },        // 2383
        1 => Print { gamma: [3.45, 3.20, 2.95], dmin: 0.06, dmax: 4.1, tint: [-0.01, 0.0, 0.02] },     // 2383 Classic
        2 => Print { gamma: [2.90, 2.95, 3.00], dmin: 0.08, dmax: 3.3, tint: [0.0, 0.015, -0.01] },    // Fuji Crystal Archive
        _ => Print { gamma: [3.00, 3.00, 2.85], dmin: 0.10, dmax: 3.4, tint: [-0.015, 0.0, 0.015] },   // 16mm film-out
    }
}

/// negative density from log10 exposure (toe = softplus, shoulder = soft clip to dmax)
#[inline] fn neg_density(log_e: f32, g: f32, dmin: f32, dmax: f32) -> f32 {
    let toe = -2.55f32; let s = 0.28f32;
    let x = (log_e - toe) / s;
    let sp = if x > 20.0 { x } else { (1.0 + x.exp()).ln() };
    let d = g * s * sp;
    let top = dmax - dmin;
    dmin + top * (d / top).tanh().max(0.0)
}
#[inline] fn print_density(x: f32, k: f32, m: f32, dmin: f32, dmax: f32) -> f32 {
    dmin + (dmax - dmin) / (1.0 + (-k * (x - m)).exp())
}

#[inline] fn decode(v: f32, mode: usize) -> f32 {
    match mode {
        0 => v.max(0.0).powf(2.4),
        1 => { let v = v.max(0.0); if v <= 0.04045 { v / 12.92 } else { ((v + 0.055) / 1.055).powf(2.4) } }
        _ => v,
    }
}
#[inline] fn encode(l: f32, mode: usize) -> f32 {
    match mode {
        0 => l.max(0.0).powf(1.0 / 2.4),
        1 => { let l = l.max(0.0); if l <= 0.0031308 { l * 12.92 } else { 1.055 * l.powf(1.0 / 2.4) - 0.055 } }
        _ => l,
    }
}
// Cineon: code = 95 + D * 500 over 1023
#[inline] fn cineon_from_d(d: f32) -> f32 { (95.0 + d * 500.0) / 1023.0 }
#[inline] fn d_from_cineon(c: f32) -> f32 { (c * 1023.0 - 95.0) / 500.0 }

// MTF: per-channel gaussian sigma at the profile's reference width (from Resources/MTFProfiles)
fn mtf_sigma(fmt: usize, layer_w: f32) -> ([f32; 3], f32) {
    // [r, g, b], reference width
    let hd = layer_w < 2560.0;
    match (fmt, hd) {
        (0, true) => ([0.4651183357, 0.4606329754, 0.4609400335], 1920.0),
        (0, false) => ([0.4764110572, 0.4834215489, 0.4847459103], 3840.0),
        (_, true) => ([1.0130333094, 1.0163633165, 1.0322282252], 1920.0),
        (_, false) => ([1.6549392869, 1.6357282186, 1.7545293138], 3840.0),
    }
}

#[no_mangle]
pub extern "C" fn ec_render(pixels: i32, width: i32, height: i32, params: i32, nparams: i32, time: f64, scale: f64) -> i32 {
    if width <= 0 || height <= 0 { return 0; }
    let (w, h) = (width as usize, height as usize);
    let px: &mut [f32] = unsafe { core::slice::from_raw_parts_mut(pixels as *mut f32, w * h * 4) };
    let pr: &[f64] = unsafe { core::slice::from_raw_parts(params as *const f64, nparams.max(0) as usize) };
    render(px, w, h, pr, time, scale)
}

/// the whole effect on a premultiplied RGBA f32 buffer (also used by the native test harness)
pub fn render(px: &mut [f32], w: usize, h: usize, pr: &[f64], time: f64, scale: f64) -> i32 {
    let n = w * h;
    let p = |i: usize, d: f64| -> f32 { if i < pr.len() { pr[i] as f32 } else { d as f32 } };
    let on = |i: usize, d: bool| -> bool { if i < pr.len() { pr[i] > 0.5 } else { d } };
    let pi = |i: usize, d: usize| -> usize { if i < pr.len() { pr[i].max(0.0) as usize } else { d } };
    let _ = NPARAMS;

    let scale = if scale > 0.0 { scale as f32 } else { 1.0 };
    let layer_w = w as f32 / scale;          // layer pixels
    let frame = (time * 1000.0).round() as i64 as u32; // per-frame id (ms)
    let seed = p(P_SEED, 0.0) as u32;
    let fseed = h2(frame, seed.wrapping_mul(0x2545f491) ^ 0x51ed270b);

    let neg_on = on(P_NEG_ON, true);
    let print_on = on(P_PRINT_ON, true);
    if !neg_on && !print_on { return 0; }
    let in_mode = pi(P_INPUT, 0).min(3);
    let out_mode = pi(P_OUT, 0).min(2);
    let neg = neg_stock(pi(P_NEG, 1));
    let prs = print_stock(pi(P_PRINTSTOCK, 0));

    // ---- gate weave (moves the whole frame, slightly enlarged) ----
    if neg_on && on(P_WEAVE, false) {
        let amt = p(P_WAMT, 2.0) * 0.5;
        let mut r = Rng(h2(fseed, 0x77));
        // measured-ish: ~0.04% of width horizontally, ~0.06% of height vertically per unit
        let dx = r.gauss() * amt * 0.0004 * w as f32;
        let dy = r.gauss() * amt * 0.0006 * h as f32;
        let zoom = 1.0 + 2.0 * (amt * 0.0006 * 3.0);
        let src = px.to_vec();
        let (cx, cy) = (w as f32 * 0.5, h as f32 * 0.5);
        for y in 0..h {
            for x in 0..w {
                let sx = (x as f32 + 0.5 - cx) / zoom + cx - 0.5 - dx;
                let sy = (y as f32 + 0.5 - cy) / zoom + cy - 0.5 - dy;
                let x0 = clampf(sx.floor(), 0.0, (w - 1) as f32) as usize; let x1 = (x0 + 1).min(w - 1);
                let y0 = clampf(sy.floor(), 0.0, (h - 1) as f32) as usize; let y1 = (y0 + 1).min(h - 1);
                let fx = clampf(sx - x0 as f32, 0.0, 1.0); let fy = clampf(sy - y0 as f32, 0.0, 1.0);
                for c in 0..4 {
                    let a = src[(y0 * w + x0) * 4 + c] * (1.0 - fx) + src[(y0 * w + x1) * 4 + c] * fx;
                    let b = src[(y1 * w + x0) * 4 + c] * (1.0 - fx) + src[(y1 * w + x1) * 4 + c] * fx;
                    px[(y * w + x) * 4 + c] = a * (1.0 - fy) + b * fy;
                }
            }
        }
    }

    // ---- unpremultiply into planes ----
    let mut alpha = vec![0.0f32; n];
    let mut pl: [Vec<f32>; 3] = [vec![0.0; n], vec![0.0; n], vec![0.0; n]];
    for i in 0..n {
        let a = px[i * 4 + 3];
        alpha[i] = a;
        let inv = if a > 1e-6 { 1.0 / a } else { 0.0 };
        for c in 0..3 { pl[c][i] = px[i * 4 + c] * inv; }
    }

    // negative densities per channel (filled in either branch below)
    let mut dens: [Vec<f32>; 3] = [vec![0.0; n], vec![0.0; n], vec![0.0; n]];

    if neg_on {
        // ---- input decode + exposure (linear light) ----
        let gain = 2f32.powf(p(P_EXP, 0.0) + neg.base_stops);
        let lin_mode = if in_mode == 3 { 2 } else { in_mode };
        let dl = Lut::new(0.0, 1.0, 4096, |v| decode(v, lin_mode) * gain);
        for c in 0..3 { for v in pl[c].iter_mut() { *v = if *v <= 1.0 { dl.at(*v) } else { decode(*v, lin_mode) * gain }; } }

        // ---- dust (white marks on the negative) ----
        if on(P_DUST, false) {
            let model = pi(P_DMODEL, 0);
            let amt = p(P_DAMT, 1.0);
            let mut r = Rng(h2(fseed, 0xd057));
            let px_scale = w as f32 / 1920.0;
            let mean = amt * if model == 0 { 3.5 } else { 5.0 };
            let count = (mean + r.gauss() * mean.sqrt()).round().max(0.0) as usize;
            let mut mask = vec![0.0f32; n];
            for _ in 0..count.min(200) {
                let kind = r.next();
                let strength = 0.25 + 0.75 * r.next() * r.next(); // most faint
                let (cx, cy) = (r.next() * w as f32, r.next() * h as f32);
                let big = if model == 0 { 1.0 } else { 1.6 };
                if kind < 0.85 {
                    let rad = (0.6 + 1.8 * r.next() * r.next()) * px_scale * big;
                    stamp(&mut mask, w, h, cx, cy, rad, strength);
                } else if kind < 0.95 {
                    // flake: a few overlapping blobs
                    let rad = (2.0 + 4.0 * r.next()) * px_scale * big;
                    for _ in 0..5 {
                        stamp(&mut mask, w, h, cx + r.gauss() * rad, cy + r.gauss() * rad, rad * (0.4 + 0.5 * r.next()), strength);
                    }
                } else {
                    // fibre: a curved thread
                    let len = (25.0 + 50.0 * r.next()) * px_scale * big;
                    let mut ang = r.next() * 6.2831853;
                    let (mut x, mut y) = (cx, cy);
                    let steps = (len / (0.7 * px_scale.max(0.3))).max(4.0) as usize;
                    for _ in 0..steps.min(400) {
                        stamp(&mut mask, w, h, x, y, 0.7 * px_scale * big, strength * 0.8);
                        ang += r.gauss() * 0.12;
                        x += ang.cos() * len / steps as f32; y += ang.sin() * len / steps as f32;
                    }
                }
            }
            for i in 0..n { let m = 1.0 + clampf(mask[i], 0.0, 1.0); for c in 0..3 { pl[c][i] *= m; } }
        }

        // ---- halation + film fill (red/orange glow from the base) ----
        if on(P_HAL, true) {
            let mode = pi(P_HMODE, 1);
            let amt = p(P_HAMT, 1.0) * if mode == 0 { 0.55 } else { 1.0 };
            let col = p(P_HCOL, 0.5);
            let tint = [1.0f32, 0.10 + 0.35 * col, 0.02 + 0.04 * col];
            let mut hl = vec![0.0f32; n];
            for i in 0..n {
                let l = 0.2126 * pl[0][i] + 0.7152 * pl[1][i] + 0.0722 * pl[2][i];
                hl[i] = (l - 0.55).max(0.0) * alpha[i];
            }
            let glow = blur_wide(&hl, w, h, 0.0045 * w as f32);
            let mut fill = vec![0.0f32; 0];
            let fill_s = if on(P_FILL, true) { p(P_FILLS, 1.0) } else { 0.0 };
            if fill_s > 0.0 {
                let lum: Vec<f32> = (0..n).map(|i| (0.2126 * pl[0][i] + 0.7152 * pl[1][i] + 0.0722 * pl[2][i]) * alpha[i]).collect();
                fill = blur_wide(&lum, w, h, 0.03 * w as f32);
            }
            for i in 0..n {
                let mut g = glow[i] * 0.35 * amt;
                if fill_s > 0.0 { g += fill[i] * 0.025 * fill_s * amt.max(0.2); }
                for c in 0..3 { pl[c][i] += g * tint[c]; }
            }
        }

        // ---- MTF (per-channel gaussian, from the measured profiles) ----
        // MTF goes right before the grain: here, unless the grain is laid after the print
        if on(P_MTF, true) && !(on(P_GRAIN, true) && pi(P_GSTAGE, 0) == 1 && print_on) {
            apply_mtf(&mut pl, w, h, pi(P_MFMT, 0), layer_w, scale, p(P_MSTR, 1.0));
        }

        // ---- negative: log exposure, interlayer cross-talk, characteristic curve ----
        let sat = p(P_SAT, 0.0);
        let nl: [Lut; 3] = [0, 1, 2].map(|c| Lut::new(-7.0, 3.0, 4096, |e| neg_density(e, neg.gamma[c], neg.dmin[c], neg.dmax)));
        for i in 0..n {
            let le = [flog10(pl[0][i].max(1e-7)), flog10(pl[1][i].max(1e-7)), flog10(pl[2][i].max(1e-7))];
            let mean = (le[0] + le[1] + le[2]) / 3.0;
            let mut d = [0.0f32; 3];
            for c in 0..3 {
                let e = le[c] + neg.cross * (le[c] - mean);
                d[c] = nl[c].at(e);
            }
            if sat != 0.0 {
                // subtractive saturation on the image densities: greys stay, colours grow denser
                let id = [d[0] - neg.dmin[0], d[1] - neg.dmin[1], d[2] - neg.dmin[2]];
                let g = (id[0] + id[1] + id[2]) / 3.0;
                let k = if sat > 0.0 { 1.0 + sat * 0.8 } else { 1.0 + sat };
                for c in 0..3 { d[c] = neg.dmin[c] + (g + (id[c] - g) * k).max(0.0); }
            }
            for c in 0..3 { dens[c][i] = d[c]; }
        }
    } else {
        // Print Only: the input is a Cineon negative
        for c in 0..3 { for i in 0..n { dens[c][i] = d_from_cineon(pl[c][i]); } }
    }

    // ---- grain on the negative ----
    let grain_on = on(P_GRAIN, true);
    let grain_stage = pi(P_GSTAGE, 0);
    if grain_on && (grain_stage == 0 || !print_on) {
        let g = make_grain(w, h, p(P_GAMT, 1.0), pi(P_GFMT, 0), p(P_GSIZE, 1.0), on(P_GMATCH, true), layer_w, scale, fseed);
        let wl = Lut::new(0.0, 4.0, 1024, |id| 0.45 + 0.75 * (-((id - 0.9) * (id - 0.9)) / 0.5).exp()); // strongest in the mids
        for i in 0..n {
            for c in 0..3 {
                let k = wl.at(dens[c][i] - neg.dmin[c]);
                dens[c][i] += g[c][i] * k;
            }
        }
    }

    if !print_on {
        // Negative Only: Cineon out
        for i in 0..n {
            let a = alpha[i];
            for c in 0..3 { px[i * 4 + c] = cineon_from_d(dens[c][i]) * a; }
        }
        return 0;
    }

    // ---- printer lights + print ----
    // calibrate each channel so an 18% grey through the default negative prints neutral, display grey ~0.10
    let gray_d: [f32; 3] = {
        let le = (0.18f32 * 2f32.powf(neg.base_stops)).log10();
        [neg_density(le, neg.gamma[0], neg.dmin[0], neg.dmax),
         neg_density(le, neg.gamma[1], neg.dmin[1], neg.dmax),
         neg_density(le, neg.gamma[2], neg.dmin[2], neg.dmax)]
    };
    let range = prs.dmax - prs.dmin;
    let target = 1.3f32; // print image density over base for mid grey, before the white normalisation
    let pts = [p(P_PR, 0.0), p(P_PG, 0.0), p(P_PB, 0.0)];
    let pexp = p(P_PEXP, 0.0);
    let black = p(P_BLACK, 0.0);
    let mut kk = [0.0f32; 3]; let mut mm = [0.0f32; 3]; let mut off = [0.0f32; 3];
    for c in 0..3 {
        kk[c] = 4.0 * prs.gamma[c] / range;
        let xg = -gray_d[c];
        // x - m = -ln(range/target - 1)/k  ->  m = x + ln(range/target - 1)/k
        mm[c] = xg + (range / target - 1.0).ln() / kk[c];
        // printer points: 1 point = 0.025 log exposure; positive brightens (less print density)
        off[c] = -(pexp + pts[c]) * 0.025;
    }
    // scene white (1.0 linear) through the green record sets display white
    let white_g = {
        let d = neg_density(2f32.powf(neg.base_stops).log10(), neg.gamma[1], neg.dmin[1], neg.dmax);
        10f32.powf(-(print_density(-d, kk[1], mm[1], prs.dmin, prs.dmax) - prs.dmin))
    };
    let pl_lut: [Lut; 3] = [0, 1, 2].map(|c| Lut::new(-6.0, 2.0, 4096, |x| 10f32.powf(-(print_density(x, kk[c], mm[c], prs.dmin, prs.dmax) - prs.dmin)) / white_g));
    // flicker: per-frame print exposure wobble, strongest from the mids into the shadows, leaning to one side
    let (flick, lean) = if on(P_FLICK, false) {
        let mut r = Rng(h2(fseed, 0xf11c));
        (r.gauss() * 0.018 * p(P_FAMT, 1.0), (r.next() - 0.5) * 0.4)
    } else { (0.0, 0.0) };
    let mut out: [Vec<f32>; 3] = [vec![0.0; n], vec![0.0; n], vec![0.0; n]];
    for i in 0..n {
        let x_px = (i % w) as f32 / w as f32 - 0.5;
        for c in 0..3 {
            // Black Level: the printer lights pivot around the negative's blacks.
            // 0 pins them (no shift where the negative is thin), 1 is an exact log offset
            // everywhere, above 1 moves the blacks further than the rest.
            let id = dens[c][i] - neg.dmin[c];
            let wb = (1.0 - id / 0.6).clamp(0.0, 1.0); // 1 at the negative's black, 0 from 0.6 D up
            let lights = off[c] * (1.0 + (black - 1.0) * wb);
            let x = -dens[c][i] + lights + prs.tint[c];
            let mut l = pl_lut[c].at(x);
            if flick != 0.0 {
                let wgt = (1.0 - l.min(1.0).sqrt()) * (1.0 + lean * x_px);
                let y = -flick * wgt * 2.302585;
                l *= 1.0 + y + 0.5 * y * y;
            }
            out[c][i] = l;
        }
    }

    // ---- grain after the print ----
    if grain_on && grain_stage == 1 {
        if on(P_MTF, true) { apply_mtf(&mut out, w, h, pi(P_MFMT, 0), layer_w, scale, p(P_MSTR, 1.0)); }
        let g = make_grain(w, h, p(P_GAMT, 1.0), pi(P_GFMT, 0), p(P_GSIZE, 1.0), on(P_GMATCH, true), layer_w, scale, fseed);
        for i in 0..n {
            for c in 0..3 {
                let l = out[c][i];
                let q = l.clamp(0.0, 1.0).sqrt();
                let k = 0.4 + 3.2 * q * (1.0 - q);
                let y = -g[c][i] * 1.6 * k * 2.302585;
                out[c][i] = l * (1.0 + y + 0.5 * y * y);
            }
        }
    }

    // ---- output display + re-premultiply ----
    let el = Lut::new(0.0, 1.0, 4096, |l| encode(l, out_mode));
    for i in 0..n {
        let a = alpha[i];
        for c in 0..3 {
            let l = out[c][i];
            px[i * 4 + c] = if l <= 1.0 { el.at(l) } else { encode(l, out_mode) } * a;
        }
    }
    0
}

fn stamp(mask: &mut [f32], w: usize, h: usize, cx: f32, cy: f32, rad: f32, s: f32) {
    let rad = rad.max(0.35);
    let r = (rad * 2.5).ceil() as i32;
    let (ix, iy) = (cx as i32, cy as i32);
    for y in (iy - r).max(0)..(iy + r + 1).min(h as i32) {
        for x in (ix - r).max(0)..(ix + r + 1).min(w as i32) {
            let dx = x as f32 + 0.5 - cx; let dy = y as f32 + 0.5 - cy;
            let v = s * (-(dx * dx + dy * dy) / (2.0 * rad * rad)).exp();
            let m = &mut mask[y as usize * w + x as usize];
            if v > *m { *m = v; }
        }
    }
}

fn apply_mtf(pl: &mut [Vec<f32>; 3], w: usize, h: usize, fmt: usize, layer_w: f32, scale: f32, strength: f32) {
    if strength <= 0.0 { return; }
    let (sig, refw) = mtf_sigma(fmt, layer_w);
    for c in 0..3 {
        // sigma_runtime = sigma * runtime_width / reference_width, in layer px; then to buffer px
        let s = sig[c] * layer_w / refw * scale;
        if strength >= 1.0 {
            blur_gauss(&mut pl[c], w, h, s);
        } else {
            let orig = pl[c].clone();
            blur_gauss(&mut pl[c], w, h, s);
            for (v, o) in pl[c].iter_mut().zip(orig.iter()) { *v = o + (*v - o) * strength; }
        }
    }
}

/// temporal grain in density units, per channel (partly shared between layers)
fn make_grain(w: usize, h: usize, amount: f32, fmt: usize, size: f32, match_tl: bool, layer_w: f32, scale: f32, fseed: u32) -> [Vec<f32>; 3] {
    let n = w * h;
    let (base_amp, base_sigma) = if fmt == 0 { (0.030f32, 0.55f32) } else { (0.055f32, 1.10f32) };
    // grain size in layer px: relative to the frame when matching the timeline, else native 4K px
    let res_k = if match_tl { layer_w / 1920.0 } else { (layer_w / 3840.0).max(1.0) * 2.0 };
    let mut shared = vec![0.0f32; n];
    for i in 0..n { shared[i] = gauss(h2(i as u32, fseed ^ 0x5a5a)); }
    let mut g: [Vec<f32>; 3] = [vec![0.0; n], vec![0.0; n], vec![0.0; n]];
    let layer_sizes = [1.0f32, 0.9, 1.3];
    let mut sh_blur = shared.clone();
    let s_sh = base_sigma * size * res_k * scale;
    blur_gauss(&mut sh_blur, w, h, s_sh);
    let norm_sh = blur_norm(s_sh);
    for c in 0..3 {
        let mut v: Vec<f32> = (0..n).map(|i| gauss(h2(i as u32, fseed ^ (0x1000 + c as u32 * 0x3c6ef372)))).collect();
        let s = base_sigma * size * res_k * layer_sizes[c] * scale;
        blur_gauss(&mut v, w, h, s);
        let norm = blur_norm(s);
        for i in 0..n {
            g[c][i] = (0.55 * v[i] * norm + 0.45 * sh_blur[i] * norm_sh) * base_amp * amount;
        }
    }
    g
}
/// 1 / std of white noise after the 2-D gaussian blur, so amplitude is independent of size
fn blur_norm(sigma: f32) -> f32 {
    if sigma < 0.05 { return 1.0; }
    let k = gaussian_kernel(sigma);
    let s1: f32 = k.iter().map(|v| v * v).sum();
    1.0 / s1 // (sum w^2)^2 for 2-D, sqrt -> sum w^2
}
