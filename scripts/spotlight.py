"""spotlight: the screen goes dark, a round stage light searches the frame, then locks on me and opens up a bit."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
SRC = np.array([540.0, -250.0])                       # the lamp, above the frame
rng = np.random.default_rng(9)
DUST = rng.uniform([0, 0], [W, H], (90, 2)); DSPD = rng.uniform(10, 40, 90)


def fx(t):
    F, _ = C.get(t)
    hx, hy, fh = C.head(t)
    dark = ease_out(t / 0.5)
    search = np.array([540 + 360 * math.sin(1.9 * t + 0.6), 950 + 480 * math.sin(1.25 * t + 2.0)])
    lock = ease_inout((t - 2.0) / 0.8)
    c = search * (1 - lock) + np.array([hx, hy + 0.45 * fh]) * lock
    r = lerp(230, 230 + 190 * spring(t - 2.8, 1.4, 4.0), 1.0 if t > 2.8 else 0.0)
    d = np.sqrt(((xx - c[0]) / r) ** 2 + ((yy - c[1]) / (r * 1.12)) ** 2)
    spot = np.clip((1.0 - d) / 0.18, 0, 1)[..., None]
    lit = np.clip(F * np.array([0.92, 1.02, 1.12], np.float32) * 1.08, 0, 1)
    img = F * (1 - 0.9 * dark)
    img = over(img, lit, spot * dark)
    # beam from the lamp to the spot
    beam = np.zeros((H, W), np.float32)
    perp = np.array([1.0, 0.0])
    tri = np.array([SRC - perp * 40, SRC + perp * 40, c + perp * r, c - perp * r], np.int32)
    cv2.fillConvexPoly(beam, tri, 1.0, cv2.LINE_AA)
    beam = cv2.GaussianBlur(beam, (0, 0), 30) * (yy / H * 0.6 + 0.2)
    for p, s in zip(DUST, DSPD):                      # dust in the light
        q = (int(p[0] + 20 * math.sin(t + p[1])), int((p[1] - s * t) % H))
        cv2.circle(beam, q, 2, 0.8, -1, cv2.LINE_AA)
    img = np.clip(img + beam[..., None] * (GOLD * 0.25 + 0.08) * dark, 0, 1)
    flash = math.exp(-10 * max(0, t - 2.8)) * (t > 2.8)
    return np.clip(img + spot * flash * 0.15, 0, 1)


render(fx, a.out, a.dur)
