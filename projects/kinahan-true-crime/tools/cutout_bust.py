"""P05's bust: Christy Kinahan Sr cut out of the high-res conference photo (clippings/christy_raw/c06.img, 3333x2498)
with rembg's isnet-general-use model (the person model let the screen behind his head through), cropped to head and shoulders. This is the one baked step in P05 (footage prep, as the
screenshots are); the black and white, contrast, camera and depth of field are all done in EffectCraft.
Writes media/bust_christy.png (RGBA)."""
from PIL import Image
from rembg import remove, new_session
im = Image.open('clippings/christy_raw/c06.img').convert('RGB')
crop = im.crop((1100, 0, 3333, 2400))          # head and shoulders, down to mid-chest
cut = remove(crop, session=new_session('isnet-general-use'), alpha_matting=True,
             alpha_matting_foreground_threshold=240, alpha_matting_background_threshold=15, alpha_matting_erode_size=12)
bbox = cut.getbbox()
cut = cut.crop(bbox)
cut.save('media/bust_christy.png')
print('ok', cut.size, bbox)
