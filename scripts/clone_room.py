"""clone-room: 4 copies of me (cut out, each a bit late in time) step out one by one and stand behind me, smaller and dimmer."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
#        dx,   scale, light, blur, delay(s), appears at
CLONES = [(-560, 0.66, 0.55, 2.2, 1.4, 1.25), (560, 0.66, 0.55, 2.2, 1.05, 1.0),
          (-320, 0.82, 0.78, 1.0, 0.7, 0.75), (320, 0.82, 0.78, 1.0, 0.35, 0.5)]
FADE = np.clip(np.linspace(1.6, -0.2, 260), 0, 1)[:, None, None]  # soft bottom edge of each clone


def fx(t):
    F, A = C.get(t)
    img = F.copy()
    for dx, sc, light, blur, delay, t0 in CLONES:
        k = spring(t - t0, 1.4, 5.0)
        if k <= 0:
            continue
        Fc, Ac = C.get(max(0.0, t - delay))
        x = W / 2 + dx * k
        hy = C.head(t)[1]
        ty = hy * (1 - sc) - 40 * (1 - sc) / 0.34          # heads near my head height (eye-level camera)
        M = np.float32([[sc, 0, x - W / 2 * sc], [0, sc, ty]])
        f = cv2.warpAffine(Fc, M, (W, H))
        al = cv2.warpAffine(Ac, M, (W, H))[..., None]
        bottom = int(min(H, H * sc + ty))
        al[bottom - 260:bottom] *= FADE
        al[bottom:] = 0
        f = grade(f, "warm") * light
        if blur:
            f = cv2.GaussianBlur(f, (0, 0), blur); al = cv2.GaussianBlur(al, (0, 0), blur)[..., None]
        img = shadow(img, al, 18, 0.25, 12)
        img = over(img, f, al * clamp(k * 1.5))
    return over(img, F, A)                            # the real me stays in front


render(fx, a.out, a.dur)
