"""frame-break: the video sits in a white photo frame; my head breaks out over the top edge (shards fly), my body stays inside."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
X0, X1, Y0, Y1, B = 120, 960, 1010, 1800, 26        # inner photo rect + white border
T_BREAK = 1.3
rng = np.random.default_rng(11)
SH = [dict(x=rng.uniform(-230, 230), vx=rng.uniform(-420, 420), vy=rng.uniform(-900, -350), rot=rng.uniform(-400, 400),
           s=rng.uniform(16, 44), pts=rng.uniform(-1, 1, (3, 2)), gold=rng.random() < 0.3) for _ in range(22)]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
INNER = ((xx >= X0) & (xx < X1) & (yy >= Y0) & (yy < Y1)).astype(np.float32)[..., None]
OUTER = ((xx >= X0 - B) & (xx < X1 + B) & (yy >= Y0 - B) & (yy < Y1 + B)).astype(np.float32)[..., None]
ABOVE = ((yy < Y0 + 4) & (xx > X0 - B) & (xx < X1 + B)).astype(np.float32)[..., None]
TITLE = text_rgba("كسّرت الإطار!", 120, GOLD_RGB, "Black", glow_px=6)
BG = INK + BEIGE * 0.10 * np.exp(-(((xx - 540) / 600) ** 2 + ((yy - 1300) / 700) ** 2))[..., None]


def fx(t):
    F, A = C.get(t)
    hx, _, _ = C.head(t)
    k = spring(t - T_BREAK, 1.3, 4.0)
    sc, dy = lerp(0.8, 0.93, k), lerp(0, -130, k)
    M = np.float32([[sc, 0, 540 - 540 * sc], [0, sc, H - H * sc + dy - (1 - sc) * 0]])
    f = cv2.warpAffine(F, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    al = cv2.warpAffine(A, M, (W, H))[..., None]
    appear = ease_out(t / 0.5)
    img = BG.copy()
    img = shadow(img, OUTER, 30, 0.6 * appear, 24)
    img = over(img, np.ones_like(img) * 0.96, OUTER * appear)  # white border
    img = over(img, f, INNER * appear)
    if k > 0:                                        # head over the top edge
        img = shadow(img, al * ABOVE, 14, 0.35, 10)
        img = over(img, f, al * ABOVE)
        flash = math.exp(-12 * max(0, t - T_BREAK))
        img = np.clip(img + flash * 0.25, 0, 1)
        lay = np.zeros((H, W, 3), np.float32); am = np.zeros((H, W), np.float32)
        tt = t - T_BREAK
        for s in SH:
            x = hx * sc + (540 - 540 * sc) + s["x"] + s["vx"] * tt
            y = Y0 - B / 2 + s["vy"] * tt + 900 * tt * tt
            ang = math.radians(s["rot"] * tt)
            R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
            pts = (s["pts"] * s["s"]) @ R.T + [x, y]
            col = (GOLD if s["gold"] else np.array([0.97, 0.97, 0.97], np.float32)).tolist()
            cv2.fillConvexPoly(lay, pts.astype(np.int32), col, cv2.LINE_AA)
            cv2.fillConvexPoly(am, pts.astype(np.int32), max(0, 1 - tt / 1.6), cv2.LINE_AA)
        img = over(img, lay, am[..., None])
        place(img, TITLE, 540, 470, spring(t - T_BREAK - 0.15, 1.6, 5.0))
    return img


render(fx, a.out, a.dur)
