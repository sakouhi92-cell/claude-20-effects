"""vertigo: a black/gold grid room opens behind me, then dolly-zooms (the room stretches away) while I keep my size.

python vertigo.py <clip.mp4> <matte.mp4> <out.mp4>
Output: 1080x1920, 30fps, H.264, no audio.
"""
import subprocess, sys
import cv2, numpy as np

SRC, MATTE, DST = sys.argv[1:4]
W, H, FPS = 1080, 1920, 30
GOLD = np.array([0, 183, 245], np.float32) / 255   # #F5B700 (BGR)
INK = np.array([17, 17, 17], np.float32) / 255     # #111

# --- reframe 16:9 -> 9:16: scale 1.6, center on me, table line sits just under the bottom edge
SCALE, OFF_Y = 1.6, 800


def reframe(img, interp=cv2.INTER_LANCZOS4):
    big = cv2.resize(img, None, fx=SCALE, fy=SCALE, interpolation=interp)
    x0 = (big.shape[1] - W) // 2
    big = big[:, x0:x0 + W]
    out = np.empty((H, W) + big.shape[2:], big.dtype)
    out[OFF_Y:] = big[:H - OFF_Y]
    if big.ndim == 2:  # matte: nothing of me up there
        out[:OFF_Y] = 0
        return out
    # fill the top with the wall colour: first rows, blurred sideways so my head never smears in
    row = cv2.GaussianBlur(big[:4].mean(0, keepdims=True).astype(np.float32), (0, 0), 120)
    fill = np.repeat(row, OFF_Y, 0) * np.linspace(0.88, 1.0, OFF_Y)[:, None, None]  # a bit darker up top
    out[:OFF_Y] = fill.astype(big.dtype)
    seam = np.linspace(0, 1, 48)[:, None, None]  # soft join, no hard line at OFF_Y
    out[OFF_Y:OFF_Y + 48] = (row * (1 - seam) + out[OFF_Y:OFF_Y + 48] * seam).astype(big.dtype)
    return out


# --- tunnel ---------------------------------------------------------------
VP = np.array([540.0, 930.0])     # vanishing point, just behind my head
F = 560.0                         # focal length: z=1 ring fills the screen width
HW, HH = 1.0, 1.85                # tunnel half-width / half-height (tall like the screen)
NX, NY = 5, 9                     # tiles across / up each wall
rng = np.random.default_rng(7)
LIT = rng.random((64, 4, 12)) < 0.12   # a few tiles glow gold


def proj(x, y, z, cam=0.0):
    # dolly zoom: camera sits at `cam` on the z axis, focal grows so the plane at z=1 (me) keeps its size
    f = F * (1 - cam)
    return VP + np.array([x, y]) * f / (z - cam)


def wall_quads(z0, z1, cam):
    """4 walls, each split into tiles; yields (wall, index, 4 corners)."""
    for k in range(NX):  # top / bottom
        xa, xb = -HW + 2 * HW * k / NX, -HW + 2 * HW * (k + 1) / NX
        for wall, y in ((0, -HH), (1, HH)):
            yield wall, k, [proj(xa, y, z0, cam), proj(xb, y, z0, cam), proj(xb, y, z1, cam), proj(xa, y, z1, cam)]
    for k in range(NY):  # left / right
        ya, yb = -HH + 2 * HH * k / NY, -HH + 2 * HH * (k + 1) / NY
        for wall, x in ((2, -HW), (3, HW)):
            yield wall, k, [proj(x, ya, z0, cam), proj(x, yb, z0, cam), proj(x, yb, z1, cam), proj(x, ya, z1, cam)]


def room(t):
    img = np.zeros((H, W, 3), np.float32)
    # camera starts 2.5 back (zoomed in), dollies forward to 0 (zoomed out): the room stretches away
    cam = -2.5 * (1 - ease_inout((t - 1.3) / 3.2))
    for i in range(16, -1, -1):                        # far -> near (painter's order)
        z0, z1 = 0.5 + i, 1.5 + i
        fog = np.exp(-0.2 * (z0 + z1) / 2)
        for wall, k, pts in wall_quads(z0, z1, cam):
            p = np.array(pts, np.int32)
            lit = LIT[i % 64, wall, k % 12]
            pulse = 0.55 + 0.45 * np.sin(6 * t + i + k)
            fill = (GOLD * 0.35 * pulse if lit else INK * (1.4 if (i + k) % 2 else 0.8)) * fog
            cv2.fillConvexPoly(img, p, fill.tolist(), cv2.LINE_AA)
            cv2.polylines(img, [p], True, (GOLD * fog * 0.9).tolist(), 2, cv2.LINE_AA)
    glow = cv2.GaussianBlur(img, (0, 0), 9)            # soft bloom on the gold lines
    return np.clip(img + glow * 0.6, 0, 1)


def ease_out(x):
    x = np.clip(x, 0, 1)
    return 1 - (1 - x) ** 3


def ease_inout(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# --- render -------------------------------------------------------------------
cap, mcap = cv2.VideoCapture(SRC), cv2.VideoCapture(MATTE)
src_fps = cap.get(cv2.CAP_PROP_FPS)
n_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
frames, mattes = [], []
for _ in range(n_src):
    ok, f = cap.read(); ok2, m = mcap.read()
    if not (ok and ok2):
        break
    frames.append(f); mattes.append(m[..., 0])
n_out = int(len(frames) / src_fps * FPS)

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                       "-pix_fmt", "yuv420p", "-r", str(FPS), DST], stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:H, 0:W]
dist = np.hypot(xx - VP[0], yy - VP[1])
BOTTOM_FADE = np.clip((H - 20 - yy) / 120, 0, 1)[..., None]  # no gold rim where I'm cut by the frame edge

for j in range(n_out):
    t = j / FPS
    si = min(int(t * src_fps), len(frames) - 1)       # 24fps source -> 30fps out
    fg = reframe(frames[si]).astype(np.float32) / 255
    a = reframe(mattes[si], cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    a[:OFF_Y] = 0                                       # the stretched top has no me in it

    # background: original beige -> tunnel through a circle that opens from behind my head
    r = ease_out((t - 0.5) / 0.9) * 2300
    reveal = np.clip((r - dist) / 40, 0, 1)[..., None]
    bg = fg * (1 - reveal) + room(t) * reveal
    ring = np.exp(-((dist - r) / 14) ** 2)[..., None] * (0 < r < 2200)
    bg = bg + GOLD * ring * 1.2

    # gold rim behind me so I pop off the dark tunnel
    rim = np.clip(cv2.GaussianBlur(a, (0, 0), 12)[..., None] * 1.6 - a, 0, 1) * reveal * BOTTOM_FADE
    bg = bg * (1 - rim * 0.7) + GOLD * rim * 0.7

    out = fg * a + bg * (1 - a)
    ff.stdin.write((np.clip(out, 0, 1) * 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
print("frames out:", n_out)
