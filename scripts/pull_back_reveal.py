"""pull-back-reveal: the camera pulls back and the video turns out to be the viewer of an editing app (tracks, timeline, moving playhead)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import *

a = args(); C = Clip(a.clip, a.matte)
S2 = 2                                               # UI drawn at 2x for crisp zoom
V = (160, 130, 920, 1481)                            # viewer rect (1x coords, 9:16)
TL = (160, 1640, 1060, 1890)                         # timeline tracks area
VC = ((V[0] + V[2]) / 2, (V[1] + V[3]) / 2)
Z0 = W / (V[2] - V[0])

ui = Image.new("RGB", (W * S2, H * S2), (22, 22, 22)); d = ImageDraw.Draw(ui)
def R(*b): return tuple(v * S2 for v in b)
d.rectangle(R(0, 0, W, 96), fill=(30, 30, 30))
for i, col in enumerate([(90, 90, 90), (90, 90, 90), GOLD_RGB]):
    d.ellipse(R(28 + i * 34, 38, 48 + i * 34, 58), fill=col)
draw_text(d, R(540, 48)[:2], "reel_final.mp4 — Wael Edit", 26 * S2, (150, 150, 150), "SemiBold", "mm")
d.rectangle(R(0, 96, 140, 1500), fill=(28, 28, 28))      # tools column
for i in range(7):
    d.rounded_rectangle(R(40, 140 + i * 110, 100, 200 + i * 110), radius=12 * S2, fill=(45, 45, 45) if i else GOLD_RGB)
d.rectangle(R(940, 96, W, 1500), fill=(28, 28, 28))      # inspector
draw_text(d, R(1010, 140)[:2], "Color", 22 * S2, WHITE_RGB, "Bold", "mm")
for i, v in enumerate([0.7, 0.4, 0.55, 0.8, 0.3]):
    y = 200 + i * 90
    d.rounded_rectangle(R(960, y, 1060, y + 8), radius=4 * S2, fill=(60, 60, 60))
    d.ellipse(R(960 + v * 100 - 12, y - 8, 960 + v * 100 + 12, y + 16), fill=GOLD_RGB if i == 0 else WHITE_RGB)
d.rectangle(R(V[0] - 6, V[1] - 6, V[2] + 6, V[3] + 6), fill=(8, 8, 8))
d.rectangle(R(0, 1500, W, H), fill=(26, 26, 26))         # timeline panel
for i in range(6):                                     # ruler 00:00 .. 00:05
    x = TL[0] + i * (TL[2] - TL[0]) / 5
    d.line(R(x, 1590, x, 1615), fill=(110, 110, 110), width=2 * S2)
    draw_text(d, R(x + 6, 1560)[:2], f"00:0{i}", 20 * S2, (130, 130, 130), "SemiBold", "lm")
for i, lab in enumerate(["T1", "V1", "A1", "A2"]):
    y = TL[1] + i * 62
    draw_text(d, R(60, y + 26)[:2], lab, 22 * S2, (150, 150, 150), "Bold", "mm")
d.rounded_rectangle(R(300, TL[1], 700, TL[1] + 50), radius=10 * S2, fill=GOLD_RGB)
draw_text(d, R(500, TL[1] + 25)[:2], "عنوان", 26 * S2, INK_RGB, "Black", "mm")
thumbs = [cv2.cvtColor(cv2.resize(reframe(C.raw[int(i * (len(C.raw) - 1) / 8)]), (56 * S2, 100 * S2)), cv2.COLOR_BGR2RGB) for i in range(9)]
for i in range(16):                                    # V1: thumbnail strip
    x = TL[0] + i * 56
    if x + 56 > TL[2]:
        break
    ui.paste(Image.fromarray(thumbs[i % 9][:50 * S2]), R(x, TL[1] + 62)[:2])
rng = np.random.default_rng(1)
for row, col, amp in ((2, (200, 150, 40), 22), (3, (110, 110, 110), 14)):  # waveforms
    y = TL[1] + row * 62 + 25
    for x in range(TL[0], TL[2], 4):
        h = amp * abs(math.sin(x * 0.05)) * rng.uniform(0.3, 1)
        d.line(R(x, y - h, x, y + h), fill=col, width=2 * S2)
UI = np.asarray(ui, np.float32)[..., ::-1] / 255


def fx(t):
    F, _ = C.get(t)
    e = ease_inout((t - 0.5) / 2.3)
    z = math.exp(lerp(math.log(Z0), 0, e))
    cx, cy = lerp(VC[0], W / 2, e), lerp(VC[1], H / 2, e)
    M = np.float32([[z / S2, 0, W / 2 - cx * z], [0, z / S2, H / 2 - cy * z]])   # screen = (p - c) * z + centre
    img = cv2.warpAffine(UI, M, (W, H), flags=cv2.INTER_AREA if z < S2 else cv2.INTER_LINEAR)
    def scr(x, y): return (x - cx) * z + W / 2, (y - cy) * z + H / 2
    x0, y0 = scr(V[0], V[1]); x1, y1 = scr(V[2], V[3])
    vw, vh = int(round(x1 - x0)), int(round(y1 - y0))
    paste_rgba(img, np.dstack([cv2.resize(F, (vw, vh), interpolation=cv2.INTER_AREA), np.ones((vh, vw, 1), np.float32)]), x0, y0)
    px = TL[0] + (TL[2] - TL[0]) * (t / a.dur)          # playhead
    p0, p1 = scr(px, 1580), scr(px, TL[3])
    cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), GOLD.tolist(), max(1, int(3 * z)), cv2.LINE_AA)
    cv2.circle(img, (int(p0[0]), int(p0[1])), max(2, int(10 * z)), GOLD.tolist(), -1, cv2.LINE_AA)
    tc = text_rgba(f"00:00:0{int(t)}:{int(t * 30) % 30:02d}", 30 * z, GOLD_RGB, "Bold")
    q = scr(940, 1530)
    paste_rgba(img, tc, q[0] - tc.shape[1], q[1] - tc.shape[0] / 2)
    return img


render(fx, a.out, a.dur)
