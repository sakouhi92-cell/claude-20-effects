# 20 Video Effects for Claude 🎬

Drop your video into Claude, type `/fx` and the name of an effect. Claude does the edit.

Made by [@sakouhiwael](https://instagram.com/sakouhiwael) 💛 · Free · No editing app

---

## بالدارجة 🇹🇳

**شنوة هذا؟** 20 effect للريلز متاعك (كيف اللي شفتهم في الريل). تحط الفيديو في Claude، تكتب `/fx` واسم الـ effect، وClaude يعمل المونتاج وحدو.

**كيفاش تركّبو؟** حل **Claude Code** (التطبيق ولا الـ terminal)، واكتبلو الجملة هذي:

> سلام Claude 👋 ركّبلي الـ skill هذا: github.com/sakouhi92-cell/claude-20-effects في ~/.claude/skills/fx

وClaude يركّب كل شي وحدو. من بعد سكّر Claude Code وحلّو من جديد.

**كيفاش تستعملو؟**
1. حط الفيديو متاعك في الشات (drag & drop).
2. اكتب مثلاً:
```
/fx portal من الثانية 3
/fx clone-room
/fx head-pop-out وحط اسمي @myname
```
3. Claude يعطيك فيديو جديد حذا الفيديو الأصلي.

أول مرة Claude يستحق دقيقتين باش يحضّر روحو (ffmpeg وPython). كل شي مجاني.

---

## Install (one line)

```bash
git clone https://github.com/sakouhi92-cell/claude-20-effects ~/.claude/skills/fx
```

On Windows (PowerShell), use `$HOME\.claude\skills\fx` instead of `~/.claude/skills/fx`. Then restart Claude Code.

> Not sure how? Open Claude Code and paste: **"Install the skill from github.com/sakouhi92-cell/claude-20-effects into ~/.claude/skills/fx"**.

## Use it

1. Open Claude Code and drag your video into the chat.
2. Type `/fx` and the effect, e.g. `/fx portal from second 3`.
3. You get a 9:16 clip (1080x1920, about 7 s, no sound) next to your original video.

The first time, Claude sets itself up (about 2 minutes). It needs `ffmpeg` and Python and installs them if they're missing.

Or run it yourself:
```bash
pip install -r requirements.txt
python scripts/make_effect.py portal myvideo.mp4 --ss 3 --handle "@myname"
```

## The 20 effects

| # | Type this | بالدارجة | What happens |
|---|---|---|---|
| 1 | `grid-dive` | حيط فيديوهات والكاميرا تغطس في وحدة | A wall of copies of your video; the camera dives into one |
| 2 | `title-orbit` | عنوان ذهبي يدور على راسك | A gold title spins around your head |
| 3 | `magnifying-lens` | لوبة زجاج تتعدّى عليك وتكبّر | A glass lens slides over you and zooms in |
| 4 | `portal` | حلقة ضو والكاميرا تتعدّى منها | A glowing ring; the camera flies through it into your video |
| 5 | `clone-room` | نسخ منك يوقفو وراك | Copies of you step out and stand behind you |
| 6 | `infinite-zoom` | فيديو في فيديو في فيديو… بلا نهاية | Your video inside your video, zooming forever |
| 7 | `cube-spin` | الفيديو على مكعّب يدور | Your video on a 3D cube that turns to a title card |
| 8 | `liquid-glass` | قطرة زجاج تولّي لوحة | A glass drop stretches into a frosted panel |
| 9 | `screen-in-screen` | الفيديو يطلع في شاشة لابتوب | The camera pulls back: your video plays on a laptop |
| 10 | `frame-break` | راسك يكسّر الإطار | Your head breaks out of a photo frame |
| 11 | `tile-tunnel` | نفق مربّعات يوصلك للفيديو | A tunnel of tiles leads into your video |
| 12 | `depth-ui` | تطبيقات تطفو دايرتك | App windows float around you |
| 13 | `vertigo` | الخلفية تتمطّ وانت ثابت | The room behind you stretches, you stay still |
| 14 | `phone-fan` | تيليفونات تتحلّ كيف الكارطة | Phones fan out like playing cards |
| 15 | `shatter` | الفيديو يتكسّر كيف البلّور | Your video cracks like glass |
| 16 | `spotlight` | ضوء مسرح يلوّج عليك | A stage light searches and finds you |
| 17 | `pull-back-reveal` | الكاميرا ترجع وتبان في المونتاج | Pull back: your video sits in an editing app |
| 18 | `ribbon-wrap` | شريط ذهبي يلتفّ عليك | A gold ribbon with words wraps around you |
| 19 | `zoom-through` | محادثة Claude والكاميرا تدخل للفيديو | UI cards fly past, the camera zooms into your video |
| 20 | `head-pop-out` | راسك يقفز من الإطار | Your head pops out of the frame |

## Credits
Code: MIT (see LICENSE). Fonts: Cairo, Inter, Montserrat (SIL OFL 1.1). Face detection: YuNet (MIT). Body matte: [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting) (GPL-3.0, downloaded on first run, not included).
