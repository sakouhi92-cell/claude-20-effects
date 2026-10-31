"""tile-tunnel: my video waits at the end of a tunnel of black/beige/gold tiles; the camera flies down it until the video fills the screen."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
F0 = 540.0                                           # depth 1 cross-section == full screen
HW, HH = 1.0, H / W
NX, NY = 4, 7
ZV = 7.0                                             # the video is the far wall
rng = np.random.default_rng(2)
LIT = rng.random((16, 4, 8)) < 0.15
TILE = [INK * 1.3, BEIGE * 0.32, INK * 0.8]


def proj(x, y, z, cam):
    d = z - cam
    return (W / 2 + x * F0 / d, H / 2 + y * F0 / d)


def quads(z0, z1, cam):
    for k in range(NX):
        xa, xb = -HW + 2 * HW * k / NX, -HW + 2 * HW * (k + 1) / NX
        for wall, y in ((0, -HH), (1, HH)):
            yield wall, k, [proj(xa, y, z0, cam), proj(xb, y, z0, cam), proj(xb, y, z1, cam), proj(xa, y, z1, cam)]
    for k in range(NY):
        ya, yb = -HH + 2 * HH * k / NY, -HH + 2 * HH * (k + 1) / NY
        for wall, x in ((2, -HW), (3, HW)):
            yield wall, k, [proj(x, ya, z0, cam), proj(x, yb, z0, cam), proj(x, yb, z1, cam), proj(x, ya, z1, cam)]


def fx(t):
    F, _ = C.get(t)
    cam = (ZV - 1) * ease_inout((t - 0.4) / 3.6)
    img = np.zeros((H, W, 3), np.float32)
    vq = [proj(-HW, -HH, ZV, cam), proj(HW, -HH, ZV, cam), proj(HW, HH, ZV, cam), proj(-HW, HH, ZV, cam)]
    warp_quad(img, F, vq)
    if cam >= ZV - 1 - 1e-3:
        return img
    lines = np.zeros((H, W, 3), np.float32)
    for i in range(int(ZV) - 1, -1, -1):
        z0, z1 = float(i), float(i + 1)
        if z1 - cam < 0.3:
            continue
        z0 = max(z0, cam + 0.3)
        fog = 0.35 + 0.65 * math.exp(-0.25 * (z0 - cam))
        for wall, k, pts in quads(z0, z1, cam):
            p = np.array(pts, np.int32)
            col = GOLD * 0.45 if LIT[i % 16, wall, k % 8] else TILE[(i + k + wall) % 3]
            cv2.fillConvexPoly(img, p, (col * fog).tolist(), cv2.LINE_AA)
            cv2.polylines(lines, [p], True, (GOLD * fog).tolist(), 2, cv2.LINE_AA)
    cv2.polylines(lines, [np.array(vq, np.int32)], True, GOLD.tolist(), 4, cv2.LINE_AA)  # gold frame around the video
    return np.clip(img * (lines.max(2, keepdims=True) < 0.05) + glow(lines, 5, 0.7), 0, 1)


render(fx, a.out, a.dur)
