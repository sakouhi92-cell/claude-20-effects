"""liquid-glass: a small glass drop appears, wobbles and stretches like liquid into a frosted glass panel with text."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args([(("--line1",), dict(default="ما فما حتى برنامج")), (("--line2",), dict(default="كلّو بالكود · 20 تأثير"))])
C = Clip(a.clip, a.matte)
CX, CY = 540, 1440
HX, HY, RAD = 430, 175, 64                           # final panel half size + corner radius
BX0, BY0, BW, BH = CX - 520, CY - 280, 1040, 560     # work box
yy, xx = np.mgrid[BY0:BY0 + BH, BX0:BX0 + BW].astype(np.float32)
DX, DY = xx - CX, yy - CY
ANG = np.arctan2(DY, DX)

txt = Image.new("RGBA", (2 * HX, 2 * HY), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
draw_text(d, (HX, HY - 40), a.line1, 92, GOLD_RGB, "Black", "mm")
draw_text(d, (HX, HY + 75), a.line2, 46, WHITE_RGB, "Bold", "mm")
TXT = pil_to_rgba(txt)


def sdf_box(px, py, hx, hy, r):
    qx, qy = np.abs(px) - hx + r, np.abs(py) - hy + r
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r


def fx(t):
    F, _ = C.get(t)
    img = F.copy()
    drop = spring(t - 0.35, 2.4, 6.0) * 95           # the drop
    if drop <= 0.5:
        return img
    sx, sy = spring(t - 1.0, 1.6, 4.2), spring(t - 1.12, 1.9, 4.0)  # x and y stretch out of phase -> jelly
    hx, hy = lerp(drop, HX, sx), lerp(drop, HY, sy)
    r = lerp(drop, RAD, ease_inout((t - 1.0) / 0.6))
    hy, r = max(hy, 4), min(r, hx, hy)
    wob = 1 + 0.07 * np.sin(3 * ANG + 10 * t) * math.exp(-2.5 * max(0, t - 0.4)) * (1 - ease_inout((t - 1.0) / 0.7))
    sd = sdf_box(DX / wob, DY / wob, hx, hy, r)
    m = np.clip(0.5 - sd / 1.5, 0, 1)
    if m.max() == 0:
        return img
    gy, gx = np.gradient(sd)
    inner = np.clip(-sd, 0, None)
    disp = 38 * np.exp(-inner / 22)                  # refraction strongest near the rim
    mx = (xx - gx * disp).astype(np.float32); my = (yy - gy * disp).astype(np.float32)
    refr = cv2.remap(F, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    frost = cv2.GaussianBlur(refr, (0, 0), 14)
    glass = np.clip(frost * 0.82 + 0.10, 0, 1)
    light = np.clip(-(gx * 0.6 + gy * 0.8), 0, 1)    # rim lit from the top
    rim = np.exp(-inner / 2.5)[..., None] * (0.35 + 0.65 * light[..., None])
    glass = np.clip(glass + rim * 0.75 - np.exp(-inner / 10)[..., None] * 0.06, 0, 1)
    region = img[BY0:BY0 + BH, BX0:BX0 + BW]
    sh = np.roll(cv2.GaussianBlur(m, (0, 0), 24), 26, 0)[..., None]
    region = region * (1 - sh * 0.4)
    img[BY0:BY0 + BH, BX0:BX0 + BW] = over(region, glass, m[..., None])
    ta = ease_out((t - 1.7) / 0.5)
    if ta > 0:
        place(img, TXT, CX, CY + 20 * (1 - ta), 1.0, 0, ta)
    return img


render(fx, a.out, a.dur)
