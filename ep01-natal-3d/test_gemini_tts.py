#!/usr/bin/env python3
"""Test Gemini TTS (gemini-3.8-flash-tts) with Leda, Aoede, and Kore voices via Interactions API v1beta."""
import base64
import os
import subprocess
from pathlib import Path

from google import genai

ROOT = Path(__file__).resolve().parent
MODEL = "gemini-3.8-flash-tts"

VOICE_DIRECTION = (
    "Voz de narradora brasileira jovem adulta, suave, meiga e reconfortante, "
    "como uma mãe contando história para o filho dormir. Tom quente e sorridente, "
    "ritmo calmo de história infantil, pausas naturais de respiração entre as frases, "
    "entonação expressiva que sobe nas perguntas e desce com carinho nos finais de frase, "
    "pronúncia clara de português brasileiro, sem sotaque forçado. "
    "Nunca robótica, nunca monótona, nunca apressada, nunca voz de locutora comercial."
)
TEST_TEXT = (
    "Oi, amiguinhos... Eu sou a Ruth, a ovelhinha. "
    "Hoje eu vou contar para vocês a história mais linda do mundo: "
    "o nascimento do menino Jesus. "
    "Chega mais pertinho, que a história vai começar."
)


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment.")

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})

    for voice_name in ("Leda", "Aoede", "Kore"):
        print(f"Generating {voice_name} with {MODEL}...")
        r = client.interactions.create(
            model=MODEL,
            input=TEST_TEXT,
            generation_config={
                "speech_config": [{"voice": voice_name, "language": "pt-BR"}]
            },
            response_modalities=["audio"],
        )
        d = r.model_dump()
        b64_data = None
        oa = d.get("output_audio")
        if isinstance(oa, dict) and oa.get("data"):
            b64_data = oa["data"]
        elif isinstance(oa, (str, bytes)):
            b64_data = oa
        if not b64_data:
            for step in d.get("steps") or []:
                for item in step.get("content") or []:
                    if item.get("data"):
                        b64_data = item["data"]
                        break
                if b64_data:
                    break
        if not b64_data:
            raise RuntimeError(f"No audio output for {voice_name}: {d.keys()}")
        audio_bytes = base64.b64decode(b64_data) if isinstance(b64_data, str) else b64_data
        out_wav = ROOT / f"test_gemini_{voice_name}.wav"
        out_wav.write_bytes(audio_bytes)
        dur = float(
            subprocess.check_output(
                [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", str(out_wav),
                ],
                text=True,
            ).strip()
        )
        print(f"Saved {out_wav.name}: {dur:.2f}s")


if __name__ == "__main__":
    main()
