"""Claude-screen intro in front of an effect clip.

python claude_intro.py <effect.mp4> <name> "<short description>" <avatar_src.mp4> <out.mp4>
Dark Claude app (Chat/Code, your @handle), iPhone keyboard, "/<name>" typed letter by letter,
send -> "Editing with <name>…" + the effect plays in a rounded card -> card grows to full screen.
Output: 1080x1920, 30fps, H.264, no audio.
"""
import math, pathlib, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import draw_text, HANDLE

EFFECT, NAME, DESC, AVATAR_SRC, DST = sys.argv[1:6]
W, H, FPS = 1080, 1920, 30
FONT = str(pathlib.Path(__file__).resolve().parents[1] / "fonts/Inter.ttf")
BG, PANEL, KEY, KEY_HI = (27, 27, 27), (38, 38, 38), (70, 70, 70), (150, 150, 150)
GOLD, GRAY, WHITE, INK = (245, 183, 0), (130, 130, 130), (240, 240, 240), (17, 17, 17)

# --- timing (seconds) ---------------------------------------------------------
CMD = "/" + NAME
T_TYPE, T_CHAR = 0.30, 0.11                 # typing starts, time per letter
T_SEND = T_TYPE + len(CMD) * T_CHAR + 0.30  # press the gold send button
T_CARD = T_SEND + 0.35                      # keyboard gone, card shows, effect starts playing
T_GROW, D_GROW = T_CARD + 1.0, 0.5          # card grows to full screen


def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(weight)
    return f


def clamp(x): return max(0.0, min(1.0, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_inout(x): x = clamp(x); return x * x * (3 - 2 * x)


# --- static pieces --------------------------------------------------------------
cap = cv2.VideoCapture(AVATAR_SRC)
cap.set(cv2.CAP_PROP_POS_FRAMES, 30)
ok, fr = cap.read()
face = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).crop((440, 0, 840, 500))  # head + shoulders


def avatar(w, h):
    a = face.resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=w // 8, fill=255)
    return a, m


def instagram(d, cx, cy, s=40, col=WHITE):
    d.rounded_rectangle((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), radius=s * 0.28, outline=col, width=4)
    d.ellipse((cx - s * 0.22, cy - s * 0.22, cx + s * 0.22, cy + s * 0.22), outline=col, width=4)
    d.ellipse((cx + s * 0.22, cy - s * 0.34, cx + s * 0.32, cy - s * 0.24), fill=col)


ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
KEYS = {}  # letter -> box, for the key-press bubble
for i, ch in enumerate(ROWS[0]): KEYS[ch] = (26 + 104 * i, 1320, 118 + 104 * i, 1440)
for i, ch in enumerate(ROWS[1]): KEYS[ch] = (78 + 104 * i, 1464, 170 + 104 * i, 1584)
for i, ch in enumerate(ROWS[2]): KEYS[ch] = (182 + 104 * i, 1608, 274 + 104 * i, 1728)
KEYS["/"] = (822, 1752, 1002, 1872)
KEYS["-"] = KEYS["/"]  # '-' lives on the 123 page; flash the same corner key


def keyboard(d, dy, pressed):
    d.rectangle((0, 1280 + dy, W, H + dy), fill=(30, 30, 30))
    fk = font(50, "Regular")
    for ch, (x0, y0, x1, y1) in KEYS.items():
        if ch == "-":
            continue
        d.rounded_rectangle((x0, y0 + dy, x1, y1 + dy), radius=14, fill=KEY)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2 + dy), ch, font=fk, fill=WHITE, anchor="mm")
    for (x0, x1, label) in ((40, 170, "⇧"), (910, 1040, "⌫")):
        d.rounded_rectangle((x0, 1608 + dy, x1, 1728 + dy), radius=14, fill=KEY)
        d.text(((x0 + x1) / 2, 1668 + dy), label, font=font(44, "Regular"), fill=WHITE, anchor="mm")
    for (x0, x1, label) in ((78, 258, "123"), (270, 810, "space")):
        d.rounded_rectangle((x0, 1752 + dy, x1, 1872 + dy), radius=14, fill=KEY)
        d.text(((x0 + x1) / 2, 1812 + dy), label, font=font(42, "Regular"), fill=WHITE, anchor="mm")
    if pressed in KEYS:  # iOS-style bubble above the pressed key
        x0, y0, x1, y1 = KEYS[pressed]
        cx = (x0 + x1) / 2
        d.rounded_rectangle((cx - 60, y0 - 110 + dy, cx + 60, y1 + dy), radius=18, fill=KEY_HI)
        d.text((cx, y0 - 40 + dy), pressed, font=font(68, "Medium"), fill=WHITE, anchor="mm")


def header(d):
    d.ellipse((50, 83, 114, 147), fill=(38, 38, 38))
    for y in (106, 124):
        d.line((70, y, 94, y), fill=GRAY, width=4)
    d.rounded_rectangle((395, 80, 685, 150), radius=35, fill=(38, 38, 38))
    d.rounded_rectangle((537, 86, 679, 144), radius=29, fill=(62, 62, 62))
    d.text((469, 115), "Chat", font=font(30, "SemiBold"), fill=GRAY, anchor="mm")
    d.text((608, 115), "Code", font=font(30, "Bold"), fill=WHITE, anchor="mm")
    d.ellipse((966, 83, 1030, 147), fill=(38, 38, 38))
    d.rounded_rectangle((986, 103, 1010, 127), radius=6, outline=GRAY, width=3)


