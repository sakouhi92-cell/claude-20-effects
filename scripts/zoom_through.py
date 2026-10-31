"""zoom-through: a Claude chat with my video attached; UI cards fly past the camera as it zooms through into the video."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
FOC, ZP = 4.0, 4.0                                   # focal, panel depth (panel scale 1 at start)
TH = (300, 860, 780, 1713)                           # video attachment in the chat (9:16)
TC = ((TH[0] + TH[2]) / 2, (TH[1] + TH[3]) / 2)
CAM_END = ZP - FOC * (TH[2] - TH[0]) / W             # attachment fills the screen here

pan = Image.new("RGB", (W, H), (27, 27, 27)); d = ImageDraw.Draw(pan)
d.rounded_rectangle((395, 80, 685, 150), radius=35, fill=(38, 38, 38))
d.rounded_rectangle((537, 86, 679, 144), radius=29, fill=(62, 62, 62))
draw_text(d, (469, 115), "Chat", 30, (130, 130, 130), "SemiBold", "mm", INTER)
draw_text(d, (608, 115), "Code", 30, WHITE_RGB, "Bold", "mm", INTER)
d.rounded_rectangle((440, 230, 1040, 330), radius=30, fill=(48, 48, 48))
draw_text(d, (1010, 280), "/zoom-through", 40, GOLD_RGB, "Bold", "rm", INTER)
d.rounded_rectangle((600, 350, 1040, 440), radius=22, fill=(38, 38, 38))
draw_text(d, (1010, 395), "raw.mp4 · 12 MB", 32, (190, 190, 190), "SemiBold", "rm", INTER)
d.rounded_rectangle((630, 372, 676, 418), radius=8, fill=GOLD_RGB)
for k in range(4):
    ang = k * math.pi / 4
    d.line((80 + 18 * math.cos(ang), 560 + 18 * math.sin(ang), 80 - 18 * math.cos(ang), 560 - 18 * math.sin(ang)), fill=GOLD_RGB, width=6)
draw_text(d, (115, 560), "Claude", 34, WHITE_RGB, "Bold", "lm", INTER)
draw_text(d, (1000, 660), "حاضر! هاو الريل متاعك", 52, WHITE_RGB, "Bold", "rm")
draw_text(d, (1000, 750), "عملتلو zoom-through", 44, (170, 170, 170), "Bold", "rm")
d.rounded_rectangle((TH[0] - 8, TH[1] - 8, TH[2] + 8, TH[3] + 8), radius=40, fill=(45, 45, 45))
d.rounded_rectangle((40, 1775, 1040, 1845), radius=35, fill=(38, 38, 38))
draw_text(d, (80, 1810), "+  Reply to Claude...", 28, (130, 130, 130), "Regular", "lm", INTER)
PANEL = np.asarray(pan, np.float32)[..., ::-1] / 255
TH_MASK = rounded_mask(TH[2] - TH[0], TH[3] - TH[1], 32)


def chip(label, sub, w=420):
    im, dd = glass_card(w, 120, 30, (38, 38, 38, 245), (245, 183, 0, 120))
    dd.ellipse((24, 32, 80, 88), fill=GOLD_RGB)
    draw_text(dd, (100, 42), label, 32, WHITE_RGB, "Bold", "lm", INTER)
    draw_text(dd, (100, 84), sub, 24, (150, 150, 150), "SemiBold", "lm", INTER)
    return pil_to_rgba(im)


#        card,                                          x,   y,    depth
CHIPS = [(chip("raw.mp4", "1280×720 · 20 s"), 260, 560, 1.4), (chip("Rendering 84%", "1080×1920 · 30 fps"), 800, 1480, 1.9),
         (chip("Zoom-through", "effect 19 / 20"), 790, 470, 2.6), (chip("Edited by Claude", HANDLE.upper() or "Claude", 460), 280, 1640, 3.2)]


def fx(t):
    F, _ = C.get(t)
    e = ease_inout((t - 0.4) / 2.5)
    cam = CAM_END * e
    camx, camy = lerp(W / 2, TC[0], e), lerp(H / 2, TC[1], e)
    def scr(x, y, z):
        s = FOC / (z - cam); return W / 2 + (x - camx) * s, H / 2 + (y - camy) * s, s
    _, _, s = scr(0, 0, ZP)
    M = np.float32([[s, 0, W / 2 - camx * s], [0, s, H / 2 - camy * s]])
    img = cv2.warpAffine(PANEL, M, (W, H), borderValue=(0.106, 0.106, 0.106))
    x0, y0, _ = scr(TH[0], TH[1], ZP); x1, y1, _ = scr(TH[2], TH[3], ZP)
    vw, vh = max(2, int(round(x1 - x0))), max(2, int(round(y1 - y0)))
    vid = cv2.resize(F, (vw, vh), interpolation=cv2.INTER_AREA)
    paste_rgba(img, np.dstack([vid, cv2.resize(TH_MASK, (vw, vh))[..., None] if e < 0.98 else np.ones((vh, vw, 1), np.float32)]), x0, y0)
    for card, x, y, z in sorted(CHIPS, key=lambda c: -c[3]):
        dz = z - cam
        if dz < 0.3:
            continue
        sx, sy, s = scr(x, y, z)
        pop = spring(t - 0.15 - z * 0.08, 1.8, 5.0)
        place(img, card, sx, sy, s / (FOC / z) * pop, 0, clamp((dz - 0.3) / 0.6))
    return img


render(fx, a.out, a.dur)
