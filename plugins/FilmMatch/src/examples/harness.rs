// native harness: harness <in.rgbaf32> <w> <h> <out.rgbaf32> <time> [slot=value ...]
// params default to the manifest defaults; slots are the flattened param indices.
use std::io::{Read, Write};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (w, h): (usize, usize) = (a[2].parse().unwrap(), a[3].parse().unwrap());
    let mut buf = Vec::new();
    std::fs::File::open(&a[1]).unwrap().read_to_end(&mut buf).unwrap();
    let mut px: Vec<f32> = buf.iter().map(|&b| b as f32 / 255.0).collect();
    let mut p: Vec<f64> = vec![0.,1.,0.,0.,1.,0.,0.,1.,0.,0.,0.,0.,0.,1.,0.,1.,1.,1.,0.,1.,0.,1.,1.,1.,1.,0.5,1.,1.,0.,2.,0.,1.,0.,0.,1.,0.];
    for kv in &a[6..] { let mut s = kv.split('='); let i: usize = s.next().unwrap().parse().unwrap(); p[i] = s.next().unwrap().parse().unwrap(); }
    let t = std::time::Instant::now();
    filmmatch::render(&mut px, w, h, &p, a[5].parse().unwrap(), 1.0);
    eprintln!("render {:?}", t.elapsed());
    let mut o = std::fs::File::create(&a[4]).unwrap();
    let b: Vec<u8> = px.iter().map(|v| (v.clamp(0.0, 1.0) * 255.0 + 0.5) as u8).collect(); o.write_all(&b).unwrap();
}
