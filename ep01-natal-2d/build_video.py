#!/usr/bin/env python3
"""Render Ovelhinha Lili 16:9 long video, 1280x720 thumbnail, and two 9:16 Shorts using FFmpeg."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIO_DIR = ROOT / "audio"
SCENES_DIR = ROOT / "assets" / "scenes"
SHORTS_DIR = ROOT / "assets" / "shorts"
WORK_DIR = ROOT / "work"


def run_ffmpeg(cmd: list[str], desc: str) -> None:
    print(f"[ffmpeg] {desc}...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({desc}):\n{proc.stderr[-1500:]}")


def find_image(directory: Path, stem: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = directory / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def render_animated_clip(
    img_path: Path,
    out_mp4: Path,
    duration: float,
    width: int,
    height: int,
    motion_kind: str = "zoom_in",
    snow: bool = False,
    fps: int = 30,
) -> None:
    """Animate a still illustration with ultra-smooth zoom/pan at 30fps."""
    total_frames = max(1, int(round(duration * fps)))
    # Render zoompan at 2x resolution then downscale for subpixel-smooth, zero-jitter motion
    up_w = width * 2
    up_h = height * 2

    if motion_kind == "zoom_in":
        zp = f"zoompan=z='1+0.06*(on/{total_frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
    elif motion_kind == "zoom_out":
        zp = f"zoompan=z='1.06-0.06*(on/{total_frames})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
    elif motion_kind == "pan_right":
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*(on/{total_frames})':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"
    else:  # pan_left
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*(1-on/{total_frames})':y='ih/2-(ih/zoom/2)':d={total_frames}:s={width}x{height}:fps={fps}"

    vf_parts = [
        f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase",
        f"crop={up_w}:{up_h}",
        zp,
        "format=yuv420p",
    ]
    if snow:
        # Subtle warm gentle sparkle/snow dots using noise + threshold blend is avoided; keep clean storybook glow
        vf_parts.insert(-1, "eq=brightness=0.01:saturation=1.03")

    vf = ",".join(vf_parts)
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(img_path),
            "-vf",
            vf,
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ],
        f"clip {out_mp4.name} ({duration:.2f}s)",
    )


def concat_with_xfade(clips: list[tuple[Path, float]], out_video: Path, fade_dur: float = 0.7) -> None:
    """Concatenate video clips with smooth cross-dissolve transitions."""
    if len(clips) == 1:
        subprocess.run(["ffmpeg", "-y", "-i", str(clips[0][0]), "-c", "copy", str(out_video)], check=True)
        return

    inputs = []
    for p, _ in clips:
        inputs.extend(["-i", str(p)])

    filter_lines = []
    prev_label = "[0:v]"
    offset = clips[0][1] - fade_dur
    for i in range(1, len(clips)):
        out_label = "[vout]" if i == len(clips) - 1 else f"[vx{i}]"
        filter_lines.append(
            f"{prev_label}[{i}:v]xfade=transition=fade:duration={fade_dur:.3f}:offset={offset:.3f}{out_label}"
        )
        prev_label = out_label
        offset += clips[i][1] - fade_dur

    filter_complex = ";".join(filter_lines)
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(out_video),
        ],
        f"xfade {out_video.name}",
    )


def mix_audio_and_mux(
    video_in: Path,
    vo_segments: list[tuple[Path, float]],
    music_wav: Path,
    total_dur: float,
    out_mp4: Path,
    target_lufs: float = -16.0,
) -> None:
    """Place VO segments at exact timestamps, loop soft Christmas music at -26 dB, and mux with video."""
    inputs = ["-i", str(video_in), "-stream_loop", "-1", "-i", str(music_wav)]
    filter_parts = []
    vo_labels = []
    for idx, (vo_path, start_sec) in enumerate(vo_segments):
        in_idx = idx + 2
        inputs.extend(["-i", str(vo_path)])
        delay_ms = int(round(start_sec * 1000))
        lbl = f"[vo{idx}]"
        filter_parts.append(f"[{in_idx}:a]aresample=48000,adelay={delay_ms}|{delay_ms}{lbl}")
        vo_labels.append(lbl)

    vo_mix = "".join(vo_labels) + f"amix=inputs={len(vo_labels)}:duration=longest:normalize=0[vomix]"
    filter_parts.append(vo_mix)
    # Music warm and gently audible throughout the entire video (~-18 to -22 dB below voice) with fade-in 2s and fade-out 3s
    fade_out_start = max(0.0, total_dur - 3.0)
    filter_parts.append(
        f"[1:a]aresample=48000,atrim=0:{total_dur:.3f},volume=0.14,"
        f"afade=t=in:st=0:d=2.0,afade=t=out:st={fade_out_start:.3f}:d=3.0[mus]"
    )
    filter_parts.append(
        f"[vomix][mus]amix=inputs=2:duration=longest:normalize=0,"
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11[aout]"
    )

    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            f"{total_dur:.3f}",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        f"mux {out_mp4.name}",
    )


def build_shorts(manifest: dict) -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    music_wav = AUDIO_DIR / manifest["music_file"]

    # Short 1: Scenes 6 + 7 (9:16, 1080x1920, <= 40s)
    s6_img = find_image(SHORTS_DIR, "s06_9x16")
    s7_img = find_image(SHORTS_DIR, "s07_9x16")
    if s6_img and s7_img:
        s1_info = manifest["shorts"]["short1"]
        d6 = s1_info["s06_duration"]
        d7 = s1_info["s07_duration"]
        gap = s1_info["gap"]
        tail = s1_info["tail"]
        fade = 0.6

        c1_dur = d6 + gap + fade / 2
        c2_dur = d7 + tail + fade / 2
        c1_mp4 = WORK_DIR / "short1_c1.mp4"
        c2_mp4 = WORK_DIR / "short1_c2.mp4"
        render_animated_clip(s6_img, c1_mp4, c1_dur, 1080, 1920, motion_kind="zoom_in")
        render_animated_clip(s7_img, c2_mp4, c2_dur, 1080, 1920, motion_kind="zoom_out")

        vid_only = WORK_DIR / "short1_vid.mp4"
        concat_with_xfade([(c1_mp4, c1_dur), (c2_mp4, c2_dur)], vid_only, fade_dur=fade)
        total_s1 = c1_dur + c2_dur - fade
        mix_audio_and_mux(
            vid_only,
            [
                (AUDIO_DIR / "short1_s06_vo.mp3", 0.15),
                (AUDIO_DIR / "short1_s07_vo.mp3", d6 + gap),
            ],
            music_wav,
            total_s1,
            ROOT / "short1_anjos_pastores_9x16.mp4",
            target_lufs=-14.0,
        )
    else:
        print("[skip] Short 1 missing s06_9x16 or s07_9x16")

    # Short 2: Scene 5 (9:16, 1080x1920, <= 40s)
    s5_img = find_image(SHORTS_DIR, "s05_9x16")
    if s5_img:
        s2_info = manifest["shorts"]["short2"]
        total_s2 = s2_info["total_duration"]
        c_mp4 = WORK_DIR / "short2_vid.mp4"
        render_animated_clip(s5_img, c_mp4, total_s2, 1080, 1920, motion_kind="zoom_in")
        mix_audio_and_mux(
            c_mp4,
            [(AUDIO_DIR / "short2_s05_vo.mp3", 0.25)],
            music_wav,
            total_s2,
            ROOT / "short2_manjedoura_9x16.mp4",
            target_lufs=-14.0,
        )
    else:
        print("[skip] Short 2 missing s05_9x16")


def build_long(manifest: dict, script_data: dict) -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    music_wav = AUDIO_DIR / manifest["music_file"]
    fade = 0.8
    motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]

    # Check all required keyframes exist before rendering long video
    missing = []
    for scene in script_data["scenes"]:
        for kf in scene["keyframes"]:
            stem = Path(kf).stem
            if find_image(SCENES_DIR, stem) is None:
                missing.append(kf)
    if missing:
        raise FileNotFoundError(f"Missing 16:9 scene keyframes: {missing}")

    clips = []
    vo_segments = []
    cursor = manifest["intro_pad"]
    motion_idx = 0

    for idx, (scene_meta, audio_meta) in enumerate(zip(script_data["scenes"], manifest["scenes"])):
        sid = scene_meta["id"]
        vo_path = AUDIO_DIR / audio_meta["vo_file"]
        vo_segments.append((vo_path, cursor))

        scene_dur = audio_meta["scene_duration"]
        if idx == 0:
            scene_dur += manifest["intro_pad"]
        kfs = scene_meta["keyframes"]

        # Add fade compensation for xfade overlaps
        per_kf_base = scene_dur / len(kfs)
        for k_i, kf in enumerate(kfs):
            stem = Path(kf).stem
            img_path = find_image(SCENES_DIR, stem)
            # Every clip except the very first adds fade/2 at start; every clip except last adds fade/2 at end
            extra = fade if (0 < len(clips)) else fade / 2
            dur_clip = per_kf_base + fade
            clip_out = WORK_DIR / f"long_{stem}.mp4"
            render_animated_clip(
                img_path,
                clip_out,
                dur_clip,
                1920,
                1080,
                motion_kind=motions[motion_idx % len(motions)],
                snow=(sid == "s10"),
            )
            clips.append((clip_out, dur_clip))
            motion_idx += 1

        cursor += audio_meta["scene_duration"]

    vid_only = WORK_DIR / "long_vid.mp4"
    concat_with_xfade(clips, vid_only, fade_dur=fade)

    # Gentle fade-in from black (1.5s) and fade-out to black (2.5s) at end of Scene 12
    total_dur = manifest["long_total_duration"]
    vid_faded = WORK_DIR / "long_vid_faded.mp4"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(vid_only),
            "-vf",
            f"fade=t=in:st=0:d=1.5,fade=t=out:st={total_dur - 2.5:.3f}:d=2.5",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(vid_faded),
        ],
        "long fade in/out",
    )

    mix_audio_and_mux(
        vid_faded,
        vo_segments,
        music_wav,
        total_dur,
        ROOT / "O_Nascimento_de_Jesus_Ovelhinha_Ruth_16x9.mp4",
        target_lufs=-16.0,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["shorts", "long", "all"], default="all")
    args = parser.parse_args()

    manifest = json.loads((AUDIO_DIR / "audio_manifest.json").read_text(encoding="utf-8"))
    script_data = json.loads((ROOT / "script_scenes.json").read_text(encoding="utf-8"))

    if args.target in ("shorts", "all"):
        build_shorts(manifest)
    if args.target in ("long", "all"):
        build_long(manifest, script_data)


if __name__ == "__main__":
    main()
