"""RGB subpixel mask for the whole film (main comp, over P01-P03): 1080x1920, 6 px pixel pitch, three 2 px R/G/B bars
with a dark gap row, so the OLED grid reads clearly at frame size (matt: the OLED should dominate). Writes
media/oled_mask_global_1080x1920.png."""
import numpy as np
from PIL import Image
W, H, P = 1080, 1920, 6
x = np.arange(W) % P
y = np.arange(H) % P
# soft bars (matt: the hard R/G/B grid was too dark): each bar is its colour at full with the other two at 90, the gap
# row light grey, so the grid costs about 40% of the light instead of two thirds and a gentle Levels lift brings it back
m = np.full((H, W, 3), 90, np.uint8)
for c in range(3):
    m[:, (x // 2) == c, c] = 255
m[y == P - 1, :, :] = 150
Image.fromarray(m).save('media/oled_mask_global_1080x1920.png')
print('ok')
