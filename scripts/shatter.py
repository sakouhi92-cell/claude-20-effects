"""shatter: cracks run out from one point like glass, then the pieces fly toward the camera and reveal the next shot."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte); C2 = Clip(a.alt, a.alt_matte) if a.alt else C
P = np.array([780.0, 720.0])                         # impact point (on the wall, right of my head)
T_CRACK, T_BREAK = 0.9, 1.7
rng = np.random.default_rng(4)

# crack lines: jagged rays + two rings
RAYS = []
for k in range(16):
    ang = k / 16 * 2 * math.pi + rng.uniform(-0.15, 0.15)
    pts, p = [P.copy()], P.copy()
    for s in range(14):
        ang += rng.uniform(-0.25, 0.25)
        p = p + np.array([math.cos(ang), math.sin(ang)]) * rng.uniform(60, 150)
        pts.append(p.copy())
    RAYS.append(np.array(pts))

# glass pieces: voronoi around the impact
seeds = [P + np.array([math.cos(a_), math.sin(a_)]) * r for a_, r in
         zip(rng.uniform(0, 2 * math.pi, 70), np.abs(rng.normal(0, 650, 70)) + 30)]
seeds += [np.array(p) for p in rng.uniform([0, 0], [W, H], (20, 2))]
sub = cv2.Subdiv2D((-400, -400, W + 800, H + 800))
for s in seeds:
    sub.insert((float(np.clip(s[0], -399, W + 399)), float(np.clip(s[1], -399, H + 399))))
facets, centers = sub.getVoronoiFacetList([])
PIECES = []
for poly, c in zip(facets, centers):
    poly = np.clip(poly, [-5, -5], [W + 5, H + 5]).astype(np.float32)
    x0, y0 = np.floor(poly.min(0)).astype(int); x1, y1 = np.ceil(poly.max(0)).astype(int)
    if x1 - x0 < 3 or y1 - y0 < 3 or x1 < 0 or y1 < 0 or x0 > W or y0 > H:
        continue
    c = poly.mean(0); away = c - P; dist = np.linalg.norm(away) + 1
    PIECES.append(dict(poly=poly, box=(max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)), c=c,
                       v=away / dist * rng.uniform(300, 900) + rng.normal(0, 80, 2), w=rng.uniform(-260, 260),
                       grow=rng.uniform(0.5, 1.4), t0=T_BREAK + dist / 4000))
FROZEN = {}


def cracks(img, k):
    lay = np.zeros((H, W, 3), np.float32)
    for r in RAYS:
        n = max(2, int(len(r) * k))
        cv2.polylines(lay, [r[:n].astype(np.int32)], False, (0.95, 0.95, 0.95), 3, cv2.LINE_AA)
    for rad in (110, 260):
        if k > rad / 400:
            pts = [P + (r[min(len(r) - 1, int(rad / 105))] - P) for r in RAYS]
            cv2.polylines(lay, [np.array(pts + pts[:1], np.int32)], False, (0.9, 0.9, 0.9), 2, cv2.LINE_AA)
    return np.clip(img + glow(lay, 4, 0.5), 0, 1)


def fx(t):
    if t < T_BREAK:
        F, _ = C.get(t)
        img = F.copy()
        if t >= T_CRACK:
            img = cracks(img, ease_out((t - T_CRACK) / 0.45))
            img = np.clip(img + math.exp(-14 * (t - T_CRACK)) * 0.35, 0, 1)
        return img
    if "img" not in FROZEN:
        FROZEN["img"] = cracks(C.get(T_BREAK)[0].copy(), 1.0)
    src = FROZEN["img"]
    img = C2.get(t - T_BREAK)[0].copy()               # next shot behind the glass
    for pc in sorted(PIECES, key=lambda p: p["t0"], reverse=True):
        tt = max(0.0, t - pc["t0"])
        if tt > 1.6:
            continue
        x0, y0, x1, y1 = pc["box"]
        crop = src[y0:y1, x0:x1]
        m = np.zeros((y1 - y0, x1 - x0), np.float32)
        cv2.fillConvexPoly(m, (pc["poly"] - [x0, y0]).astype(np.int32), 1.0, cv2.LINE_AA)
        edge = np.zeros_like(m); cv2.polylines(edge, [(pc["poly"] - [x0, y0]).astype(np.int32)], True, 1.0, 2, cv2.LINE_AA)
        piece = np.dstack([np.clip(crop + edge[..., None] * 0.5, 0, 1), m])
        if tt == 0:
            paste_rgba(img, piece, x0, y0)
            continue
        sc = 1 + pc["grow"] * tt * tt * 2               # flies toward the camera
        c = pc["c"] + pc["v"] * tt + np.array([0, 700]) * tt * tt
        rot = pc["w"] * tt
        r = rgba_transform(piece, sc, rot)
        off = (pc["c"] - [x0, y0])                       # keep the piece's own centre
        paste_rgba(img, r, c[0] - r.shape[1] / 2 + (off[0] - (x1 - x0) / 2) * sc,
                   c[1] - r.shape[0] / 2 + (off[1] - (y1 - y0) / 2) * sc, clamp(1.6 - tt * 1.2))
    return img


render(fx, a.out, a.dur)
