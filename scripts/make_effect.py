"""One command per effect: cut -> matte -> effect -> Claude intro.

python make_effect.py <name> <video.mp4> [--ss 2] [--t 5] [--alt-ss 12] [--handle @myname] [--no-intro] [--out file.mp4]
<name> is one of the 20 commands (grid-dive, title-orbit, ...). Output defaults to out/<name>.mp4
(1080x1920, 30fps, H.264, no audio). Works on any talking-head clip; 16:9 input is reframed to 9:16.
"""
import argparse, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from effects_list import EFFECTS  # noqa: E402
ROOT = HERE.parent

ap = argparse.ArgumentParser()
ap.add_argument("name", choices=list(EFFECTS)); ap.add_argument("video")
ap.add_argument("--ss", type=float, default=2.0); ap.add_argument("--t", type=float, default=5.0)
ap.add_argument("--alt-ss", type=float, default=None, help="start of the second shot (cube-spin, phone-fan, shatter)")
ap.add_argument("--handle", default="", help="your Instagram name, shown in the intro and some effects")
ap.add_argument("--no-intro", action="store_true"); ap.add_argument("--out")
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles choke on the Darija text
os.environ["FX_HANDLE"] = a.handle

work = ROOT / "work" / a.name
work.mkdir(parents=True, exist_ok=True)
out = pathlib.Path(a.out) if a.out else ROOT / "out" / f"{a.name}.mp4"
out.parent.mkdir(parents=True, exist_ok=True)


def run(*cmd):
    print(">", " ".join(map(str, cmd)))
    subprocess.run(list(map(str, cmd)), check=True)


def cut(ss, dst):
    run("ffmpeg", "-v", "error", "-y", "-ss", ss, "-t", a.t, "-i", a.video, "-an", "-c:v", "libx264", "-crf", "12", dst)


clip, matte = work / "clip.mp4", work / "matte.mp4"
cut(a.ss, clip)
run(sys.executable, HERE / "matte.py", clip, matte)
extra = []
alt_ss = a.alt_ss if a.alt_ss is not None else a.ss + 10
if a.name in ("cube-spin", "phone-fan", "shatter"):
    clip2, matte2 = work / "clip2.mp4", work / "matte2.mp4"
    cut(alt_ss, clip2)
    run(sys.executable, HERE / "matte.py", clip2, matte2)
    extra = ["--alt", clip2, "--alt-matte", matte2]
fx = work / "fx.mp4" if not a.no_intro else out
run(sys.executable, HERE / (a.name.replace("-", "_") + ".py"), clip, matte, fx, *extra)
if not a.no_intro:
    run(sys.executable, HERE / "claude_intro.py", fx, a.name, EFFECTS[a.name], a.video, out)
print("done:", out)
