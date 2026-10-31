"""depth-ui: app windows (Instagram insights, Meta Ads, Shopify store, chart, "reel ready") float around me on two depths."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
GRAY = (150, 150, 150)


def insights():
    im, d = glass_card(400, 270)
    draw_text(d, (28, 24), "Instagram · Insights", 26, GRAY, "SemiBold")
    draw_text(d, (28, 70), "197K", 96, GOLD_RGB, "Black")
    draw_text(d, (372, 120), "مشاهدات", 34, WHITE_RGB, "Bold", "ra")
    for i, v in enumerate([0.3, 0.45, 0.4, 0.7, 0.55, 0.9, 1.0]):
        d.rounded_rectangle((28 + i * 50, 250 - v * 60, 62 + i * 50, 250), radius=6, fill=GOLD_RGB if i > 4 else (90, 90, 90))
    return pil_to_rgba(im)


def meta_ads():
    im, d = glass_card(380, 240)
    draw_text(d, (28, 24), "Meta Ads", 28, WHITE_RGB, "Bold")
    draw_text(d, (28, 64), "ROAS 4.2x", 58, GOLD_RGB, "Black")
    pts = [(28 + i * 54, 210 - v * 70) for i, v in enumerate([0.1, 0.3, 0.25, 0.5, 0.65, 0.6, 0.95])]
    d.line(pts, fill=GOLD_RGB, width=6, joint="curve")
    for p in pts[-1:]:
        d.ellipse((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), fill=WHITE_RGB)
    return pil_to_rgba(im)


def store():
    im, d = glass_card(360, 290)
    draw_text(d, (332, 20), "متجرك · Shopify", 30, WHITE_RGB, "Bold", "ra")
    d.rounded_rectangle((28, 80, 148, 200), radius=18, fill=GOLD_RGB)
    d.rounded_rectangle((60, 115, 116, 175), radius=6, outline=INK_RGB, width=6)
    d.arc((72, 98, 104, 130), 180, 360, fill=INK_RGB, width=6)
    draw_text(d, (332, 90), "+12", 70, GOLD_RGB, "Black", "ra")
    draw_text(d, (332, 170), "كوموند اليوم", 32, WHITE_RGB, "Bold", "ra")
    d.rounded_rectangle((28, 226, 332, 262), radius=18, fill=(45, 45, 45))
    d.rounded_rectangle((28, 226, 260, 262), radius=18, fill=(245, 183, 0, 180))
    return pil_to_rgba(im)


def chart():
    im, d = glass_card(320, 250)
    draw_text(d, (292, 18), "البيعات", 32, WHITE_RGB, "Bold", "ra")
    for i, v in enumerate([3, 5, 4, 7, 9]):
        x = 30 + i * 56
        d.rounded_rectangle((x, 220 - v * 15, x + 38, 220), radius=6, fill=GOLD_RGB if v == 9 else (95, 95, 95))
        draw_text(d, (x + 19, 210 - v * 15), str(v), 24, WHITE_RGB, "Bold", "md")
    return pil_to_rgba(im)


def chip():
    im, d = glass_card(330, 96, 48, (245, 183, 0, 255), (0, 0, 0, 0))
    d.ellipse((22, 22, 74, 74), fill=INK_RGB)
    d.line([(36, 48), (46, 58), (62, 38)], fill=GOLD_RGB, width=6)
    draw_text(d, (300, 48), "الريل حاضر", 38, INK_RGB, "Black", "rm")
    return pil_to_rgba(im)


#        card,      x,   y, scale, behind, appears
CARDS = [(insights(), 250, 640, 0.8, True, 0.3), (meta_ads(), 850, 560, 0.75, True, 0.5),
         (store(), 215, 1470, 1.0, False, 0.7), (chart(), 875, 1400, 1.0, False, 0.9), (chip(), 540, 1790, 1.0, False, 1.2)]


def fx(t):
    F, A = C.get(t)
    back = F.copy(); front = np.zeros((H, W, 4), np.float32)
    for i, (card, x, y, sc, behind, t0) in enumerate(CARDS):
        k = spring(t - t0, 1.8, 5.0)
        if k <= 0:
            continue
        bob = 14 * math.sin(1.3 * t + i * 1.7)
        par = 18 * math.sin(0.6 * t) * (-1 if behind else 1)
        if behind:
            c = card.copy(); c[..., :3] *= 0.85
            c = cv2.GaussianBlur(c, (0, 0), 1.2)
            place(back, c, x + par, y + bob, sc * k)
        else:
            place(front, card, x + par, y + bob, sc * k)
    img = over(back, F, A)
    img = shadow(img, front[..., 3:], 22, 0.45, 22)  # front cards cast a shadow on me
    return flatten(img, front)


render(fx, a.out, a.dur)
