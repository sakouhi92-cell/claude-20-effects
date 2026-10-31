"""title-orbit: a gold title spins around my head like a ring; behind the head at the top, in front of it at the bottom."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args([(("--text",), dict(default=(HANDLE.upper() + " • " if HANDLE else "") + "20 EFFETS • 0 LOGICIEL • "))]); C = Clip(a.clip, a.matte)
CHARS = [text_rgba(ch, 62, GOLD_RGB, "Black", glow_px=3) if ch != " " else None for ch in a.text]
STEP = 2 * math.pi / len(a.text)
TILT = math.radians(-7)


def ring_pt(cx, cy, rx, ry, th):
    x, y = rx * math.cos(th), ry * math.sin(th)
    return cx + x * math.cos(TILT) - y * math.sin(TILT), cy + x * math.sin(TILT) + y * math.cos(TILT)


def fx(t):
    F, A = C.get(t)
    hx, hy, fh = C.head(t)
    s = spring(t - 0.3, 1.6, 4.5)                    # ring springs open
    rx, ry = 0.95 * fh * s, 0.2 * fh * s
    cy = hy - 0.62 * fh                              # around the top of my head
    th0 = -1.4 * t
    back, front = F.copy(), np.zeros((H, W, 4), np.float32)
    # thin gold line of the ring
    pts = [ring_pt(hx, cy, rx, ry, th) for th in np.linspace(0, 2 * math.pi, 180)]
    line_b, line_f = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32)
    for i in range(179):
        dst = line_f if math.sin(i / 179 * 2 * math.pi) > 0 else line_b
        cv2.line(dst, tuple(map(int, pts[i])), tuple(map(int, pts[i + 1])), GOLD.tolist(), 3, cv2.LINE_AA)
    back = np.clip(back + glow(line_b, 6, 1.0) * 0.8, 0, 1)
    for i, ch in enumerate(CHARS):
        if ch is None or s < 0.05:
            continue
        th = th0 + i * STEP
        x, y = ring_pt(hx, cy, rx, ry, th)
        depth = math.sin(th)                         # >0: in front of my head
        sq = max(0.12, abs(math.cos(th + math.pi / 2)))
        g = ch if depth > 0 else ch[:, ::-1] * np.array([0.75, 0.75, 0.75, 0.8], np.float32)  # back side: mirrored, dimmer
        g = cv2.resize(g, (max(2, int(g.shape[1] * sq)), g.shape[0]))
        sc = (1 + 0.22 * depth) * s
        if depth > 0:
            place(front, g, x, y, sc)
        else:
            place(back, g, x, y, sc)
    img = over(back, F, A)                           # my head covers the back half
    img = np.clip(img + glow(line_f, 6, 1.0) * 0.9, 0, 1)
    return flatten(img, front)


render(fx, a.out, a.dur)
