#!/usr/bin/env python3
"""
build_mindy_audio.py — Generates clean Montessori Spanish & English neural voices using edge-tts:
  - name-{slug}.mp3: "Vocal a" / "Consonante be" (played on entering a letter)
  - phoneme-{slug}.mp3: isolated Montessori pure sound (played on tapping big Bb / Mm / Aa)
  - syls-{slug}.mp3: clean lowercase syllables "ba, be, bi, bo, bu" (played on flipping 3D hand)
  - syl-{syl_slug}.mp3: individual syllable "ba", "be", "bi", "bo", "bu" (played on tapping a syllable chip)
  - c001..c147.mp3 (ES + EN): all 147 real vocabulary words in Spanish & English
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import tempfile
from pathlib import Path
import edge_tts

REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")
DECK_PATH = REPO_ROOT / "static" / "data" / "mindy-deck.json"
AUDIO_ES = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "es"
AUDIO_EN = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "en"

VOICE_ES = "es-MX-DaliaNeural"
VOICE_EN = "en-US-AnaNeural"

# 1. Exact Spanish Montessori entry announcement ("Vocal a" / "Consonante be")
ENTRY_NAME_ES = {
    "A": "Vocal a",
    "E": "Vocal e",
    "I": "Vocal i",
    "O": "Vocal o",
    "U": "Vocal u",
    "B": "Consonante be",
    "C": "Consonante ce",
    "D": "Consonante de",
    "F": "Consonante efe",
    "G": "Consonante ge",
    "H": "Consonante hache",
    "J": "Consonante jota",
    "K": "Consonante ka",
    "L": "Consonante ele",
    "M": "Consonante eme",
    "N": "Consonante ene",
    "Ñ": "Consonante eñe",
    "P": "Consonante pe",
    "Q": "Consonante cu",
    "R": "Consonante erre",
    "S": "Consonante ese",
    "T": "Consonante te",
    "V": "Consonante ve",
    "W": "Consonante doble ve",
    "X": "Consonante equis",
    "Y": "Consonante ye",
    "Z": "Consonante zeta",
}

# 2. Pure isolated Montessori phoneme sound (continuants speak naturally; plosives trim vowel tail via ffmpeg!)
PHONEME_CONTINUANT_ES = {
    "A": "aaa",
    "E": "eee",
    "I": "iii",
    "O": "ooo",
    "U": "uuu",
    "F": "ffff",
    "H": "hache muda",
    "J": "jjjj",
    "L": "llll",
    "M": "mmmm",
    "N": "nnnn",
    "Ñ": "ññññ",
    "R": "rrrr",
    "S": "ssss",
    "V": "vvvv",
    "W": "uuuu",
    "X": "ks",
    "Y": "yyyy",
    "Z": "ssss",
}

# Plosive consonants: synthesize crisp syllable onset and trim vowel tail so it sounds like pure /b/, /k/, /d/, /g/, /p/, /t/!
PHONEME_PLOSIVE_BASE_ES = {
    "B": ("bo", 0.23),
    "C": ("co", 0.22),
    "D": ("do", 0.22),
    "G": ("go", 0.23),
    "K": ("co", 0.22),
    "P": ("po", 0.21),
    "Q": ("co", 0.22),
    "T": ("to", 0.21),
}

# 3. Clean lowercase syllable sequences (never capitalized so TTS never spells acronyms like B-A!)
SYLS_SEQUENCE_ES = {
    "A": "a",
    "E": "e",
    "I": "i",
    "O": "o",
    "U": "u",
    "B": "ba, be, bi, bo, bu",
    "C": "ca, ce, ci, co, cu",
    "D": "da, de, di, do, du",
    "F": "fa, fe, fi, fo, fu",
    "G": "ga, ge, gi, go, gu",
    "H": "ha, he, hi, ho, hu",
    "J": "ja, je, ji, jo, ju",
    "K": "ka, ke, ki, ko, ku",
    "L": "la, le, li, lo, lu",
    "M": "ma, me, mi, mo, mu",
    "N": "na, ne, ni, no, nu",
    "Ñ": "ña, ñe, ñi, ño, ñu",
    "P": "pa, pe, pi, po, pu",
    "Q": "cua, que, qui",
    "R": "ra, re, ri, ro, ru",
    "S": "sa, se, si, so, su",
    "T": "ta, te, ti, to, tu",
    "V": "va, ve, vi, vo, vu",
    "W": "wa, we, wi, wo, wu",
    "X": "xa, xe, xi, xo, xu",
    "Y": "ya, ye, yi, yo, yu",
    "Z": "za, ze, zi, zo, zu",
}

# Phonetic overrides for individual syllable speech so single-syllable clips are crystal clear
SYL_SPEECH_OVERRIDE = {
    "qua": "cua",
    "ha": "ha",
    "he": "he",
    "hi": "hi",
    "ho": "ho",
    "hu": "hu",
}


def syl_slug(s: str) -> str:
    return s.lower().replace("ñ", "enie")


async def synth_one(
    sem: asyncio.Semaphore,
    text: str,
    voice: str,
    rate: str,
    out_path: Path,
    force: bool = False,
) -> None:
    if not force and out_path.exists() and out_path.stat().st_size > 512:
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


async def synth_plosive_phoneme(sem: asyncio.Semaphore, base_syl: str, dur: float, out_path: Path) -> None:
    async with sem:
        with tempfile.TemporaryDirectory() as tmpd:
            raw = Path(tmpd) / "raw.mp3"
            comm = edge_tts.Communicate(base_syl, voice=VOICE_ES, rate="-15%")
            await comm.save(str(raw))
            # Strip leading silence, keep crisp consonant release (dur s) with smooth 55ms fade-out
            fade_start = max(0.08, dur - 0.055)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                    "-af", f"silenceremove=start_periods=1:start_threshold=-40dB,atrim=0:{dur:.3f},afade=t=out:st={fade_start:.3f}:d=0.055",
                    str(out_path),
                ],
                check=True,
            )


async def main() -> None:
    AUDIO_ES.mkdir(parents=True, exist_ok=True)
    AUDIO_EN.mkdir(parents=True, exist_ok=True)
    deck = json.loads(DECK_PATH.read_text(encoding="utf-8"))

    tasks: list[tuple[str, str, str, Path, bool]] = []
    plosive_tasks: list[tuple[str, float, Path]] = []
    seen_syls: set[str] = set()

    for h in deck["hands"]:
        letter = h["letter"]
        slug = h["slug"]
        # Always regenerate Montessori letter clips cleanly (force=True)
        tasks.append((ENTRY_NAME_ES[letter], VOICE_ES, "-8%", AUDIO_ES / f"name-{slug}.mp3", True))
        if letter in PHONEME_PLOSIVE_BASE_ES:
            base_syl, dur = PHONEME_PLOSIVE_BASE_ES[letter]
            plosive_tasks.append((base_syl, dur, AUDIO_ES / f"phoneme-{slug}.mp3"))
        else:
            tasks.append((PHONEME_CONTINUANT_ES[letter], VOICE_ES, "-18%", AUDIO_ES / f"phoneme-{slug}.mp3", True))
        tasks.append((SYLS_SEQUENCE_ES[letter], VOICE_ES, "-14%", AUDIO_ES / f"syls-{slug}.mp3", True))

        for s in h["syllables"]:
            sl = syl_slug(s)
            if sl in seen_syls:
                continue
            seen_syls.add(sl)
            spoken = SYL_SPEECH_OVERRIDE.get(s.lower(), s.lower())
            tasks.append((spoken, VOICE_ES, "-12%", AUDIO_ES / f"syl-{sl}.mp3", True))

    # Keep existing 147 ES + 147 EN word clips (skip if already present)
    for c in deck["cards"]:
        cid = c["id"]
        tasks.append((c["word_es"], VOICE_ES, "-6%", AUDIO_ES / f"{cid}.mp3", False))
        tasks.append((c["word_en"], VOICE_EN, "-6%", AUDIO_EN / f"{cid}.mp3", False))

    sem = asyncio.Semaphore(10)
    print(f"Synthesizing Montessori audio clips ({len(tasks)} standard + {len(plosive_tasks)} plosive phonemes)...")
    await asyncio.gather(
        *(synth_one(sem, t, v, r, p, f) for t, v, r, p, f in tasks),
        *(synth_plosive_phoneme(sem, b, d, p) for b, d, p in plosive_tasks),
    )
    print("Done! All Montessori name, phoneme, syllable, and ES/EN word clips ready.")


if __name__ == "__main__":
    asyncio.run(main())
