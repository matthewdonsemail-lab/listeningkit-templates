"""White outline round each article screenshot for the P11 map panels (matt): clippings/articles/<name>.png ->
clippings/articles/<name>_framed.png, the page inside a solid white frame.
    py tools/frame_articles.py name [name ...]
"""
import sys
from PIL import Image, ImageOps

FRAME = 40          # px at the screenshot's 2x scale (about 5 px in a panel)
for name in sys.argv[1:]:
    im = Image.open(f'clippings/articles/{name}.png').convert('RGB')
    ImageOps.expand(im, border=FRAME, fill='white').save(f'clippings/articles/{name}_framed.png')
    print(name)
