"""Body matte for a clip (Robust Video Matting, ONNX, CPU).

python matte.py <in.mp4> <matte.mp4> [--ss 2 --t 5]
Writes a grayscale video: white = me, black = background. Same size/fps as the input.
"""
import argparse, pathlib, subprocess
import cv2, numpy as np, onnxruntime as ort

MODEL = pathlib.Path(__file__).resolve().parents[1] / "models/rvm_mobilenetv3_fp32.onnx"
URL = "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"
if not MODEL.exists():  # first run: download Robust Video Matting (GPL-3.0, ~15 MB), not shipped in this repo
    import urllib.request
    print("downloading", URL)
    urllib.request.urlretrieve(URL, MODEL)
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--ss", type=float, default=0); ap.add_argument("--t", type=float, default=0)
ap.add_argument("--ratio", type=float, default=0.4)
a = ap.parse_args()

cap = cv2.VideoCapture(a.src)
fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(3)), int(cap.get(4))
cap.set(cv2.CAP_PROP_POS_FRAMES, round(a.ss * fps))
n = round(a.t * fps) if a.t else int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

sess = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
ratio = np.array([a.ratio], np.float32)

# raw gray frames -> ffmpeg (near-lossless so the edges stay clean)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}",
                       "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", a.dst],
                      stdin=subprocess.PIPE)
for i in range(n):
    ok, img = cap.read()
    if not ok:
        break
    x = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255.0
    _, pha, *rec = sess.run(None, {"src": x, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3],
                                   "downsample_ratio": ratio})
    ff.stdin.write((pha[0, 0] * 255).clip(0, 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
print("matte frames:", i + 1)
