"""Crops each place's own photo out of the Google Maps side panel (clippings/maps/<src>.png, 2x) for P03's floating
photos: six crops (a wide, the rest details) so each card can be surrounded with them. Writes
media/photo_<card>_<a-f>.png. Tasha's uses the Dubai skyline (the article doesn't say which branch); Lancet has
no photo (its Maps page is a list of labs)."""
from PIL import Image
SRC = {'hyatt': 'hyatt', 'aurea': 'aurea', 'tehuelche': 'tehuelche', 'trickyricky': 'trickyricky', 'dubai': 'dubai',
       'hongkong': 'hongkong'}
# x0, y0, x1, y1 in the 2x screenshot; all clear of the price tag (bottom right, x > 800 and y > 330)
CROPS = {'a': (160, 140, 800, 490), 'b': (420, 200, 780, 490), 'c': (160, 140, 460, 400), 'd': (500, 140, 960, 330),
         'e': (200, 300, 620, 490), 'f': (600, 150, 900, 320)}
for card, src in SRC.items():
    im = Image.open(f'clippings/maps/{src}.png').convert('RGB')
    for ab, box in CROPS.items():
        im.crop(box).save(f'media/photo_{card}_{ab}.png')
    print(card)
