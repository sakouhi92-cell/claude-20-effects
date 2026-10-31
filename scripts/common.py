"""Shared helpers for the 20 effects: load clip + matte, 9:16 reframe, head tracking, text, easing, writer.

Every effect script: python <effect>.py <clip.mp4> <matte.mp4> <out.mp4> [--alt clip2.mp4 --alt-matte matte2.mp4]
All images are float32 BGR in 0..1, size 1080x1920. Output 30fps H.264, no audio.
"""
import argparse, math, os, pathlib, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import arabic_reshaper
from bidi.algorithm import get_display

W, H, FPS = 1080, 1920, 30
ROOT = pathlib.Path(__file__).resolve().parents[1]
CAIRO = str(ROOT / "fonts/Cairo.ttf")
INTER = str(ROOT / "fonts/Inter.ttf")
MONT = str(ROOT / "fonts/Montserrat.ttf")
YUNET = str(ROOT / "models/yunet.onnx")
HANDLE = os.environ.get("FX_HANDLE", "")  # your Instagram name, e.g. @myname (make_effect.py --handle)

# brand (RGB for PIL, BGR float for numpy)
GOLD_RGB, INK_RGB, BEIGE_RGB, WHITE_RGB = (245, 183, 0), (17, 17, 17), (205, 160, 115), (245, 245, 245)
def bgr(rgb): return np.array(rgb[::-1], np.float32) / 255
GOLD, INK, BEIGE, WHITE = bgr(GOLD_RGB), bgr(INK_RGB), bgr(BEIGE_RGB), bgr(WHITE_RGB)


# --- easing -------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0): return np.clip(x, a, b)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in(x): x = clamp(x); return x ** 3
def ease_inout(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k


def spring(x, freq=2.2, damp=5.0):
    """0 -> 1 with overshoot (x in seconds since start)."""
    if x <= 0:
        return 0.0
    return 1 - math.exp(-damp * x) * math.cos(2 * math.pi * freq * x)


# --- reframe 16:9 -> 9:16 (same framing for every effect) ----------------------
SCALE, OFF_Y = 1.6, 800


def reframe(img):
    big = cv2.resize(img, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_LANCZOS4 if img.ndim == 3 else cv2.INTER_LINEAR)
    x0 = (big.shape[1] - W) // 2
    big = big[:, x0:x0 + W]
    out = np.zeros((H, W) + big.shape[2:], big.dtype)
    out[OFF_Y:] = big[:H - OFF_Y]
    if big.ndim == 2:
        return out
    row = cv2.GaussianBlur(big[:4].mean(0, keepdims=True).astype(np.float32), (0, 0), 120)
    out[:OFF_Y] = (np.repeat(row, OFF_Y, 0) * np.linspace(0.88, 1.0, OFF_Y)[:, None, None]).astype(big.dtype)
    seam = np.linspace(0, 1, 48)[:, None, None]
    out[OFF_Y:OFF_Y + 48] = (row * (1 - seam) + out[OFF_Y:OFF_Y + 48] * seam).astype(big.dtype)
    return out


def to_vertical_xy(x, y):
    """720p source coords -> 1080x1920 coords."""
    return x * SCALE - (1280 * SCALE - W) / 2, y * SCALE + OFF_Y


class Clip:
    """Source frames (24fps) sampled at 30fps, reframed to 9:16, with matte and tracked head."""

    def __init__(self, path, matte):
        cap, mcap = cv2.VideoCapture(path), cv2.VideoCapture(matte)
        self.fps = cap.get(cv2.CAP_PROP_FPS)
        self.raw, self.mraw = [], []
        while True:
            ok, f = cap.read(); ok2, m = mcap.read()
            if not (ok and ok2):
                break
            self.raw.append(f); self.mraw.append(m[..., 0])
        self.dur = len(self.raw) / self.fps
        self.n = int(self.dur * FPS)
        self._cache = {}
        self.heads = self._track_heads()

    def idx(self, t):
        return int(clamp(t, 0, self.dur - 1e-3) * self.fps)

    def get(self, t):
        """(frame float BGR HxWx3, alpha HxWx1) at time t."""
        i = self.idx(t)
        if i not in self._cache:
            f = reframe(self.raw[i]).astype(np.float32) / 255
            a = reframe(self.mraw[i]).astype(np.float32)[..., None] / 255
            if len(self._cache) > 6:
                self._cache.pop(next(iter(self._cache)))
            self._cache[i] = (f, a)
        return self._cache[i]

    def landscape(self, t):
        return self.raw[self.idx(t)].astype(np.float32) / 255

    def _track_heads(self):
        det = cv2.FaceDetectorYN.create(YUNET, "", (1280, 720), 0.6)
        pts, last = [], (640, 200, 150)
        for f in self.raw:
            det.setInputSize((f.shape[1], f.shape[0]))
            _, faces = det.detect(f)
            if faces is not None and len(faces):
                x, y, w, h = faces[0][:4]
                last = (x + w / 2, y + h / 2, h)
            pts.append(last)
        pts = np.array(pts, np.float32)
        k = np.ones(5) / 5  # smooth jitter
        for c in range(3):
            pts[:, c] = np.convolve(np.pad(pts[:, c], 2, mode="edge"), k, "valid")
        return pts

    def head(self, t):
        """(cx, cy, face_height) of my face in 1080x1920 coords."""
        x, y, h = self.heads[self.idx(t)]
        vx, vy = to_vertical_xy(x, y)
        return float(vx), float(vy), float(h * SCALE)


# --- compositing ------------------------------------------------------------------
def over(dst, src, alpha):
    """alpha-blend src over dst (alpha HxWx1 or scalar)."""
    return src * alpha + dst * (1 - alpha)


def paste_rgba(dst, rgba, x, y, opacity=1.0):
    """paste an RGBA float (BGR+A, 0..1) array onto dst at top-left (x, y), clipped to the frame."""
    h, w = rgba.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return dst
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4] * opacity
    if dst.shape[2] == 4:  # RGBA layer, premultiplied: finish with  layer[..., :3] + img * (1 - layer[..., 3:])
        dst[y0:y1, x0:x1, :3] = s[..., :3] * a + dst[y0:y1, x0:x1, :3] * (1 - a)
        dst[y0:y1, x0:x1, 3:] = a + dst[y0:y1, x0:x1, 3:] * (1 - a)
        return dst
    dst[y0:y1, x0:x1] = s[..., :3] * a + dst[y0:y1, x0:x1] * (1 - a)
    return dst


