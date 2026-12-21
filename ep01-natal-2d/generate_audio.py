#!/usr/bin/env python3
"""v1.1: Generate natural, warm PT-BR storytelling narration (ThalitaMultilingualNeural) and soft Christmas music."""
import array
import asyncio
import json
import math
import re
import subprocess
import wave
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent
AUDIO_DIR = ROOT / "audio"
SCRIPT_PATH = ROOT / "script_scenes.json"

VOICE = "pt-BR-FranciscaNeural"


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def split_sentences_preserve_exact(text: str) -> list[str]:
    """Split text into natural sentences without altering a single word or character."""
    # Keep quoted dialogue intact where possible, split at sentence-ending punctuation followed by space
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ'])", text.strip())
    return [p for p in parts if p]


def prosody_for_sentence(sid: str, sentence: str, idx: int, total: int) -> tuple[str, str]:
    """Return subtle natural (rate, pitch) per sentence based on narrative emotion."""
    # Reverent / calm tone for Bible verse (s11) and prayer (s12 first half)
    if sid == "s11":
        return ("-10%", "-1Hz")
    if sid == "s12" and idx < total - 2:
        return ("-11%", "-2Hz")
    # Joyful / excited openings & announcements
    if "!" in sentence or sid in ("s01", "s07", "s10"):
        return ("-8%", "+3Hz")
    if sid in ("s04", "s06"):
        return ("-9%", "+1Hz")
    return ("-9%", "+2Hz")


async def synth_scene_phrased(
    sid: str,
    text: str,
    out_mp3: Path,
    breath_pause: float = 0.28,
    override_rate: str | None = None,
) -> float:
    """Synthesize each sentence with natural prosody and join with short breath pauses."""
    sentences = split_sentences_preserve_exact(text)
    chunk_files = []
    for i, sent in enumerate(sentences):
        rate, pitch = prosody_for_sentence(sid, sent, i, len(sentences))
        if override_rate is not None:
            rate = override_rate
        c_path = AUDIO_DIR / f"_tmp_{out_mp3.stem}_{i}.mp3"
        await edge_tts.Communicate(sent, VOICE, rate=rate, pitch=pitch).save(str(c_path))
        chunk_files.append(c_path)

    if len(chunk_files) == 1:
        chunk_files[0].replace(out_mp3)
        return probe_duration(out_mp3)

    # Concat chunks with short natural breath pause using FFmpeg
    inputs = []
    filter_parts = []
    labels = []
    cursor = 0.0
    for i, cf in enumerate(chunk_files):
        dur = probe_duration(cf)
        inputs.extend(["-i", str(cf)])
        ms = int(round(cursor * 1000))
        filter_parts.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[c{i}]")
        labels.append(f"[c{i}]")
        cursor += dur + (breath_pause if i < len(chunk_files) - 1 else 0.0)

    filter_parts.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:normalize=0[aout]")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[aout]",
            "-t",
            f"{cursor:.3f}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(out_mp3),
        ],
        check=True,
        capture_output=True,
    )
    for cf in chunk_files:
        cf.unlink(missing_ok=True)
    return probe_duration(out_mp3)


