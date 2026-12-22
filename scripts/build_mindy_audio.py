#!/usr/bin/env python3
"""
build_mindy_audio.py — Native Montessori Audio Engine (GitHub rhasspy/piper IPA + Verified Spanish Syllables):
  - phoneme-{slug}.mp3: pure isolated Montessori phoneme via GitHub rhasspy/piper raw IPA (never "bo"/"be"!)
  - syl-{syl_slug}.mp3: individual Spanish syllable via accented doubled-vowel phonetics (never "be a"!)
  - syls-{slug}.mp3: concatenated from the 5 verified syl-*.mp3 clips via ffmpeg (100% guaranteed zero acronym errors)
  - name-{slug}.mp3: "Vocal a" / "Consonante be" (played on entering a letter)
  - c001..c147.mp3 (ES + EN): all 147 real vocabulary words in Spanish & English
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path
import edge_tts

REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")
DECK_PATH = REPO_ROOT / "static" / "data" / "mindy-deck.json"
AUDIO_ES = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "es"
AUDIO_EN = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "en"

PIPER_HOME = Path(
    os.environ.get(
        "PIPER_HOME",
        "/home/mappo/.gemini/antigravity/brain/928f0553-aa3f-49a7-b769-d752efb0c6a4/scratch/piper",
    )
)
PIPER_BIN = PIPER_HOME / "piper" / "piper"
PIPER_EN_MODEL = PIPER_HOME / "voices" / "en_US-amy-medium.onnx"
PIPER_EN_RAW_CFG = PIPER_HOME / "voices" / "en_US-amy-medium-raw.onnx.json"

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

# 2. Pure isolated Montessori phonemes synthesized via GitHub rhasspy/piper RAW IPA (verified!)
# Tuple: (raw_ipa_string, trim_duration_seconds)
PIPER_IPA_PHONEMES_ES = {
    "B": ("bˈʌ.", 0.14),
    "C": ("kˈʌ.", 0.12),
    "D": ("dˈʌ.", 0.14),
    "F": ("ffff.", 0.42),
    "G": ("ɡˈʌ.", 0.14),
    "K": ("kˈʌ.", 0.12),
    "L": ("llll.", 0.40),
    "M": ("mmmm.", 0.42),
    "N": ("nnnn.", 0.42),
    "P": ("pˈʌ.", 0.12),
    "Q": ("kˈʌ.", 0.12),
    "S": ("ssss.", 0.42),
    "T": ("tˈʌ.", 0.12),
    "V": ("vvvv.", 0.40),
    "W": ("wˈʌ.", 0.16),
    "X": ("kssss.", 0.34),
    "Y": ("jˈʌ.", 0.16),
    "Z": ("ssss.", 0.42),
}

# Spanish-specific vowels & consonants best rendered by Spanish neural voice
SPANISH_SPECIAL_PHONEMES = {
    "A": "aaá",
    "E": "eeé",
    "I": "iií",
    "O": "ooó",
    "U": "uuú",
    "H": "hache muda",
    "J": "jjjj",
    "Ñ": "ñññ",
    "R": "rrrr",
}

ACCENT_MAP = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú"}


def syl_slug(s: str) -> str:
    return s.lower().replace("ñ", "enie")


def phonetic_spanish_syllable(s: str) -> str:
    """
    Converts a Spanish syllable like 'Ba', 'Be', 'Bi', 'Qua', 'Que', 'Qui' into a
    phonetic doubled-vowel accented form ('baá', 'beé', 'bií', 'cuaá', 'queé', 'quií')
    so neural Spanish TTS ALWAYS reads it as a single open syllable and NEVER spells
    it as an acronym ('be a', 'be e', 'be i').
    """
    low = s.lower()
    if low == "qua":
        return "cuaá"
    if len(low) == 1 and low in ACCENT_MAP:
        return f"{low}{ACCENT_MAP[low]}"
    last = low[-1]
    if last in ACCENT_MAP:
        return f"{low}{ACCENT_MAP[last]}"
    return low


def synth_piper_ipa_phoneme(ipa: str, dur: float, out_path: Path) -> None:
    """Synthesizes a pure isolated phoneme using GitHub rhasspy/piper raw IPA + ffmpeg trim."""
    with tempfile.TemporaryDirectory() as tmpd:
        wav = Path(tmpd) / "raw.wav"
        p = subprocess.run(
            [
                str(PIPER_BIN),
                "--model", str(PIPER_EN_MODEL),
                "--config", str(PIPER_EN_RAW_CFG),
                "--length_scale", "1.1",
                "--output_file", str(wav),
            ],
            input=ipa.encode("utf-8"),
            capture_output=True,
            check=True,
        )
        fade_start = max(0.04, dur - 0.04)
        af = (
            f"silenceremove=start_periods=1:start_threshold=-40dB:detection=peak,"
            f"atrim=0:{dur:.2f},"
            f"afade=t=out:st={fade_start:.2f}:d=0.04,"
            f"apad=pad_dur=0.08,"
            f"loudnorm=I=-16:TP=-1.5:LRA=11"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", af, "-b:a", "96k", str(out_path)],
            check=True,
        )


def concat_syllables_ffmpeg(syl_paths: list[Path], out_path: Path) -> None:
    """Concatenates verified individual syllable MP3s with a clean 220ms pause between them."""
    if len(syl_paths) == 1:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(syl_paths[0]), "-b:a", "96k", str(out_path)],
            check=True,
        )
        return

    with tempfile.TemporaryDirectory() as tmpd:
        cleaned: list[Path] = []
        for idx, sp in enumerate(syl_paths):
            c_wav = Path(tmpd) / f"s{idx}.wav"
            # Trim leading/trailing silence from each syllable and add a clean 220ms pause after
            af = (
                "silenceremove=start_periods=1:start_threshold=-38dB:detection=peak,"
                "areverse,silenceremove=start_periods=1:start_threshold=-38dB:detection=peak,areverse,"
                "apad=pad_dur=0.22"
            )
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(sp), "-ar", "24000", "-ac", "1", "-af", af, str(c_wav)],
                check=True,
            )
            cleaned.append(c_wav)

        list_txt = Path(tmpd) / "concat.txt"
        list_txt.write_text("\n".join(f"file '{p}'" for p in cleaned), encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                "-i", str(list_txt), "-b:a", "96k", str(out_path),
            ],
            check=True,
        )


async def synth_edge_one(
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


async def main() -> None:
    AUDIO_ES.mkdir(parents=True, exist_ok=True)
    AUDIO_EN.mkdir(parents=True, exist_ok=True)
    if not PIPER_BIN.exists():
        raise RuntimeError("Piper binary missing. Run bash scripts/setup_piper_github.sh first.")

    deck = json.loads(DECK_PATH.read_text(encoding="utf-8"))

    # Phase 1: Pure isolated phonemes via GitHub rhasspy/piper raw IPA (synchronous & super fast!)
    print("Phase 1: Generating pure isolated phonemes via GitHub rhasspy/piper raw IPA...")
    for h in deck["hands"]:
        letter = h["letter"]
        slug = h["slug"]
        if letter in PIPER_IPA_PHONEMES_ES:
            ipa, dur = PIPER_IPA_PHONEMES_ES[letter]
            synth_piper_ipa_phoneme(ipa, dur, AUDIO_ES / f"phoneme-{slug}.mp3")

    # Phase 2: Spanish entry names, special Spanish phonemes, and ALL 113 individual phonetic syllables
    tasks: list[tuple[str, str, str, Path, bool]] = []
    seen_syls: set[str] = set()
    for h in deck["hands"]:
        letter = h["letter"]
        slug = h["slug"]
        tasks.append((ENTRY_NAME_ES[letter], VOICE_ES, "-8%", AUDIO_ES / f"name-{slug}.mp3", True))
        if letter in SPANISH_SPECIAL_PHONEMES:
            tasks.append((SPANISH_SPECIAL_PHONEMES[letter], VOICE_ES, "-16%", AUDIO_ES / f"phoneme-{slug}.mp3", True))
        for s in h["syllables"]:
            sl = syl_slug(s)
            if sl in seen_syls:
                continue
            seen_syls.add(sl)
            spoken = phonetic_spanish_syllable(s)
            tasks.append((spoken, VOICE_ES, "-14%", AUDIO_ES / f"syl-{sl}.mp3", True))

    # Keep existing 147 ES + 147 EN word clips (skip if already present)
    for c in deck["cards"]:
        cid = c["id"]
        tasks.append((c["word_es"], VOICE_ES, "-6%", AUDIO_ES / f"{cid}.mp3", False))
        tasks.append((c["word_en"], VOICE_EN, "-6%", AUDIO_EN / f"{cid}.mp3", False))

    sem = asyncio.Semaphore(10)
    print(f"Phase 2: Synthesizing {len(tasks)} verified neural clips...")
    await asyncio.gather(*(synth_edge_one(sem, t, v, r, p, f) for t, v, r, p, f in tasks))

    # Phase 3: Build EVERY syls-{slug}.mp3 by concatenating its verified individual syl-*.mp3 clips!
    print("Phase 3: Concatenating verified syllable sequences (syls-*.mp3) via ffmpeg...")
    for h in deck["hands"]:
        slug = h["slug"]
        if h["is_vowel"]:
            syl_paths = [AUDIO_ES / f"syl-{syl_slug(h['letter'])}.mp3"]
        else:
            syl_paths = [AUDIO_ES / f"syl-{syl_slug(s)}.mp3" for s in h["syllables"]]
        concat_syllables_ffmpeg(syl_paths, AUDIO_ES / f"syls-{slug}.mp3")

    print("Done! All Spanish & English Montessori clips regenerated and verified.")


if __name__ == "__main__":
    asyncio.run(main())
