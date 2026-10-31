"""portal: a glowing gold ring on black; my video lives inside it; the camera flies through and the video fills the screen."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
CX, CY, R0 = 540, 900, 240
RFULL = math.hypot(W / 2, H / 2) + 150
rng = np.random.default_rng(5)
SPARK = rng.uniform(0, 2 * math.pi, 70); SPEED = rng.uniform(0.6, 1.6, 70); LIFE = rng.uniform(0, 1, 70)
STARS = rng.uniform(-1, 1, (160, 2)); STARZ = rng.uniform(0.2, 1, 160)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
DIST = np.sqrt((xx - CX) ** 2 + (yy - CY) ** 2)


def fx(t):
    F, _ = C.get(t)
    fly = ease_in((t - 1.3) / 1.4)
    r = spring(t - 0.15, 1.2, 4.0) * R0 * math.exp(math.log(RFULL / R0) * fly) if t > 0.15 else 0.0
    img = np.zeros((H, W, 3), np.float32) + INK * 0.5
    # warp-speed gold streaks while we fly
    streak = np.zeros((H, W, 3), np.float32)
    for (sx, sy), sz in zip(STARS, STARZ):
        z0 = ((sz - 0.35 * t) % 1) + 0.05
        p0 = (CX + sx * 300 / z0, CY + sy * 520 / z0)
        p1 = (CX + sx * 300 / (z0 + 0.04 + 0.25 * fly), CY + sy * 520 / (z0 + 0.04 + 0.25 * fly))
        cv2.line(streak, tuple(map(int, p0)), tuple(map(int, p1)), (GOLD * (0.25 + 0.6 * fly)).tolist(), 2, cv2.LINE_AA)
    img += streak
    if r > 2:
        v = (r / RFULL) ** 0.45                      # video inside grows slower -> depth
        M = np.float32([[v, 0, CX - CX * v], [0, v, CY - CY * v]])
        vid = cv2.warpAffine(F, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        inside = np.clip((r - DIST) / 3, 0, 1)[..., None]
        img = over(img, vid, inside)
        ring = np.zeros((H, W, 3), np.float32)
        th = max(3, int(r * 0.06))
        cv2.circle(ring, (CX, CY), int(r), GOLD.tolist(), th, cv2.LINE_AA)
        cv2.circle(ring, (CX, CY), int(r - th * 0.3), (1, 0.95, 0.85), max(1, th // 4), cv2.LINE_AA)
        for a0, sp, lf in zip(SPARK, SPEED, LIFE):  # sparks orbit and drift off the ring
            life = (t * sp * 0.8 + lf) % 1
            ang = a0 + t * sp
            rad = r * (1 + 0.25 * life)
            p = (int(CX + rad * math.cos(ang)), int(CY + rad * math.sin(ang)))
            cv2.circle(ring, p, max(1, int(th * 0.35 * (1 - life))), (GOLD * (1 - life) * 1.3).tolist(), -1, cv2.LINE_AA)
        img = np.clip(img + glow(ring, max(6, th * 1.5), 1.6), 0, 1)
    return img


render(fx, a.out, a.dur)