def synthesize_christmas_lullaby(out_wav: Path, sr: int = 48000) -> float:
    """Synthesize a gentle, seamless 24-bar 'Noite Feliz' (Silent Night) celesta + warm strings loop in C major (3/4, 66 BPM)."""
    beat = 60.0 / 66.0
    bar = beat * 3.0
    n_bars = 24
    total_dur = n_bars * bar
    n_samples = int(round(total_dur * sr))

    left = [0.0] * n_samples
    right = [0.0] * n_samples

    C = (261.63, 329.63, 392.00)
    F = (261.63, 349.23, 440.00)
    G7 = (246.94, 349.23, 392.00)
    chords = [
        C, C, C, C,
        G7, G7, C, C,
        F, F, C, C,
        F, F, C, C,
        G7, G7, C, C,
        C, G7, C, C,
    ]

    two_pi = 2.0 * math.pi
    inv_sr = 1.0 / sr
    pad_len_sec = bar + 0.45
    for b_idx, freqs in enumerate(chords):
        i0 = int(b_idx * bar * sr)
        i1 = min(n_samples, int((b_idx * bar + pad_len_sec) * sr))
        f0, f1, f2 = freqs
        for idx in range(i0, i1):
            st = (idx - i0) * inv_sr
            u = min(1.0, st / pad_len_sec)
            env = (math.sin(math.pi * u) ** 1.25) * 0.16
            val = (
                0.38 * (math.sin(two_pi * f0 * 0.5 * st) + math.sin(two_pi * f1 * 0.5 * st) + math.sin(two_pi * f2 * 0.5 * st))
                + 0.14 * (math.sin(two_pi * f0 * st) + math.sin(two_pi * f1 * st) + math.sin(two_pi * f2 * st))
            ) * env
            left[idx] += val
            right[idx] += val

    # "Noite Feliz" (Silent Night) melody in beats (24 bars = 72 beats)
    top_notes_beats = [
        # Bars 1-4: Noite feliz, noite feliz
        (0.0, 783.99, 2.0), (1.5, 880.00, 1.0), (2.0, 783.99, 1.5), (3.0, 659.25, 3.2),
        (6.0, 783.99, 2.0), (7.5, 880.00, 1.0), (8.0, 783.99, 1.5), (9.0, 659.25, 3.2),
        # Bars 5-8: O Senhor, Deus de amor
        (12.0, 1174.66, 2.2), (14.0, 1174.66, 1.5), (15.0, 987.77, 3.2),
        (18.0, 1046.50, 2.2), (20.0, 1046.50, 1.5), (21.0, 783.99, 3.2),
        # Bars 9-12: Pobrezinho nasceu em Belém
        (24.0, 880.00, 2.2), (26.0, 880.00, 1.5), (27.0, 1046.50, 2.0), (28.5, 987.77, 1.0), (29.0, 880.00, 1.5),
        (30.0, 783.99, 2.0), (31.5, 880.00, 1.0), (32.0, 783.99, 1.5), (33.0, 659.25, 3.2),
        # Bars 13-16: Eis na lapa Jesus, nosso bem
        (36.0, 880.00, 2.2), (38.0, 880.00, 1.5), (39.0, 1046.50, 2.0), (40.5, 987.77, 1.0), (41.0, 880.00, 1.5),
        (42.0, 783.99, 2.0), (43.5, 880.00, 1.0), (44.0, 783.99, 1.5), (45.0, 659.25, 3.2),
        # Bars 17-20: Dorme em paz, ó Jesus
        (48.0, 1174.66, 2.2), (50.0, 1174.66, 1.5), (51.0, 1396.91, 2.0), (52.5, 1174.66, 1.0), (53.0, 987.77, 1.5),
        (54.0, 1046.50, 3.2), (57.0, 1318.51, 3.2),
        # Bars 21-24: Dorme em paz, ó Jesus
        (60.0, 1046.50, 1.8), (61.5, 783.99, 1.0), (62.0, 659.25, 1.5),
        (63.0, 783.99, 1.8), (64.5, 698.46, 1.0), (65.0, 587.33, 1.5),
        (66.0, 523.25, 5.5),
    ]

    def add_bell_note(start_sec: float, freq: float, note_dur: float, amp: float, pan: float):
        i0 = int(start_sec * sr)
        if i0 >= n_samples:
            return
        i1 = min(n_samples, i0 + int(note_dur * sr))
        l_gain = 1.0 - pan * 0.35
        r_gain = 1.0 + pan * 0.35
        w1 = two_pi * freq
        w2 = two_pi * freq * 2.0
        for idx in range(i0, i1):
            nt = (idx - i0) * inv_sr
            att = 1.0 if nt >= 0.018 else (nt / 0.018)
            dec = math.exp(-nt * 2.1)
            tone = 0.80 * math.sin(w1 * nt) + 0.20 * math.sin(w2 * nt) * math.exp(-nt * 4.5)
            sig = tone * att * dec * amp
            left[idx] += sig * l_gain
            right[idx] += sig * r_gain

    for b_pos, f, d in top_notes_beats:
        add_bell_note(b_pos * beat, f, d, 0.24, 0.12)
    for b_idx, freqs in enumerate(chords):
        for step, f in enumerate(freqs):
            add_bell_note(b_idx * bar + step * beat, f * 2.0, 1.8, 0.08, -0.22 + step * 0.22)

    peak = max(max(abs(x) for x in left), max(abs(x) for x in right))
    scale = (0.32 / peak) if peak > 0 else 1.0
    xf = int(0.25 * sr)

    pcm = array.array("h")
    for idx in range(n_samples):
        fade = 1.0
        if idx < xf:
            fade = idx / xf
        elif idx >= n_samples - xf:
            fade = (n_samples - 1 - idx) / xf
        lv = max(-1.0, min(1.0, left[idx] * scale * fade))
        rv = max(-1.0, min(1.0, right[idx] * scale * fade))
        pcm.append(int(lv * 32767))
        pcm.append(int(rv * 32767))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return total_dur


