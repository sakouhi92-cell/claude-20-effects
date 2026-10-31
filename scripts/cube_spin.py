"""cube-spin: the video is one face of a 3D cube; it turns 90° to a gold title card, then 90° again to another shot."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte); C2 = Clip(a.alt, a.alt_matte) if a.alt else C

title = Image.new("RGB", (W, H), INK_RGB)
d = ImageDraw.Draw(title)
for r in range(700, 0, -20):  # soft gold glow in the middle
    c = int(17 + 30 * (1 - r / 700))
    d.ellipse((540 - r, 960 - r, 540 + r, 960 + r), fill=(c + 8, c, 17))
draw_text(d, (540, 760), "20", 380, GOLD_RGB, "Black", "mm")
draw_text(d, (540, 1010), "تأثير", 150, WHITE_RGB, "Black", "mm")
draw_text(d, (540, 1180), "بالكود برك · ما فما حتى برنامج", 54, GOLD_RGB, "Bold", "mm")
draw_text(d, (540, 1720), HANDLE.upper(), 40, (150, 150, 150), "ExtraBold", "mm")
TITLE = np.asarray(title, np.float32)[..., ::-1] / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = INK + (GOLD * 0.12) * np.exp(-(((xx - 540) / 700) ** 2 + ((yy - 1500) / 500) ** 2))[..., None]


def faces(t):
    return [C.get(t)[0], TITLE, C2.get(t)[0], TITLE]


def fx(t):
    p1, p2 = ease_inout((t - 1.0) / 0.9), ease_inout((t - 2.8) / 0.9)
    theta = (p1 + p2) * math.pi / 2
    bump = math.sin(math.pi * p1) + math.sin(math.pi * p2)
    D = 2000 + 1500 * bump                           # camera pulls back while it turns
    zc = D + W / 2
    img = BG.copy()
    if theta == 0 or theta == math.pi / 2 or theta == math.pi:
        k = int(round(theta / (math.pi / 2)))
        return faces(t)[k].copy()
    vis = []
    for k, face in enumerate(faces(t)):
        ang = k * math.pi / 2 - theta
        if math.cos(ang) <= 0.01:
            continue
        cx, cz = math.sin(ang) * W / 2, zc - math.cos(ang) * W / 2
        tx, tz = math.cos(ang), math.sin(ang)
        quad = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            X, Y, Z = cx + sx * tx * W / 2, sy * H / 2, cz + sx * tz * W / 2
            quad.append((W / 2 + X * D / Z, H / 2 + Y * D / Z))
        vis.append((cz, face * (0.45 + 0.55 * math.cos(ang)), quad))
    for _, face, quad in sorted(vis, key=lambda v: -v[0]):
        warp_quad(img, face, quad)
    return img


render(fx, a.out, a.dur)
