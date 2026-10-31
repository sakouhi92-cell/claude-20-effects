"""infinite-zoom: the video holds a small window with the same video, which holds a window... the camera keeps zooming in (seamless loop)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
S = 0.3                                              # window size vs. screen
WX, WY = 640, 190                                    # window top-left (beige wall, clear of my face)
# similarity: screen -> window is p' = S*p + B; its fixed point is the zoom centre
B = np.array([WX, WY], np.float32)
FIX = B / (1 - S)
BORDER = 7
LEVELS = 4


def fx(t):
    F, _ = C.get(t)
    pop = spring(t - 0.2, 1.5, 5.0)
    u = max(0.0, t - 0.8) * 0.42                     # window levels per second
    z = (1 / S) ** (u % 1)                           # zoom inside one level
    img = np.zeros((H, W, 3), np.float32)
    for k in range(LEVELS):                          # level k is the video scaled by S^k, then zoomed by z
        sk = z * S ** k
        off = FIX - FIX * sk                         # level k image = sk * p + off (in screen coords)
        if k == 0:
            img = cv2.warpAffine(F, np.float32([[sk, 0, off[0]], [0, sk, off[1]]]), (W, H), borderMode=cv2.BORDER_REFLECT)
            continue
        # window that holds level k, in screen coords
        sp = z * S ** (k - 1); op = FIX - FIX * sp
        x0, y0 = op[0] + sp * WX, op[1] + sp * WY
        ww, wh = sp * W * S, sp * H * S
        if u == 0 and k > 1:
            break
        if k == 1 and u == 0:                        # first window pops in
            cxw, cyw = x0 + ww / 2, y0 + wh / 2
            ww, wh = ww * pop, wh * pop; x0, y0 = cxw - ww / 2, cyw - wh / 2
        if ww < 3:
            break
        x0i, y0i, wi, hi = int(x0), int(y0), max(2, int(ww)), max(2, int(wh))
        inner = cv2.resize(F, (wi, hi), interpolation=cv2.INTER_AREA if wi < W else cv2.INTER_LINEAR)
        b = max(1, int(BORDER * sp))
        sh = np.zeros((H, W), np.float32); cv2.rectangle(sh, (x0i, y0i), (x0i + wi, y0i + hi), 1.0, -1)
        img = shadow(img, sh, max(2, 18 * sp), 0.5, int(10 * sp))
        paste_rgba(img, np.dstack([np.zeros((hi + 2 * b, wi + 2 * b, 3), np.float32) + GOLD,
                                   rounded_mask(wi + 2 * b, hi + 2 * b, 10 * sp)]), x0i - b, y0i - b)
        paste_rgba(img, np.dstack([inner, rounded_mask(wi, hi, 8 * sp)]), x0i, y0i)
    return img


render(fx, a.out, a.dur)
