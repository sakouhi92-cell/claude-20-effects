"""magnifying-lens: a glass lens with a gold rim slides over me; inside it the picture is x1.6 with a soft fisheye at the edge."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
R, MAG, RIM = 210, 1.6, 20

# lens frame (rim + handle) drawn once
S = 2 * (R + RIM) + 420
frame = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(frame)
c0 = (R + RIM, R + RIM)
hx0, hy0 = c0[0] + (R + RIM - 6) * 0.707, c0[1] + (R + RIM - 6) * 0.707
L = 330
poly = [(hx0 - 26 * 0.707, hy0 + 26 * 0.707), (hx0 + 26 * 0.707, hy0 - 26 * 0.707),
        (hx0 + 26 * 0.707 + L * 0.707, hy0 - 26 * 0.707 + L * 0.707), (hx0 - 26 * 0.707 + L * 0.707, hy0 + 26 * 0.707 + L * 0.707)]
d.polygon(poly, fill=INK_RGB + (255,))
b0 = 0.25
band = [(lerp(poly[0][0], poly[3][0], b0), lerp(poly[0][1], poly[3][1], b0)), (lerp(poly[1][0], poly[2][0], b0), lerp(poly[1][1], poly[2][1], b0)),
        (lerp(poly[1][0], poly[2][0], b0 + 0.08), lerp(poly[1][1], poly[2][1], b0 + 0.08)), (lerp(poly[0][0], poly[3][0], b0 + 0.08), lerp(poly[0][1], poly[3][1], b0 + 0.08))]
d.polygon(band, fill=GOLD_RGB + (255,))
for k in range(RIM):  # rim: dark gold outside -> bright gold inside
    col = tuple(int(lerp(v * 0.55, v, k / RIM)) for v in GOLD_RGB)
    d.ellipse((c0[0] - R - RIM + k, c0[1] - R - RIM + k, c0[0] + R + RIM - k, c0[1] + R + RIM - k), outline=col + (255,), width=2)
d.arc((c0[0] - R + 14, c0[1] - R + 14, c0[0] + R - 14, c0[1] + R - 14), 200, 250, fill=(255, 255, 255, 200), width=10)  # glint
LENS_FRAME = pil_to_rgba(frame)

yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
rr = np.sqrt(xx ** 2 + yy ** 2) / R
INSIDE = (rr < 1).astype(np.float32)
INSIDE = cv2.GaussianBlur(INSIDE, (0, 0), 1.2)[..., None]
k = (1 + 0.35 * rr ** 2) / MAG                       # fisheye: less zoom toward the rim


def fx(t):
    F, _ = C.get(t)
    hx, hy, fh = C.head(t)
    e = ease_out((t - 0.3) / 2.2)
    cx = lerp(-R - 40, hx + 30, e) + 25 * math.sin(t * 1.7) * e
    cy = lerp(hy + 520, hy - 10, e) + 18 * math.cos(t * 1.3) * e - 120 * math.sin(math.pi * e)  # small arc
    img = F.copy()
    # drop shadow of the lens
    sh = np.zeros((H, W), np.float32)
    cv2.circle(sh, (int(cx + 30), int(cy + 40)), R + RIM, 1.0, -1, cv2.LINE_AA)
    img = shadow(img, sh, 25, 0.45, 0)
    mx = (cx + xx * k).astype(np.float32); my = (cy + yy * k).astype(np.float32)
    zoom = cv2.remap(F, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    zoom = np.clip(zoom * 1.04 + 0.02, 0, 1)            # glass is a touch brighter
    x0, y0 = int(cx - R), int(cy - R)
    paste_rgba(img, np.dstack([zoom, INSIDE]), x0, y0)
    paste_rgba(img, LENS_FRAME, cx - R - RIM, cy - R - RIM)
    return img


render(fx, a.out, a.dur)
