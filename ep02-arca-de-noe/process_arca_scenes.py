#!/usr/bin/env python3
"""Convert approved 8s Flow clips for Arca de Noé into 15.0s mute 1920x1080 30fps deliverables."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "cenas_flow_raw"
OUT_DIR = ROOT / "cenas"

FORWARD_SLOW_SCENES = {"arca-cena02", "arca-cena05", "arca-cena08", "arca-cena10"}


def process_clip(stem: str, raw_mp4: Path, out_mp4: Path) -> None:
    if stem in FORWARD_SLOW_SCENES:
        # Smooth forward slow-motion (8s -> 15.0s, never reversing walking/flying scenes)
        vf = "scale=1920:1080:flags=lanczos,setpts=1.875*PTS,fps=30,format=yuv420p"
    else:
        # Seamless forward + reverse palindrome (8s -> ~15.0s at 1.0x speed)
        vf = (
            "scale=1920:1080:flags=lanczos,split[f][r];"
            "[r]reverse,trim=start_frame=2:end_frame=170,setpts=PTS-STARTPTS[rb];"
            "[f][rb]concat=n=2:v=1:a=0,fps=30,format=yuv420p"
        )
    cmd = [
        "ffmpeg", "-y", "-i", str(raw_mp4),
        "-vf", vf, "-t", "15.0", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out_mp4),
    ]
    print(f"Processing {stem} -> {out_mp4.name} (1920x1080, 30fps, 15.0s, mute)...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {stem}:\n{proc.stderr[-1200:]}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for i in range(1, 13):
        stem = f"arca-cena{i:02d}"
        raw_mp4 = RAW_DIR / f"{stem}_flow.mp4"
        if not raw_mp4.exists():
            print(f"[pending] {stem}: waiting for Flow clip")
            continue
        out_mp4 = OUT_DIR / f"{stem}.mp4"
        process_clip(stem, raw_mp4, out_mp4)
        print(f"  -> OK: {out_mp4.name}")


if __name__ == "__main__":
    main()
