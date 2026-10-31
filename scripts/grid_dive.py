"""grid-dive: a 6x6 wall of copies of me (other colours, other moments); the camera dives into one tile until it is the full video."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
N, GAP = 6, 12
TW, TH = W / N, H / N
TARGET = (3, 2)                                   # (row, col) we dive into
rng = np.random.default_rng(3)
OFFS = rng.uniform(0, C.dur, (N, N))
KINDS = ["gray", "warm", "dark", "gold", "cool", "none"]
LOOK = [[KINDS[(r * 5 + c * 3) % 6] for c in range(N)] for r in range(N)]
SMALL = [cv2.resize(reframe(f), (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for f in C.raw]


def tile_img(r, c, t, w, h):
    target = (r, c) == TARGET
    tt = t if target else (t + OFFS[r, c]) % C.dur
    src = C.get(tt)[0] if w > 300 else SMALL[C.idx(tt)]
    img = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA if w < src.shape[1] else cv2.INTER_LINEAR)
    return img if target else grade(img, LOOK[r][c])


def fx(t):
    e = ease_inout((t - 0.5) / 2.6)
    z = math.exp(lerp(math.log(0.94), math.log(N), e))             # whole wall -> one tile
    tc = ((TARGET[1] + 0.5) * TW, (TARGET[0] + 0.5) * TH)
    cx, cy = lerp(W / 2, tc[0], e), lerp(H / 2, tc[1], e)
    img = np.zeros((H, W, 3), np.float32) + INK
    gap = GAP * (1 - e)
    for r in range(N):
        for c in range(N):
            x0 = (c * TW + gap / 2 - cx) * z + W / 2; x1 = ((c + 1) * TW - gap / 2 - cx) * z + W / 2
            y0 = (r * TH + gap / 2 - cy) * z + H / 2; y1 = ((r + 1) * TH - gap / 2 - cy) * z + H / 2
            if x1 < 0 or y1 < 0 or x0 > W or y0 > H:
                continue
            w, h = int(round(x1 - x0)), int(round(y1 - y0))
            if w < 4 or h < 4:
                continue
            im = tile_img(r, c, t, w, h)
            rgba = np.dstack([im, rounded_mask(w, h, 14 * z * (1 - e))])
            paste_rgba(img, rgba, x0, y0)
            if (r, c) == TARGET and e < 1:  # gold outline on the tile we dive into
                pulse = 0.6 + 0.4 * math.sin(t * 8)
                cv2.rectangle(img, (int(x0), int(y0)), (int(x1), int(y1)), (GOLD * pulse).tolist(), max(2, int(5 * z * (1 - e))), cv2.LINE_AA)
    return img


render(fx, a.out, a.dur)