async def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))

    manifest = {"voice": VOICE, "version": "1.1", "scenes": [], "shorts": {}}
    # Halved intro/inter-scene pauses (~half of v1's 6.0s intro and 8.5s-10s pauses)
    intro_pad = 3.0
    total_long = intro_pad

    for idx, scene in enumerate(data["scenes"]):
        sid = scene["id"]
        mp3_path = AUDIO_DIR / f"{sid}_vo.mp3"
        dur = await synth_scene_phrased(sid, scene["narration"], mp3_path, breath_pause=0.28)
        # Halve v1's effective pause (which was pause_after + 2.5 = 8.5..10s -> now ~4.25..5.0s, or 3.8..4.5s)
        pause = round((scene["pause_after"] + 2.5) * 0.5, 2)
        scene_total = round(dur + pause, 3)
        total_long += scene_total
        manifest["scenes"].append(
            {
                "id": sid,
                "name": scene["name"],
                "vo_file": mp3_path.name,
                "vo_duration": round(dur, 3),
                "pause_after": pause,
                "scene_duration": scene_total,
            }
        )
        print(f"{sid} ({scene['name']}): VO={dur:.2f}s + pause={pause:.2f}s => {scene_total:.2f}s")

    manifest["intro_pad"] = intro_pad
    if total_long < 330.5:
        extra_tail = round(331.0 - total_long, 2)
        manifest["scenes"][-1]["pause_after"] = round(manifest["scenes"][-1]["pause_after"] + extra_tail, 2)
        manifest["scenes"][-1]["scene_duration"] = round(manifest["scenes"][-1]["scene_duration"] + extra_tail, 3)
        total_long += extra_tail
    manifest["long_total_duration"] = round(total_long, 3)
    print(f"TOTAL LONG DURATION (v1.1): {total_long:.2f}s ({total_long/60:.2f} min)")

    # Short 1: Scene 6 + Scene 7 exact text, tuned to <= 40.0s with natural phrasing
    s6_text = next(s["narration"] for s in data["scenes"] if s["id"] == "s06")
    s7_text = next(s["narration"] for s in data["scenes"] if s["id"] == "s07")
    for rate_pct in ("+0%", "+4%", "+8%", "+12%", "+16%"):
        s1_6 = AUDIO_DIR / "short1_s06_vo.mp3"
        s1_7 = AUDIO_DIR / "short1_s07_vo.mp3"
        d6 = await synth_scene_phrased("s06", s6_text, s1_6, breath_pause=0.18, override_rate=rate_pct)
        d7 = await synth_scene_phrased("s07", s7_text, s1_7, breath_pause=0.18, override_rate=rate_pct)
        total_s1 = d6 + 0.35 + d7 + 0.8
        print(f"Short 1 attempt rate={rate_pct}: d6={d6:.2f}s, d7={d7:.2f}s, total={total_s1:.2f}s")
        if total_s1 <= 39.5:
            manifest["shorts"]["short1"] = {
                "rate": rate_pct,
                "s06_duration": round(d6, 3),
                "s07_duration": round(d7, 3),
                "gap": 0.35,
                "tail": 0.8,
                "total_duration": round(total_s1, 3),
            }
            break

    # Short 2: Scene 5 exact text, <= 40.0s
    s5_text = next(s["narration"] for s in data["scenes"] if s["id"] == "s05")
    s2_5 = AUDIO_DIR / "short2_s05_vo.mp3"
    d5 = await synth_scene_phrased("s05", s5_text, s2_5, breath_pause=0.22, override_rate="-6%")
    total_s2 = d5 + 1.2
    manifest["shorts"]["short2"] = {
        "rate": "-6%",
        "s05_duration": round(d5, 3),
        "tail": 1.2,
        "total_duration": round(total_s2, 3),
    }
    print(f"Short 2: d5={d5:.2f}s, total={total_s2:.2f}s")

    music_wav = AUDIO_DIR / "music_christmas_soft.wav"
    music_dur = synthesize_christmas_lullaby(music_wav)
    manifest["music_file"] = music_wav.name
    manifest["music_loop_duration"] = round(music_dur, 3)

    (AUDIO_DIR / "audio_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("Saved v1.1 audio_manifest.json")


if __name__ == "__main__":
    asyncio.run(main())
