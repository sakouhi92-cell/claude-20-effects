"""screen-in-screen: the camera pulls back and my video turns out to play on a laptop on a desk, at a slight angle."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
Q = np.float32([(92, 640), (990, 664), (990, 1150), (92, 1176)])      # laptop screen (scene coords)
BEZ = np.float32([(66, 610), (1016, 636), (1016, 1176), (66, 1206)])
BASE = np.float32([(66, 1206), (1016, 1176), (1075, 1300), (5, 1346)])
PAD = np.float32([(440, 1270), (640, 1263), (650, 1318), (430, 1326)])
P = Q.mean(0)
Z0 = 1920 / (Q[3, 1] - Q[0, 1]) * 0.98                 # start: the screen fills the frame
HQ = cv2.getPerspectiveTransform(np.float32([[0, 0], [1280, 0], [1280, 720], [0, 720]]), Q)

title = text_rgba("شوف وين يتعدّى الفيديو", 74, GOLD_RGB, "Black")
yy = np.arange(H, dtype=np.float32)[:, None]


def cam(z):
    return np.float64([[z, 0, (1 - z) * P[0]], [0, z, (1 - z) * P[1]], [0, 0, 1]])


def tp(T, pts):
    p = np.c_[pts, np.ones(len(pts))] @ T.T
    return (p[:, :2] / p[:, 2:]).astype(np.int32)


def fx(t):
    z = math.exp(lerp(math.log(Z0), 0, ease_inout((t - 0.5) / 2.4)))
    T = cam(z)
    desk_y = T[1, 1] * 1190 + T[1, 2]
    img = np.empty((H, W, 3), np.float32)
    wall = INK * 0.9 + GOLD * 0.06 * np.exp(-((yy - (T[1, 1] * 700 + T[1, 2])) / (700 * z)) ** 2)  # (H, 3)
    img[:] = wall[:, None, :]
    desk = (np.array([30, 40, 52], np.float32) / 255)
    rows = yy[:, 0] >= desk_y
    img[rows] = desk * (1 - 0.45 * np.clip((yy[rows] - desk_y) / 700, 0, 1))[:, None]
    # laptop: shadow, base, keyboard, trackpad, bezel
    sh = np.zeros((H, W), np.float32)
    cv2.fillConvexPoly(sh, tp(T, BASE + [0, 25]), 1.0, cv2.LINE_AA)
    img = shadow(img, sh, max(4, 30 * z), 0.6, int(20 * z))
    cv2.fillConvexPoly(img, tp(T, BASE), (np.array([60, 60, 62], np.float32) / 255).tolist(), cv2.LINE_AA)
    cv2.line(img, *map(tuple, tp(T, BASE[:2])), (0.55, 0.55, 0.58), max(1, int(3 * z)), cv2.LINE_AA)
    inset = BASE.copy(); inset[:, 0] = (inset[:, 0] - 540) * 0.82 + 540; inset[:, 1] = lerp(BASE[:, 1], BASE[:, 1].mean(), 0.35)
    cv2.fillConvexPoly(img, tp(T, inset[[0, 1, 1, 0]] * [1, 1] + [[0, 8], [0, 8], [0, 40], [0, 40]]), (0.15, 0.15, 0.16), cv2.LINE_AA)
    cv2.fillConvexPoly(img, tp(T, PAD), (0.2, 0.2, 0.21), cv2.LINE_AA)
    cv2.fillConvexPoly(img, tp(T, BEZ), (0.03, 0.03, 0.03), cv2.LINE_AA)
    cv2.circle(img, tuple(tp(T, np.float32([[541, 624]]))[0]), max(1, int(4 * z)), (0.2, 0.2, 0.2), -1, cv2.LINE_AA)
    # the video on the screen
    M = T @ HQ
    vid = cv2.warpPerspective(C.landscape(t), M, (W, H), flags=cv2.INTER_LINEAR)
    m = cv2.warpPerspective(np.ones((720, 1280), np.float32), M, (W, H))[..., None]
    img = over(img, vid, m)
    glare = np.zeros((H, W), np.float32)               # soft glass glare
    cv2.fillConvexPoly(glare, tp(T, np.float32([(92, 640), (420, 649), (230, 1170), (92, 1176)])), 1.0, cv2.LINE_AA)
    img = np.clip(img + cv2.GaussianBlur(glare, (0, 0), 20)[..., None] * m * 0.05, 0, 1)
    ta = ease_out((t - 2.3) / 0.6)
    if ta > 0:
        place(img, title, 540, 420 + 30 * (1 - ta), 1.0, 0, ta)
    return img


render(fx, a.out, a.dur)
