---
name: fx
description: 20 video effects for talking-head reels (grid-dive, title-orbit, magnifying-lens, portal, clone-room, infinite-zoom, cube-spin, liquid-glass, screen-in-screen, frame-break, tile-tunnel, depth-ui, vertigo, phone-fan, shatter, spotlight, pull-back-reveal, ribbon-wrap, zoom-through, head-pop-out). Use when the user types /fx, names one of these effects, or asks for one of them on their video.
---

# /fx: 20 video effects

The user gives a talking-head video and an effect name. You make a 9:16 clip with that effect: 1080x1920, 30 fps, H.264, no audio, about 5 s of the video plus a short "Claude screen" intro where `/<effect>` is typed.

Talk to the user in their language (Tunisian Darija if they write in Darija). Keep it short and simple: most users are not programmers.

## The effects
| name | what happens |
|---|---|
| `grid-dive` | A wall of copies of your video; the camera dives into one |
| `title-orbit` | A gold title spins around your head |
| `magnifying-lens` | A glass lens slides over you and zooms in |
| `portal` | A glowing ring; the camera flies through it into your video |
| `clone-room` | Copies of you step out and stand behind you |
| `infinite-zoom` | Your video inside your video, zooming forever |
| `cube-spin` | Your video on a 3D cube that turns to a title card |
| `liquid-glass` | A glass drop stretches into a frosted panel |
| `screen-in-screen` | The camera pulls back: your video plays on a laptop |
| `frame-break` | Your head breaks out of a photo frame |
| `tile-tunnel` | A tunnel of tiles leads into your video |
| `depth-ui` | App windows float around you |
| `vertigo` | The room behind you stretches, you stay still |
| `phone-fan` | Phones fan out like playing cards |
| `shatter` | Your video cracks like glass |
| `spotlight` | A stage light searches and finds you |
| `pull-back-reveal` | Pull back: your video sits in an editing app |
| `ribbon-wrap` | A gold ribbon with words wraps around you |
| `zoom-through` | UI cards fly past, the camera zooms into your video |
| `head-pop-out` | Your head pops out of the frame |

## First run: setup (once)
Everything is free. Check, and install only what is missing:
1. `ffmpeg -version`. Missing: Windows `winget install Gyan.FFmpeg`, Mac `brew install ffmpeg`, Linux `sudo apt install ffmpeg`.
2. Python 3.10+: `python --version` (or `python3`). Missing: Windows `winget install Python.Python.3.12`, Mac `brew install python`.
3. `python -m pip install -r <this folder>/requirements.txt`
4. The body-matte model (~15 MB) downloads by itself the first time `matte.py` runs.

## Make an effect
```bash
python <this folder>/scripts/make_effect.py <name> "<video.mp4>" --ss <start seconds> --t 5 --handle "@theirname" --out "<video folder>/<video name>_<name>.mp4"
```
- Ask once for the user's Instagram name for `--handle` (shown in the intro and in title-orbit, ribbon-wrap, cube-spin, zoom-through). No name: leave it out.
- `--ss`: pick 5 s where the person talks and moves; ask if unsure. `cube-spin`, `phone-fan` and `shatter` also use a second shot (`--alt-ss`, default `--ss` + 10).
- `--no-intro` gives the effect alone, without the Claude screen.
- Vertical (9:16) video works best; 16:9 is reframed automatically.
- Rendering runs on the CPU and takes a few minutes. Run it in the background and tell the user it is working.
- Write the result next to the original video, never over it. The clip has no sound.

## Check before you hand it over
Pull 4-5 frames (`ffmpeg -ss <t> -i out.mp4 -frames:v 1 f.jpg`) and look at them: is the face visible and not cut, does the effect show? If something is wrong, try another `--ss` and say so.

## Code
`scripts/<name with _>.py` is each effect; `scripts/common.py` holds the shared helpers (reframe, face tracking, text with Arabic shaping, writer); `scripts/claude_intro.py` is the intro.
