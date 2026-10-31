"""ribbon-wrap: a gold 3D ribbon unrolls around my body; words run along it. Back half behind me, front half in front."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args([(("--text",), dict(default=(HANDLE.upper() + " • " if HANDLE else "") + "20 EFFETS • 0 LOGICIEL • "))]); C = Clip(a.clip, a.matte)
RX, RY, PITCH, BAND = 470, 70, -26, 70               # helix radius, tilt, rise per radian, band height
TURNS = 2 * math.pi * 1.7
CHARS = [text_rgba(ch, 46, INK_RGB, "Black") if ch != " " else None for ch in a.text]
GOLD_DARK = GOLD * 0.55


def curve(th, cx, cy, spin):
    ang = th + spin
    return cx + RX * math.cos(ang), cy + RY * math.sin(ang) + PITCH * th, math.sin(ang)


def fx(t):
    F, A = C.get(t)
    hx, hy, fh = C.head(t)
    cx, cy = hx, hy + 1.75 * fh
    grow = ease_out((t - 0.3) / 1.4) * TURNS
    spin = 0.35 * t
    back, front = F.copy(), np.zeros((H, W, 4), np.float32)
    ths = np.arange(0, grow, 0.03)
    for th0, th1 in zip(ths[:-1], ths[1:]):
        x0, y0, d0 = curve(th0, cx, cy, spin); x1, y1, d1 = curve(th1, cx, cy, spin)
        h0, h1 = BAND * (1 + 0.15 * d0) / 2, BAND * (1 + 0.15 * d1) / 2
        quad = np.array([(x0, y0 - h0), (x1 + 0.6, y1 - h1), (x1 + 0.6, y1 + h1), (x0, y0 + h0)], np.int32)
        facing = abs(math.cos(th0 + spin))
        if d0 > 0:   # outside of the band, lit
            col = GOLD * (0.75 + 0.35 * (1 - facing))
            cv2.fillConvexPoly(front, quad, (*np.clip(col, 0, 1).tolist(), 1.0), cv2.LINE_AA)
        else:        # inside of the band, darker, behind me
            cv2.fillConvexPoly(back, quad, (GOLD_DARK * (0.7 + 0.3 * (1 - facing))).tolist(), cv2.LINE_AA)
    # words scroll along the front of the ribbon
    L = len(a.text)
    for i, ch in enumerate(CHARS):
        if ch is None:
            continue
        for rep in range(3):
            # on the front, larger angle = further left, so later letters get a smaller angle (reads left -> right)
            th = (1.1 * t - (i - rep * L) * 0.085) % TURNS
            if th > grow:
                continue
            x, y, dep = curve(th, cx, cy, spin)
            if dep < 0.2:
                continue
            x2, y2, _ = curve(th - 0.01, cx, cy, spin)
            rot = -math.degrees(math.atan2(y2 - y, x2 - x))
            sq = max(0.2, abs(math.sin(th + spin)))
            g = cv2.resize(ch, (max(2, int(ch.shape[1] * sq)), ch.shape[0]))
            place(front, g, x, y, 1 + 0.15 * dep, rot)
    img = over(back, F, A)
    img = shadow(img, front[..., 3:], 10, 0.35, 10)
    return flatten(img, front)


render(fx, a.out, a.dur)