# --- effect frames --------------------------------------------------------------
ec = cv2.VideoCapture(EFFECT)
efx = []
while True:
    ok, f = ec.read()
    if not ok:
        break
    efx.append(Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)))
n_out = int(T_CARD * FPS) + len(efx)

CARD0 = (71, 518, 687, 1608)  # small card (9:16) under "Editing with…"


def frame(t):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d)
    if HANDLE:
        instagram(d, 993, 407)
    d.text((1020, 460), HANDLE.upper(), font=font(30, "ExtraBold"), fill=WHITE, anchor="rm")

    typed = CMD[:max(0, min(len(CMD), int((t - T_TYPE) / T_CHAR) + 1))] if t >= T_TYPE else ""
    k = int((t - T_TYPE) / T_CHAR) if T_TYPE <= t < T_TYPE + len(CMD) * T_CHAR else -1
    pressed = CMD[k] if 0 <= k < len(CMD) and (t - T_TYPE) % T_CHAR < 0.08 else None

    # --- composing (before send) ---
    out = ease_inout((t - T_SEND) / 0.35)          # 0 while typing, 1 once sent
    if out < 1:
        dy = int(out * 700)
        fade = int(255 * (1 - out))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        if typed:  # suggestion box shows the skill as soon as "/" is typed
            ld.rounded_rectangle((40, 740, 1040, 870), radius=28, fill=PANEL + (fade,))
            ld.text((74, 787), NAME, font=font(34, "Bold"), fill=WHITE + (fade,), anchor="lm")
            draw_text(ld, (74, 832), DESC, 27, GRAY + (fade,), "SemiBold", "lm")  # Darja ok (Cairo, shaped)
        ld.rounded_rectangle((40, 900, 1040, 1230), radius=30, fill=PANEL + (fade,))
        if typed:
            ld.text((70, 1085), typed, font=font(40, "Bold"), fill=GOLD + (fade,), anchor="lm")
            if (t * 2) % 1 < 0.5 and out == 0:      # blinking cursor
                x = 72 + ld.textlength(typed, font=font(40, "Bold"))
                ld.line((x, 1062, x, 1108), fill=WHITE + (fade,), width=3)
        else:
            ld.text((70, 1085), "Reply to Claude...", font=font(34, "Regular"), fill=GRAY + (fade,), anchor="lm")
        ld.text((70, 1178), "+  ≈", font=font(34, "Regular"), fill=GRAY + (fade,), anchor="lm")
        hit = 1.12 if T_SEND - 0.08 < t < T_SEND + 0.06 else 1.0  # send button press
        s = 30 * hit
        ld.rounded_rectangle((980 - s, 1178 - s, 980 + s, 1178 + s), radius=12, fill=GOLD + (fade,))
        ld.text((980, 1176), "↑", font=font(40, "Bold"), fill=INK + (fade,), anchor="mm")
        if typed:
            a, m = avatar(92, 115)
            m = Image.fromarray((np.asarray(m) * (fade / 255)).astype(np.uint8))
            layer.paste(a, (70, 930), m)
        im.paste(layer, (0, 0), layer)
        keyboard(d, dy, pressed)

    # --- sent: message bubble top right, status line, card ---
    if t >= T_SEND:
        k2 = ease_out((t - T_SEND) / 0.35)
        a, m = avatar(60, 75)
        im.paste(a, (960, int(250 - 30 * (1 - k2))), m)
        d.text((1020, 352), CMD, font=font(26, "Bold"), fill=GOLD, anchor="rm")
        dots = "." * (1 + int(t * 3) % 3)
        d.text((118, 470), f"Editing with {NAME}{dots}", font=font(26, "Regular"), fill=GRAY, anchor="lm")
        ang = t * 4  # spinning gold asterisk
        for j in range(4):
            a1 = ang + j * math.pi / 4
            d.line((88 + 13 * math.cos(a1), 470 + 13 * math.sin(a1), 88 - 13 * math.cos(a1), 470 - 13 * math.sin(a1)),
                   fill=GOLD, width=4)
        if out >= 1:  # small reply bar only once the keyboard is gone
            d.rounded_rectangle((40, 1775, 1040, 1845), radius=35, fill=PANEL)
            d.text((80, 1810), "+  Reply to Claude...", font=font(26, "Regular"), fill=GRAY, anchor="lm")
            d.text((1005, 1808), "↑", font=font(30, "Bold"), fill=GRAY, anchor="mm")

    if t >= T_CARD:
        fx = efx[min(len(efx) - 1, int((t - T_CARD) * FPS))]
        g = ease_inout((t - T_GROW) / D_GROW)
        box = [c0 + (c1 - c0) * g for c0, c1 in zip(CARD0, (0, 0, W, H))]
        x0, y0, x1, y1 = map(int, box)
        card = fx.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        appear = ease_out((t - T_CARD) / 0.4)
        if appear < 1:  # card wakes up from a dark dotted placeholder
            dark = Image.new("RGB", card.size, (40, 40, 40))
            card = Image.blend(dark, card, appear)
        m = Image.new("L", card.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, card.size[0] - 1, card.size[1] - 1), radius=int(36 * (1 - g)), fill=255)
        im.paste(card, (x0, y0), m)
    return im


ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                       "-pix_fmt", "yuv420p", DST], stdin=subprocess.PIPE)
for j in range(n_out):
    ff.stdin.write(frame(j / FPS).tobytes())
ff.stdin.close(); ff.wait()
print(f"frames: {n_out}  ({n_out / FPS:.1f}s)  send at {T_SEND:.2f}s, card {T_CARD:.2f}s, full screen {T_GROW + D_GROW:.2f}s")
