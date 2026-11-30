"""RGB subpixel mask for P02's OLED screen: 4800x2700, 3 px pixel pitch (matt wanted close-ups on single words, 6 px broke the letters into blocks), each pixel three 1 px R/G/B bars with a
1 px dark row under it. Goes over the screen comp in Multiply. Writes media/oled_mask_4800x2700.png."""
import numpy as np
from PIL import Image
W, H, P = 4800, 2700, 3
x = np.arange(W) % P
y = np.arange(H) % P
m = np.zeros((H, W, 3), np.uint8)
for c in range(3):
    m[:, x == c, c] = 255
m[y == P - 1, :, :] = 40  # dark gap row
Image.fromarray(m).save('media/oled_mask_4800x2700.png')
print('ok')
