# Video Teardown Sheet

A local script and a short AI prompt that turn any ad or short video into timestamped contact sheets, so you can read the structure of the video in one look.

![Video Teardown Sheet demo](docs/demo.gif)

I use it to take apart ads and short-form videos before I write a single line of my own. Watching a 40 second video three times is slow and you still miss the cut that mattered. A sheet shows the hook frame, every scene change, and the pacing at a glance.

## What you get

- `teardown_sheet.py` takes a video and writes one or more JPG sheets of up to 12 frames, each labelled with its timestamp, plus a `_times.json` with the same timestamps.
- A `grab` command pulls any single frame at full size when something on a sheet is worth a closer look.
- `skill/SKILL.md` is a prompt you can drop into an AI coding agent or paste into a chat with an image-capable model. It reads the sheets and returns a beat-by-beat breakdown.

Nothing is uploaded anywhere. The script only calls `ffmpeg` and `ffprobe` on your machine.

## Setup

```
brew install ffmpeg        # or: apt install ffmpeg
pip install -r requirements.txt
```

## Use it

```
python3 teardown_sheet.py sheet my-ad.mp4 out/
python3 teardown_sheet.py grab my-ad.mp4 6.4 out/hook-detail.jpg
```

Options for `sheet`:

| Option | Default | What it changes |
|---|---|---|
| `--step` | 3 | Seconds between fixed frames, on top of scene changes |
| `--scene` | 0.25 | Scene-change sensitivity. Lower finds more cuts |
| `--per-sheet` | 12 | Frames per sheet |

Fast-cut videos need `--scene 0.35` or the sheet fills with near duplicates. Slow talking-head videos work well with `--step 5`.

## Reading a sheet

Start with the first two frames. If you cannot tell what the video is about from them, the viewer could not either. Then count the cuts. Then look for the frame where the offer or the proof appears and write down its timestamp.

`skill/SKILL.md` automates that reading. Give it the sheets and the `_times.json`, and it returns the hook, the structure, the proof, the call to action, and what is worth borrowing.

## Limits

- It sees frames, not sound. Add the transcript if the words carry the video.
- Scene detection can miss soft dissolves. Lower `--scene` or shrink `--step`.
- Only analyse videos you are allowed to analyse, and use the result for learning, not for copying.

## Licence

MIT. See `LICENSE`.
