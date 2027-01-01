#!/usr/bin/env python3
"""Turn a short video or ad into timestamped contact sheets.

A frame is taken at the first moment, at every scene change, and every N seconds.
Each sheet holds up to 12 frames with their timestamps, so you (or an AI model)
can read the whole structure of a video in one look. Everything runs locally.

Usage:
  python3 teardown_sheet.py sheet VIDEO.mp4 OUT_DIR [--step 3] [--scene 0.25] [--per-sheet 12]
  python3 teardown_sheet.py grab VIDEO.mp4 SECONDS DEST.jpg [--width 540]

Needs: ffmpeg and ffprobe on PATH, and Pillow (pip install pillow).
"""
import argparse
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


def duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", video], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def scene_times(video, threshold):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-vf",
                        f"select='gt(scene,{threshold})',showinfo", "-vsync", "vfr",
                        "-f", "null", "-"], capture_output=True, text=True)
    return [float(t) for t in re.findall(r"pts_time:([0-9.]+)", p.stderr)]


def pick_times(video, step, threshold, min_gap=0.8):
    dur = duration(video)
    times = sorted(set([0.5] + scene_times(video, threshold)
                       + [t * step for t in range(1, int(dur // step) + 1)]))
    picked = []
    for t in times:
        if t >= dur - 0.05:
            continue
        if picked and t - picked[-1] < min_gap:
            continue
        picked.append(round(t, 2))
    return picked


def grab(video, t, dest, width):
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", video,
                    "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "4", dest],
                   check=True)


def label_font(size):
    for path in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/System/Library/Fonts/Helvetica.ttc",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_sheets(video, outdir, step, threshold, per_sheet, thumb_w=270, cols=4):
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(video))[0]
    times = pick_times(video, step, threshold)
    tmp = os.path.join(outdir, f"_{base}_tmp")
    os.makedirs(tmp, exist_ok=True)
    thumbs = []
    for i, t in enumerate(times):
        fp = os.path.join(tmp, f"{i:03d}.jpg")
        grab(video, t, fp, thumb_w)
        thumbs.append((t, fp))
    font = label_font(22)
    sheets = []
    for s in range(0, len(thumbs), per_sheet):
        chunk = thumbs[s:s + per_sheet]
        ims = [Image.open(fp) for _, fp in chunk]
        th = max(im.height for im in ims)
        rows = (len(chunk) + cols - 1) // cols
        label_h = 30
        canvas = Image.new("RGB", (cols * thumb_w, rows * (th + label_h)), "white")
        draw = ImageDraw.Draw(canvas)
        for k, ((t, _), im) in enumerate(zip(chunk, ims)):
            x, y = (k % cols) * thumb_w, (k // cols) * (th + label_h)
            canvas.paste(im, (x, y + label_h))
            draw.text((x + 6, y + 4), f"{t:.1f}s", fill="black", font=font)
        dest = os.path.join(outdir, f"{base}_sheet{s // per_sheet + 1}.jpg")
        canvas.save(dest, quality=80)
        sheets.append(dest)
    for _, fp in thumbs:
        os.remove(fp)
    os.rmdir(tmp)
    with open(os.path.join(outdir, f"{base}_times.json"), "w") as fh:
        json.dump({"video": video, "times": times, "sheets": sheets}, fh, indent=1)
    return sheets, times


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("sheet")
    a.add_argument("video"); a.add_argument("outdir")
    a.add_argument("--step", type=float, default=3.0, help="seconds between fixed frames")
    a.add_argument("--scene", type=float, default=0.25, help="scene-change threshold, lower is more sensitive")
    a.add_argument("--per-sheet", type=int, default=12)
    g = sub.add_parser("grab")
    g.add_argument("video"); g.add_argument("t", type=float); g.add_argument("dest")
    g.add_argument("--width", type=int, default=540)
    args = ap.parse_args()
    if args.cmd == "sheet":
        sheets, times = make_sheets(args.video, args.outdir, args.step, args.scene, args.per_sheet)
        print(f"{len(times)} frames, {len(sheets)} sheets:")
        for s in sheets:
            print(" ", s)
    else:
        grab(args.video, args.t, args.dest, args.width)
        print(args.dest)


if __name__ == "__main__":
    sys.exit(main())
