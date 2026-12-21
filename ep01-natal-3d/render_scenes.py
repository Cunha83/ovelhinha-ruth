#!/usr/bin/env python3
"""Render mute 15-second 16:9 (1920x1080, 30fps) clips for all generated 3D scenes with smooth continuous motion."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCENES_DIR = ROOT / "assets" / "scenes"
OUT_DIR = ROOT / "cenas"

DURATION = 15.0
FPS = 30
WIDTH = 1920
HEIGHT = 1080
TOTAL_FRAMES = int(DURATION * FPS)

MOTIONS = {
    "cena01": "push_in",
    "cena02": "pan_right",
    "cena03": "pan_left",
    "cena04": "push_in",
    "cena05": "push_in",
    "cena06": "zoom_out",
    "cena07": "push_in",
    "cena08": "pan_right",
    "cena09": "pan_left",
    "cena10": "push_in",
    "cena11": "zoom_out",
    "cena12": "push_in",
}


def render_scene(img_path: Path, out_mp4: Path, motion: str) -> None:
    up_w, up_h = WIDTH * 2, HEIGHT * 2
    if motion == "push_in":
        zp = f"zoompan=z='1+0.07*(on/{TOTAL_FRAMES})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={TOTAL_FRAMES}:s={WIDTH}x{HEIGHT}:fps={FPS}"
    elif motion == "zoom_out":
        zp = f"zoompan=z='1.07-0.07*(on/{TOTAL_FRAMES})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={TOTAL_FRAMES}:s={WIDTH}x{HEIGHT}:fps={FPS}"
    elif motion == "pan_right":
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*(on/{TOTAL_FRAMES})':y='ih/2-(ih/zoom/2)':d={TOTAL_FRAMES}:s={WIDTH}x{HEIGHT}:fps={FPS}"
    else:
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*(1-on/{TOTAL_FRAMES})':y='ih/2-(ih/zoom/2)':d={TOTAL_FRAMES}:s={WIDTH}x{HEIGHT}:fps={FPS}"

    vf = f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase,crop={up_w}:{up_h},{zp},format=yuv420p"
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(img_path),
        "-vf", vf,
        "-t", f"{DURATION:.2f}",
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    print(f"Rendering {out_mp4.name} ({motion}, {DURATION:.1f}s mute)...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {out_mp4.name}:\n{proc.stderr[-1000:]}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for i in range(1, 13):
        stem = f"cena{i:02d}"
        img = next((SCENES_DIR / f"{stem}{ext}" for ext in (".png", ".jpg", ".jpeg", ".webp") if (SCENES_DIR / f"{stem}{ext}").exists()), None)
        if img is None:
            print(f"[pending] {stem}: image not yet generated")
            continue
        out_mp4 = OUT_DIR / f"{stem}.mp4"
        render_scene(img, out_mp4, MOTIONS[stem])
        print(f"  -> OK: {out_mp4}")


if __name__ == "__main__":
    main()
