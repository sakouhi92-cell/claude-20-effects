"""head-pop-out: the video sits in a gold frame; my head springs up out of the top of the frame (overshoot, bounce, settle)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
X0, X1, Y0, Y1, B = 100, 980, 840, 1810, 22
SC, LIFT = 0.85, H - Y1                               # content scale, shifted so its bottom sits on the frame bottom
T_POP = 1.0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
INNER = rounded_mask(X1 - X0, Y1 - Y0, 26)
OUTER = rounded_mask(X1 - X0 + 2 * B, Y1 - Y0 + 2 * B, 40)
ABOVE = ((yy < Y0 + 6) & (xx > X0 - B) & (xx < X1 + B)).astype(np.float32)[..., None]
TITLE = text_rgba("هوب! خرجت من الإطار", 96, GOLD_RGB, "Black", glow_px=6)
BG = INK + GOLD * 0.07 * np.exp(-(((xx - 540) / 700) ** 2 + ((yy - 900) / 600) ** 2))[..., None]


def fx(t):
    F, A = C.get(t)
    hx, hy, fh = C.head(t)
    k = spring(t - T_POP, 2.3, 3.4)                   # bouncy
    s = SC * (1 + 0.27 * k)                           # grow from the frame bottom: head jumps up, no gap below
    M = np.float32([[s, 0, 540 - 540 * s], [0, s, Y1 - H * s]])
    f = cv2.warpAffine(F, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    al = cv2.warpAffine(A, M, (W, H))[..., None]
    img = BG.copy()
    frame = np.zeros((H, W, 1), np.float32); frame[Y0 - B:Y1 + B, X0 - B:X1 + B] = OUTER
    img = shadow(img, frame, 30, 0.6, 24)
    img = over(img, GOLD * np.ones_like(img), frame)
    inner = np.zeros((H, W, 1), np.float32); inner[Y0:Y1, X0:X1] = INNER
    img = over(img, f, inner)
    if k > 0:
        img = shadow(img, al * ABOVE, 14, 0.4, 12)
        img = over(img, f, al * ABOVE)
        hp = (hx * s + 540 - 540 * s, (hy - 0.7 * fh) * s + Y1 - H * s)
        burst = clamp(1 - (t - T_POP - 0.1) / 0.45)  # little gold "pop" lines
        if 0 < burst < 1:
            lay = np.zeros((H, W, 3), np.float32)
            for i in range(9):
                ang = math.pi + (i + 0.5) / 9 * math.pi
                r0, r1 = 0.5 * fh + 120 * (1 - burst), 0.5 * fh + 120 * (1 - burst) + 70 * burst
                p0 = (int(hp[0] + r0 * math.cos(ang)), int(hp[1] + 60 + r0 * math.sin(ang)))
                p1 = (int(hp[0] + r1 * math.cos(ang)), int(hp[1] + 60 + r1 * math.sin(ang)))
                cv2.line(lay, p0, p1, GOLD.tolist(), 9, cv2.LINE_AA)
            img = np.clip(img + glow(lay, 4, 0.6), 0, 1)
        place(img, TITLE, 540, 400, spring(t - T_POP - 0.25, 2.0, 4.5))
    return img


render(fx, a.out, a.dur)
