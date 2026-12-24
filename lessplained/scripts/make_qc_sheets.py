#!/usr/bin/env python3
"""Create review sheets from encoded preview MP4s and loop boundary frames."""
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

EP = Path(__file__).resolve().parents[1] / "episodes" / "ep01"
OUT = EP / "visuals" / "contact_sheets"
OUT.mkdir(parents=True, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = ImageFont.truetype(str(EP.parents[1] / "brand/fonts/Outfit-Bold.ttf"), 22)
DATA = json.loads((EP / "visuals/visual_shots.json").read_text())


def extract(video: Path, t: float, dest: Path):
    subprocess.run([FF, "-y", "-ss", f"{max(0, t):.6f}", "-i", str(video),
                    "-frames:v", "1", "-update", "1", str(dest)],
                   check=True, capture_output=True)


def sheet(items, dest: Path, cols=5, cell_w=384, cell_h=216):
    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * cell_w, rows * (cell_h + 34)), "#0B1020")
    draw = ImageDraw.Draw(canvas)
    for i, (image_path, label) in enumerate(items):
        im = Image.open(image_path).convert("RGB")
        im.thumbnail((cell_w, cell_h))
        x = (i % cols) * cell_w
        y = (i // cols) * (cell_h + 34)
        canvas.paste(im, (x + (cell_w - im.width) // 2, y + (cell_h - im.height) // 2))
        draw.text((x + 8, y + cell_h + 5), label, fill="#F8FAFC", font=FONT)
    canvas.save(dest, quality=92)


def main():
    temp = EP / "qc" / "encoded_frames"
    temp.mkdir(parents=True, exist_ok=True)
    videos = [("long", EP / "previews/long_preview_960x540.mp4", DATA["long"])]
    videos += [(v["id"], EP / f"previews/{v['id']}_preview_540x960.mp4", v) for v in DATA["shorts"]]
    for key, video, info in videos:
        items = []
        for i in range(20):
            t = min(info["duration_s"] - 0.05, i * info["duration_s"] / 20)
            p = temp / f"{key}_{i:02d}.jpg"
            extract(video, t, p)
            items.append((p, f"{key}  {t:06.2f}s"))
        sheet(items, OUT / f"encoded_{key}_sheet.jpg",
              cell_w=384 if key == "long" else 216,
              cell_h=216 if key == "long" else 384)
        # Three adjacent encoded frames across a real sub-shot boundary.
        boundary = info["scenes"][1]["shots"][0]["t0"] if len(info["scenes"]) > 1 else 1.0
        boundary_items = []
        for j, t in enumerate([boundary - 1 / 24, boundary, boundary + 1 / 24]):
            p = temp / f"{key}_boundary_{j}.jpg"
            extract(video, max(0, t), p)
            boundary_items.append((p, f"{key} boundary {t:.3f}s"))
        sheet(boundary_items, OUT / f"motion_{key}_boundary.jpg", cols=3,
              cell_w=360 if key == "long" else 270, cell_h=203 if key == "long" else 480)
    # First/last encoded loop pairs, with a simple side-by-side layout.
    loop_items = []
    for key in ["short_1", "short_2", "short_3"]:
        folder = EP / "qc" / "loop_frames" / key
        loop_items.extend([(folder / "first.jpg", f"{key} Frame 0"),
                           (folder / "last.jpg", f"{key} final frame")])
    sheet(loop_items, OUT / "loop_pairs.jpg", cols=2, cell_w=270, cell_h=480)
    print("wrote encoded contact sheets and loop/motion strips to", OUT)


if __name__ == "__main__":
    main()