def flatten(img, layer):
    return layer[..., :3] + img * (1 - layer[..., 3:])


def pil_to_rgba(im):
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    return np.dstack([a[..., 2], a[..., 1], a[..., 0], a[..., 3]])


def rgba_transform(rgba, scale=1.0, rot=0.0):
    """scale + rotate (deg) an RGBA array around its centre; returns a new, bigger-if-needed array."""
    h, w = rgba.shape[:2]
    c, s = abs(math.cos(math.radians(rot))), abs(math.sin(math.radians(rot)))
    nw, nh = int((w * c + h * s) * scale) + 2, int((w * s + h * c) * scale) + 2
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(rgba, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def place(dst, rgba, cx, cy, scale=1.0, rot=0.0, opacity=1.0):
    if scale <= 0.01 or opacity <= 0:
        return dst
    r = rgba_transform(rgba, scale, rot) if (scale != 1.0 or rot) else rgba
    return paste_rgba(dst, r, cx - r.shape[1] / 2, cy - r.shape[0] / 2, opacity)


def warp_quad(dst, img, quad, alpha=None, opacity=1.0):
    """perspective-map img (h x w x 3) onto quad [(x,y) TL, TR, BR, BL] of dst."""
    h, w = img.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(src, np.float32(quad))
    q = np.float32(quad)
    x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, dst.shape[1]), min(y1, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return dst
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64) @ M
    warped = cv2.warpPerspective(img, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    a = np.ones((h, w), np.float32) if alpha is None else alpha.reshape(h, w)
    wa = cv2.warpPerspective(a, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)[..., None] * opacity
    dst[y0:y1, x0:x1] = warped * wa + dst[y0:y1, x0:x1] * (1 - wa)
    return dst


def rounded_mask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    r = int(max(0, min(r, w // 2, h // 2)))
    cv2.rectangle(m, (r, 0), (w - r - 1, h - 1), 255, -1, cv2.LINE_AA)
    cv2.rectangle(m, (0, r), (w - 1, h - r - 1), 255, -1, cv2.LINE_AA)
    for cx, cy in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32)[..., None] / 255


def shadow(dst, mask_full, blur=30, strength=0.55, dy=20):
    """darken dst under a (H x W x 1) mask, offset down and blurred."""
    s = np.roll(cv2.GaussianBlur(mask_full, (0, 0), blur)[..., None] if mask_full.ndim == 3 else
                cv2.GaussianBlur(mask_full, (0, 0), blur), dy, axis=0)
    if s.ndim == 2:
        s = s[..., None]
    return dst * (1 - s * strength)


def glow(img, sigma=12, amount=0.8):
    return np.clip(img + cv2.GaussianBlur(img, (0, 0), sigma) * amount, 0, 1)


def grade(img, kind):
    if kind == "gray":
        g = img.mean(2, keepdims=True); return np.repeat(g, 3, 2) * 0.95
    if kind == "gold":  # black -> gold duotone
        g = img.mean(2, keepdims=True); return INK * (1 - g) + GOLD * g
    if kind == "dark":
        return img * 0.45
    if kind == "warm":
        return np.clip(img * np.array([0.85, 1.0, 1.12], np.float32), 0, 1)
    if kind == "cool":
        return np.clip(img * np.array([1.1, 1.0, 0.85], np.float32), 0, 1)
    return img


# --- text ------------------------------------------------------------------------
def _font(path, size, weight):
    f = ImageFont.truetype(path, int(size))
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def is_arabic(s): return any("\u0600" <= ch <= "\u06ff" for ch in s)


def _cairo_cmap():
    from fontTools.ttLib import TTFont
    return set(TTFont(CAIRO)["cmap"].getBestCmap())


_CMAP = None


def shape_ar(s):
    """reshape + bidi; presentation forms Cairo lacks fall back to the base letter."""
    import unicodedata
    global _CMAP
    _CMAP = _CMAP or _cairo_cmap()
    out = []
    for ch in get_display(arabic_reshaper.reshape(s)):
        if ord(ch) not in _CMAP:
            dec = unicodedata.decomposition(ch).split()
            if dec and dec[0].startswith("<"):
                ch = "".join(chr(int(c, 16)) for c in dec[1:])
        out.append(ch)
    return "".join(out)


def text_rgba(s, size, color=GOLD_RGB, weight="Black", font=None, glow_px=0, stroke=0, stroke_color=INK_RGB):
    """text -> RGBA array. Arabic (Darja) goes through Cairo with shaping; Latin uses Montserrat."""
    path = font or (CAIRO if is_arabic(s) else MONT)
    f = _font(path, size, weight)
    if is_arabic(s):
        s = shape_ar(s)
    pad = int(size * 0.4) + glow_px * 2 + stroke
    l, t, r, b = f.getbbox(s, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), s, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=stroke_color + (255,))
    if glow_px:
        g = im.filter(ImageFilter.GaussianBlur(glow_px))
        im = Image.alpha_composite(g, im)
    return pil_to_rgba(im)


def draw_text(d, xy, s, size, color=WHITE_RGB, weight="Bold", anchor="la", font=None):
    """draw on a PIL ImageDraw; Arabic is shaped and set in Cairo."""
    ar = is_arabic(s)
    f = _font(font or (CAIRO if ar else MONT), size, weight)
    d.text(xy, shape_ar(s) if ar else s, font=f, fill=color if len(color) == 4 else color + (255,), anchor=anchor)


def glass_card(w, h, r=34, fill=(26, 26, 26, 235), edge=(255, 255, 255, 40)):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=fill, outline=edge, width=2)
    return im, d


# --- io --------------------------------------------------------------------------------
def args(extra=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("matte"); ap.add_argument("out")
    ap.add_argument("--alt"); ap.add_argument("--alt-matte")
    ap.add_argument("--dur", type=float, default=5.0)
    for e in extra or []:
        ap.add_argument(*e[0], **e[1])
    return ap.parse_args()


class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16",
                                   "-preset", "medium", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
        self.n = 0

    def write(self, img):
        self.p.stdin.write((np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes()); self.n += 1

    def close(self):
        self.p.stdin.close(); self.p.wait(); print("frames:", self.n)


def render(fn, out, dur):
    w = Writer(out)
    for j in range(int(dur * FPS)):
        w.write(fn(j / FPS))
    w.close()
