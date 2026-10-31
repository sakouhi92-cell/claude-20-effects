"""phone-fan: the video shrinks into a phone, then 5 phones fan out like playing cards, each showing a different screen."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte); C2 = Clip(a.alt, a.alt_matte) if a.alt else C
PW, PH, IN = 400, 820, 14                           # phone size, bezel
SW, SH_ = PW - 2 * IN, PH - 2 * IN
PIVOT = (540, 2250)
ANGLES = [-30, -15, 0, 15, 30]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
BG = BEIGE * (1.05 - 0.45 * np.sqrt(((xx - 540) / 900) ** 2 + ((yy - 1000) / 1200) ** 2))[..., None]
SCR_MASK = rounded_mask(SW, SH_, 46)
BODY = np.dstack([np.zeros((PH, PW, 3), np.float32) + 0.04, rounded_mask(PW, PH, 60)])


def static_screen(kind):
    im = Image.new("RGB", (SW, SH_), INK_RGB); d = ImageDraw.Draw(im)
    if kind == "stats":
        draw_text(d, (SW / 2, 160), "Insights", 40, (150, 150, 150), "Bold", "mm")
        draw_text(d, (SW / 2, 300), "197K", 120, GOLD_RGB, "Black", "mm")
        draw_text(d, (SW / 2, 400), "مشاهدات في 7 أيام", 34, WHITE_RGB, "Bold", "mm")
        for i, v in enumerate([0.3, 0.5, 0.4, 0.8, 1.0]):
            d.rounded_rectangle((50 + i * 58, 700 - v * 200, 90 + i * 58, 700), radius=8, fill=GOLD_RGB if v == 1 else (80, 80, 80))
    else:
        draw_text(d, (SW / 2, 300), "20", 220, GOLD_RGB, "Black", "mm")
        draw_text(d, (SW / 2, 470), "تأثير", 90, WHITE_RGB, "Black", "mm")
        draw_text(d, (SW / 2, 570), "بالكود برك", 44, GOLD_RGB, "Bold", "mm")
    return np.asarray(im, np.float32)[..., ::-1] / 255


STATS, TITLE = static_screen("stats"), static_screen("title")


def fit(img):  # cover-crop a 9:16 frame into the phone screen
    h = img.shape[0]; w = int(h * SW / SH_); x0 = (img.shape[1] - w) // 2
    return cv2.resize(img[:, x0:x0 + w], (SW, SH_), interpolation=cv2.INTER_AREA)


def phone(screen):
    p = BODY.copy()
    p[IN:IN + SH_, IN:IN + SW, :3] = over(p[IN:IN + SH_, IN:IN + SW, :3], screen, SCR_MASK)
    cv2.rectangle(p, (PW // 2 - 50, IN + 16), (PW // 2 + 50, IN + 44), (0.02, 0.02, 0.02, 1), -1)  # dynamic island
    return p


def fx(t):
    F, _ = C.get(t)
    screens = [grade(fit(C.get((t + 2) % C.dur)[0]), "gray"), STATS, fit(F), TITLE, grade(fit(C2.get(t)[0]), "warm")]
    shrink = ease_inout((t - 0.2) / 0.7)
    s0 = H / SH_ * 1.02
    img = BG.copy()
    cx, cy = PIVOT[0], PIVOT[1] - 1150
    if shrink < 1:  # full-screen video turns into the centre phone
        sc = lerp(s0, 1.0, shrink)
        img = over(img, F, 1.0 - shrink)
        place(img, phone(screens[2]), cx, cy, sc, 0, ease_out(shrink * 3))
        return img
    order = [0, 4, 1, 3, 2]
    for i in order:
        k = spring(t - 0.95 - 0.07 * abs(i - 2), 1.6, 4.5)
        ang = math.radians(ANGLES[i] * k)
        x = PIVOT[0] + 1150 * math.sin(ang); y = PIVOT[1] - 1150 * math.cos(ang)
        lay = np.zeros((H, W, 4), np.float32)
        place(lay, phone(screens[i]), x, y, 1.0, -ANGLES[i] * k)
        img = shadow(img, lay[..., 3:], 26, 0.35, 24)
        img = flatten(img, lay)
    return img


render(fx, a.out, a.dur)
