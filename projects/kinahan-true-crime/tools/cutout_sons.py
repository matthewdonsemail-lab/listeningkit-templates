"""P08's busts of the sons, cut out as P05's was (rembg isnet-general-use, alpha matting), cropped to their bounding box.
Christy Sr's is P05's media/bust_christy.png (tools/cutout_bust.py).

- Daniel Kinahan: clippings/mtk/mtk_photo3.jpg (the blue hoodie press photo, already cropped to him).
- Christopher Kinahan Jr: clippings/sons/Christopher-Kinahan-Jr.jpg (US State Department reward page photo, 389x479).

    py -3.12 projects/kinahan-true-crime/tools/cutout_sons.py      (from the repo root)

Writes media/bust_daniel.png and media/bust_christy_jr.png (RGBA).
"""
import os
from PIL import Image
from rembg import remove, new_session

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION = new_session('isnet-general-use')
for src, out in [("clippings/mtk/mtk_photo3.jpg", "bust_daniel.png"),
                 ("clippings/sons/Christopher-Kinahan-Jr.jpg", "bust_christy_jr.png")]:
    im = Image.open(os.path.join(HERE, src)).convert('RGB')
    cut = remove(im, session=SESSION, alpha_matting=True, alpha_matting_foreground_threshold=240,
                 alpha_matting_background_threshold=15, alpha_matting_erode_size=8)
    cut = cut.crop(cut.getbbox())
    cut.save(os.path.join(HERE, "media", out))
    print(out, cut.size)
