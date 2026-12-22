#!/usr/bin/env python3
"""
build_mindy_audio.py — Generates warm neural human voices (ES & EN) for all 27 letters
and 147 vocabulary cards of Colección Mindy using edge-tts.
Uses es-MX-DaliaNeural (neutral Spanish) and en-US-AnaNeural (warm child-friendly English).
Skips files that already exist and are > 512 bytes for fast idempotent reruns.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import edge_tts

REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")
DECK_PATH = REPO_ROOT / "static" / "data" / "mindy-deck.json"
AUDIO_ES = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "es"
AUDIO_EN = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "en"

VOICE_ES = "es-MX-DaliaNeural"
VOICE_EN = "en-US-AnaNeural"

LETTER_SPEECH_ES = {
    "A": "Vocal A",
    "E": "Vocal E",
    "I": "Vocal I",
    "O": "Vocal O",
    "U": "Vocal U",
    "Ñ": "Letra Eñe. Ña, ñe, ñi, ño, ñu.",
}

LETTER_SPEECH_EN = {
    "A": "Vowel A",
    "E": "Vowel E",
    "I": "Vowel I",
    "O": "Vowel O",
    "U": "Vowel U",
    "Ñ": "Spanish letter Enye",
}


async def synth_one(sem: asyncio.Semaphore, text: str, voice: str, rate: str, out_path: Path) -> None:
    if out_path.exists() and out_path.stat().st_size > 512:
        return
    async with sem:
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(text, voice=voice, rate=rate)
                await comm.save(str(out_path))
                if out_path.exists() and out_path.stat().st_size > 512:
                    return
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError(f"Failed TTS for {out_path.name} ({text!r}): {exc}") from exc
                await asyncio.sleep(0.8 * (attempt + 1))


async def main() -> None:
    AUDIO_ES.mkdir(parents=True, exist_ok=True)
    AUDIO_EN.mkdir(parents=True, exist_ok=True)
    deck = json.loads(DECK_PATH.read_text(encoding="utf-8"))

    tasks: list[tuple[str, str, str, Path]] = []

    for h in deck["hands"]:
        letter = h["letter"]
        slug = h["slug"]
        syls = ", ".join(h["syllables"])
        es_text = LETTER_SPEECH_ES.get(letter, f"Letra {letter}. {syls}.")
        en_text = LETTER_SPEECH_EN.get(letter, f"Letter {letter}")
        tasks.append((es_text, VOICE_ES, "-8%", AUDIO_ES / f"letter-{slug}.mp3"))
        tasks.append((en_text, VOICE_EN, "-6%", AUDIO_EN / f"letter-{slug}.mp3"))

    for c in deck["cards"]:
        cid = c["id"]
        tasks.append((c["word_es"], VOICE_ES, "-6%", AUDIO_ES / f"{cid}.mp3"))
        tasks.append((c["word_en"], VOICE_EN, "-6%", AUDIO_EN / f"{cid}.mp3"))

    sem = asyncio.Semaphore(10)
    print(f"Synthesizing {len(tasks)} neural voice clips (ES + EN)...")
    await asyncio.gather(*(synth_one(sem, t, v, r, p) for t, v, r, p in tasks))
    total_kb = sum(p.stat().st_size for _, _, _, p in tasks) // 1024
    print(f"Done! {len(tasks)} MP3 files ready ({total_kb} KB total).")


if __name__ == "__main__":
    asyncio.run(main())
