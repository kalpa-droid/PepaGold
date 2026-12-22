#!/usr/bin/env python3
"""
build_mindy_en_phonics.py — Builds 100% Native English Montessori Phonics Dataset & Neural Audio:
  - Output data: static/data/mindy-phonics-en.json
    * 30 Foldable Phonics Hands across 3 Montessori Series:
      - Pink Series (CVC · 12 hands)
      - Blue Series (Blends & Digraphs · 10 hands)
      - Green Series (Long Vowels & R-Controlled · 8 hands)
    * 140 Two-Sided Phonics Deck Cards:
      - 100 Short Vowel Word Family cards (20 each for A, E, I, O, U)
      - 25 Long Vowel Expansion cards (-ake, -ine, -one, -ain, -ight)
      - 15 Heart Words (the, I, to, no, go, is, was, said, you, of, he, she, we, my, one)
  - Reuses matching real unclipped photos from static/img/coleccion-mindy/photos/ where available.
  - Pre-generates ALL native en-US neural MP3s in static/audio/coleccion-mindy/en-phonics/
    (GitHub rhasspy/piper raw IPA for isolated digraphs/phonemes + en-US-AnaNeural for words & sentences + ffmpeg concat for 5-word hand sequences).
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
import edge_tts

REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")
ES_DECK_PATH = REPO_ROOT / "static" / "data" / "mindy-deck.json"
EN_DATA_OUT = REPO_ROOT / "static" / "data" / "mindy-phonics-en.json"
AUDIO_OUT = REPO_ROOT / "static" / "audio" / "coleccion-mindy" / "en-phonics"

PIPER_HOME = Path(
    os.environ.get(
        "PIPER_HOME",
        "/home/mappo/.gemini/antigravity/brain/928f0553-aa3f-49a7-b769-d752efb0c6a4/scratch/piper",
    )
)
PIPER_BIN = PIPER_HOME / "piper" / "piper"
PIPER_EN_MODEL = PIPER_HOME / "voices" / "en_US-amy-medium.onnx"
PIPER_EN_RAW_CFG = PIPER_HOME / "voices" / "en_US-amy-medium-raw.onnx.json"
VOICE_EN = "en-US-AnaNeural"

# Direct Piper raw-IPA for pure isolated digraphs / vowel teams
PIPER_RIME_IPA = {
    "a-sh": ("ʃʃʃʃ.", 0.42),
    "a-ch": ("tʃˈʌ.", 0.16),
    "a-th": ("θθθθ.", 0.42),
    "a-ee": ("iːiː.", 0.36),
    "a-oo": ("uːuː.", 0.36),
    "a-ar": ("ˈɑːɹ.", 0.36),
}

# Clean spoken rime prompts for en-US-AnaNeural (so "-at" is pronounced "at", never "dash at")
RIME_SPEECH_EN = {
    "a-at": "at",
    "a-an": "an",
    "a-ap": "ap",
    "a-ad": "ad",
    "a-en": "en",
    "a-et": "et",
    "a-in": "in",
    "a-ip": "ip",
    "a-op": "op",
    "a-og": "og",
    "a-ug": "ug",
    "a-un": "un",
    "a-ell": "ell",
    "a-ock": "ock",
    "a-uck": "uck",
    "a-ing": "ing",
    "a-ack": "ack",
    "a-ump": "ump",
    "a-ash": "ash",
    "a-ake": "ake",
    "a-ine": "ine",
    "a-one": "own",
    "a-ain": "ain",
    "a-ight": "ight",
}

# 30 Foldable Montessori Phonics Hands (Pink: 12, Blue: 10, Green: 8)
HANDS_EN = [
    # --- PINK SERIES: 12 CVC HANDS ---
    {"id": "a-at", "series": "pink", "palm": "-at", "ipa": "/æ/", "sent": "The cat sat on a mat.",
     "palmTok": [["-", "s"], ["a", "v"], ["t", "c"]],
     "fingers": [
         {"tab": "c", "tabT": "c", "w": "cat", "icon": "🐱", "tok": [["c", "c", "dot"], ["a", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "h", "tabT": "c", "w": "hat", "icon": "🎩", "tok": [["h", "c", "dot"], ["a", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "b", "tabT": "c", "w": "bat", "icon": "🦇", "tok": [["b", "c", "dot"], ["a", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "r", "tabT": "c", "w": "rat", "icon": "🐀", "tok": [["r", "c", "dot"], ["a", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "m", "tabT": "c", "w": "mat", "icon": "🧘", "tok": [["m", "c", "dot"], ["a", "v", "dot"], ["t", "c", "dot"]]},
     ]},
    {"id": "a-an", "series": "pink", "palm": "-an", "ipa": "/æ/", "sent": "The man has a blue van.",
     "palmTok": [["-", "s"], ["a", "v"], ["n", "c"]],
     "fingers": [
         {"tab": "m", "tabT": "c", "w": "man", "icon": "👨", "tok": [["m", "c", "dot"], ["a", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pan", "icon": "🍳", "tok": [["p", "c", "dot"], ["a", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "f", "tabT": "c", "w": "fan", "icon": "🪭", "tok": [["f", "c", "dot"], ["a", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "v", "tabT": "c", "w": "van", "icon": "🚐", "tok": [["v", "c", "dot"], ["a", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "c", "tabT": "c", "w": "can", "icon": "🥫", "tok": [["c", "c", "dot"], ["a", "v", "dot"], ["n", "c", "dot"]]},
     ]},
    {"id": "a-ap", "series": "pink", "palm": "-ap", "ipa": "/æ/", "sent": "Look at the big map.",
     "palmTok": [["-", "s"], ["a", "v"], ["p", "c"]],
     "fingers": [
         {"tab": "m", "tabT": "c", "w": "map", "icon": "🗺️", "tok": [["m", "c", "dot"], ["a", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "c", "tabT": "c", "w": "cap", "icon": "🧢", "tok": [["c", "c", "dot"], ["a", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "t", "tabT": "c", "w": "tap", "icon": "🚰", "tok": [["t", "c", "dot"], ["a", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "n", "tabT": "c", "w": "nap", "icon": "😴", "tok": [["n", "c", "dot"], ["a", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "l", "tabT": "c", "w": "lap", "icon": "🪑", "tok": [["l", "c", "dot"], ["a", "v", "dot"], ["p", "c", "dot"]]},
     ]},
    {"id": "a-ad", "series": "pink", "palm": "-ad", "ipa": "/æ/", "sent": "Dad is not sad today.",
     "palmTok": [["-", "s"], ["a", "v"], ["d", "c"]],
     "fingers": [
         {"tab": "d", "tabT": "c", "w": "dad", "icon": "👨‍👧", "tok": [["d", "c", "dot"], ["a", "v", "dot"], ["d", "c", "dot"]]},
         {"tab": "s", "tabT": "c", "w": "sad", "icon": "😢", "tok": [["s", "c", "dot"], ["a", "v", "dot"], ["d", "c", "dot"]]},
         {"tab": "m", "tabT": "c", "w": "mad", "icon": "😠", "tok": [["m", "c", "dot"], ["a", "v", "dot"], ["d", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pad", "icon": "🗒️", "tok": [["p", "c", "dot"], ["a", "v", "dot"], ["d", "c", "dot"]]},
         {"tab": "b", "tabT": "c", "w": "bad", "icon": "👎", "tok": [["b", "c", "dot"], ["a", "v", "dot"], ["d", "c", "dot"]]},
     ]},
    {"id": "a-en", "series": "pink", "palm": "-en", "ipa": "/ɛ/", "sent": "Ten men saw a red hen.",
     "palmTok": [["-", "s"], ["e", "v"], ["n", "c"]],
     "fingers": [
         {"tab": "h", "tabT": "c", "w": "hen", "icon": "🐔", "tok": [["h", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pen", "icon": "🖊️", "tok": [["p", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "t", "tabT": "c", "w": "ten", "icon": "🔟", "tok": [["t", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "m", "tabT": "c", "w": "men", "icon": "👥", "tok": [["m", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "d", "tabT": "c", "w": "den", "icon": "🦊", "tok": [["d", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"]]},
     ]},
    {"id": "a-et", "series": "pink", "palm": "-et", "ipa": "/ɛ/", "sent": "My pet got wet in the rain.",
     "palmTok": [["-", "s"], ["e", "v"], ["t", "c"]],
     "fingers": [
         {"tab": "n", "tabT": "c", "w": "net", "icon": "🥅", "tok": [["n", "c", "dot"], ["e", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pet", "icon": "🐶", "tok": [["p", "c", "dot"], ["e", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "j", "tabT": "c", "w": "jet", "icon": "✈️", "tok": [["j", "c", "dot"], ["e", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "v", "tabT": "c", "w": "vet", "icon": "🩺", "tok": [["v", "c", "dot"], ["e", "v", "dot"], ["t", "c", "dot"]]},
         {"tab": "w", "tabT": "c", "w": "wet", "icon": "💧", "tok": [["w", "c", "dot"], ["e", "v", "dot"], ["t", "c", "dot"]]},
     ]},
    {"id": "a-in", "series": "pink", "palm": "-in", "ipa": "/ɪ/", "sent": "Put the tin in the bin.",
     "palmTok": [["-", "s"], ["i", "v"], ["n", "c"]],
     "fingers": [
         {"tab": "p", "tabT": "c", "w": "pin", "icon": "📌", "tok": [["p", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "b", "tabT": "c", "w": "bin", "icon": "🗑️", "tok": [["b", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "f", "tabT": "c", "w": "fin", "icon": "🦈", "tok": [["f", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "t", "tabT": "c", "w": "tin", "icon": "🥫", "tok": [["t", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "w", "tabT": "c", "w": "win", "icon": "🏆", "tok": [["w", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"]]},
     ]},
    {"id": "a-ip", "series": "pink", "palm": "-ip", "ipa": "/ɪ/", "sent": "Zip up and do not rip it.",
     "palmTok": [["-", "s"], ["i", "v"], ["p", "c"]],
     "fingers": [
         {"tab": "l", "tabT": "c", "w": "lip", "icon": "👄", "tok": [["l", "c", "dot"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "z", "tabT": "c", "w": "zip", "icon": "🤐", "tok": [["z", "c", "dot"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "d", "tabT": "c", "w": "dip", "icon": "🥣", "tok": [["d", "c", "dot"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "h", "tabT": "c", "w": "hip", "icon": "🕺", "tok": [["h", "c", "dot"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "r", "tabT": "c", "w": "rip", "icon": "📄", "tok": [["r", "c", "dot"], ["i", "v", "dot"], ["p", "c", "dot"]]},
     ]},
    {"id": "a-op", "series": "pink", "palm": "-op", "ipa": "/ɒ-ɑ/", "sent": "Hop to the top and pop!",
     "palmTok": [["-", "s"], ["o", "v"], ["p", "c"]],
     "fingers": [
         {"tab": "m", "tabT": "c", "w": "mop", "icon": "🧹", "tok": [["m", "c", "dot"], ["o", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "t", "tabT": "c", "w": "top", "icon": "🪀", "tok": [["t", "c", "dot"], ["o", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "h", "tabT": "c", "w": "hop", "icon": "🐇", "tok": [["h", "c", "dot"], ["o", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pop", "icon": "🍿", "tok": [["p", "c", "dot"], ["o", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "c", "tabT": "c", "w": "cop", "icon": "👮", "tok": [["c", "c", "dot"], ["o", "v", "dot"], ["p", "c", "dot"]]},
     ]},
    {"id": "a-og", "series": "pink", "palm": "-og", "ipa": "/ɒ-ɑ/", "sent": "The dog sat on a log in fog.",
     "palmTok": [["-", "s"], ["o", "v"], ["g", "c"]],
     "fingers": [
         {"tab": "d", "tabT": "c", "w": "dog", "icon": "🐶", "tok": [["d", "c", "dot"], ["o", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "l", "tabT": "c", "w": "log", "icon": "🪵", "tok": [["l", "c", "dot"], ["o", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "f", "tabT": "c", "w": "fog", "icon": "🌫️", "tok": [["f", "c", "dot"], ["o", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "j", "tabT": "c", "w": "jog", "icon": "🏃", "tok": [["j", "c", "dot"], ["o", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "h", "tabT": "c", "w": "hog", "icon": "🐗", "tok": [["h", "c", "dot"], ["o", "v", "dot"], ["g", "c", "dot"]]},
     ]},
    {"id": "a-ug", "series": "pink", "palm": "-ug", "ipa": "/ʌ/", "sent": "A red bug is on the rug.",
     "palmTok": [["-", "s"], ["u", "v"], ["g", "c"]],
     "fingers": [
         {"tab": "b", "tabT": "c", "w": "bug", "icon": "🐞", "tok": [["b", "c", "dot"], ["u", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "m", "tabT": "c", "w": "mug", "icon": "☕", "tok": [["m", "c", "dot"], ["u", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "r", "tabT": "c", "w": "rug", "icon": "🧶", "tok": [["r", "c", "dot"], ["u", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "h", "tabT": "c", "w": "hug", "icon": "🤗", "tok": [["h", "c", "dot"], ["u", "v", "dot"], ["g", "c", "dot"]]},
         {"tab": "j", "tabT": "c", "w": "jug", "icon": "🏺", "tok": [["j", "c", "dot"], ["u", "v", "dot"], ["g", "c", "dot"]]},
     ]},
    {"id": "a-un", "series": "pink", "palm": "-un", "ipa": "/ʌ/", "sent": "Run in the sun for fun!",
     "palmTok": [["-", "s"], ["u", "v"], ["n", "c"]],
     "fingers": [
         {"tab": "s", "tabT": "c", "w": "sun", "icon": "☀️", "tok": [["s", "c", "dot"], ["u", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "b", "tabT": "c", "w": "bun", "icon": "🥯", "tok": [["b", "c", "dot"], ["u", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "r", "tabT": "c", "w": "run", "icon": "🏃‍♂️", "tok": [["r", "c", "dot"], ["u", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "n", "tabT": "c", "w": "nun", "icon": "🙏", "tok": [["n", "c", "dot"], ["u", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "f", "tabT": "c", "w": "fun", "icon": "🎉", "tok": [["f", "c", "dot"], ["u", "v", "dot"], ["n", "c", "dot"]]},
     ]},
    # --- BLUE SERIES: 10 BLENDS & DIGRAPHS HANDS ---
    {"id": "a-ell", "series": "blue", "palm": "-ell", "ipa": "/ɛl/", "sent": "Ring the bell by the well.",
     "palmTok": [["-", "s"], ["e", "v"], ["ll", "g"]],
     "fingers": [
         {"tab": "b", "tabT": "c", "w": "bell", "icon": "🔔", "tok": [["b", "c", "dot"], ["e", "v", "dot"], ["ll", "g", "dash"]]},
         {"tab": "sh", "tabT": "g", "w": "shell", "icon": "🐚", "tok": [["sh", "g", "dash"], ["e", "v", "dot"], ["ll", "g", "dash"]]},
         {"tab": "w", "tabT": "c", "w": "well", "icon": "⛲", "tok": [["w", "c", "dot"], ["e", "v", "dot"], ["ll", "g", "dash"]]},
         {"tab": "sm", "tabT": "c", "w": "smell", "icon": "👃", "tok": [["s", "c", "dot"], ["m", "c", "dot"], ["e", "v", "dot"], ["ll", "g", "dash"]]},
         {"tab": "y", "tabT": "c", "w": "yell", "icon": "🗣️", "tok": [["y", "c", "dot"], ["e", "v", "dot"], ["ll", "g", "dash"]]},
     ]},
    {"id": "a-ock", "series": "blue", "palm": "-ock", "ipa": "/ɒk/", "sent": "A sock is by the clock.",
     "palmTok": [["-", "s"], ["o", "v"], ["ck", "g"]],
     "fingers": [
         {"tab": "s", "tabT": "c", "w": "sock", "icon": "🧦", "tok": [["s", "c", "dot"], ["o", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "r", "tabT": "c", "w": "rock", "icon": "🪨", "tok": [["r", "c", "dot"], ["o", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "cl", "tabT": "c", "w": "clock", "icon": "⏰", "tok": [["c", "c", "dot"], ["l", "c", "dot"], ["o", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "l", "tabT": "c", "w": "lock", "icon": "🔒", "tok": [["l", "c", "dot"], ["o", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "bl", "tabT": "c", "w": "block", "icon": "🧱", "tok": [["b", "c", "dot"], ["l", "c", "dot"], ["o", "v", "dot"], ["ck", "g", "dash"]]},
     ]},
    {"id": "a-uck", "series": "blue", "palm": "-uck", "ipa": "/ʌk/", "sent": "The duck saw a red truck.",
     "palmTok": [["-", "s"], ["u", "v"], ["ck", "g"]],
     "fingers": [
         {"tab": "d", "tabT": "c", "w": "duck", "icon": "🦆", "tok": [["d", "c", "dot"], ["u", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "tr", "tabT": "c", "w": "truck", "icon": "🚚", "tok": [["t", "c", "dot"], ["r", "c", "dot"], ["u", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "l", "tabT": "c", "w": "luck", "icon": "🍀", "tok": [["l", "c", "dot"], ["u", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "p", "tabT": "c", "w": "puck", "icon": "🏒", "tok": [["p", "c", "dot"], ["u", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "b", "tabT": "c", "w": "buck", "icon": "🦌", "tok": [["b", "c", "dot"], ["u", "v", "dot"], ["ck", "g", "dash"]]},
     ]},
    {"id": "a-ing", "series": "blue", "palm": "-ing", "ipa": "/ɪŋ/", "sent": "The king can sing on a swing.",
     "palmTok": [["-", "s"], ["i", "v"], ["ng", "g"]],
     "fingers": [
         {"tab": "k", "tabT": "c", "w": "king", "icon": "🤴", "tok": [["k", "c", "dot"], ["i", "v", "dot"], ["ng", "g", "dash"]]},
         {"tab": "r", "tabT": "c", "w": "ring", "icon": "💍", "tok": [["r", "c", "dot"], ["i", "v", "dot"], ["ng", "g", "dash"]]},
         {"tab": "w", "tabT": "c", "w": "wing", "icon": "🪽", "tok": [["w", "c", "dot"], ["i", "v", "dot"], ["ng", "g", "dash"]]},
         {"tab": "sw", "tabT": "c", "w": "swing", "icon": "🛝", "tok": [["s", "c", "dot"], ["w", "c", "dot"], ["i", "v", "dot"], ["ng", "g", "dash"]]},
         {"tab": "s", "tabT": "c", "w": "sing", "icon": "🎤", "tok": [["s", "c", "dot"], ["i", "v", "dot"], ["ng", "g", "dash"]]},
     ]},
    {"id": "a-ack", "series": "blue", "palm": "-ack", "ipa": "/æk/", "sent": "Pack a snack in the sack.",
     "palmTok": [["-", "s"], ["a", "v"], ["ck", "g"]],
     "fingers": [
         {"tab": "b", "tabT": "c", "w": "back", "icon": "🔙", "tok": [["b", "c", "dot"], ["a", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "p", "tabT": "c", "w": "pack", "icon": "🎒", "tok": [["p", "c", "dot"], ["a", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "s", "tabT": "c", "w": "sack", "icon": "🛍️", "tok": [["s", "c", "dot"], ["a", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "sn", "tabT": "c", "w": "snack", "icon": "🥨", "tok": [["s", "c", "dot"], ["n", "c", "dot"], ["a", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "tr", "tabT": "c", "w": "track", "icon": "🛤️", "tok": [["t", "c", "dot"], ["r", "c", "dot"], ["a", "v", "dot"], ["ck", "g", "dash"]]},
     ]},
    {"id": "a-ump", "series": "blue", "palm": "-ump", "ipa": "/ʌmp/", "sent": "Jump over the big stump!",
     "palmTok": [["-", "s"], ["u", "v"], ["m", "c"], ["p", "c"]],
     "fingers": [
         {"tab": "j", "tabT": "c", "w": "jump", "icon": "🦘", "tok": [["j", "c", "dot"], ["u", "v", "dot"], ["m", "c", "dot"], ["p", "c", "dot"]]},
         {"tab": "b", "tabT": "c", "w": "bump", "icon": "💥", "tok": [["b", "c", "dot"], ["u", "v", "dot"], ["m", "c", "dot"], ["p", "c", "dot"]]},
         {"tab": "l", "tabT": "c", "w": "lump", "icon": "🪨", "tok": [["l", "c", "dot"], ["u", "v", "dot"], ["m", "c", "dot"], ["p", "c", "dot"]]},
         {"tab": "p", "tabT": "c", "w": "pump", "icon": "⛽", "tok": [["p", "c", "dot"], ["u", "v", "dot"], ["m", "c", "dot"], ["p", "c", "dot"]]},
         {"tab": "st", "tabT": "c", "w": "stump", "icon": "🪵", "tok": [["s", "c", "dot"], ["t", "c", "dot"], ["u", "v", "dot"], ["m", "c", "dot"], ["p", "c", "dot"]]},
     ]},
    {"id": "a-ash", "series": "blue", "palm": "-ash", "ipa": "/æʃ/", "sent": "Splash water with a flash!",
     "palmTok": [["-", "s"], ["a", "v"], ["sh", "g"]],
     "fingers": [
         {"tab": "c", "tabT": "c", "w": "cash", "icon": "💵", "tok": [["c", "c", "dot"], ["a", "v", "dot"], ["sh", "g", "dash"]]},
         {"tab": "fl", "tabT": "c", "w": "flash", "icon": "⚡", "tok": [["f", "c", "dot"], ["l", "c", "dot"], ["a", "v", "dot"], ["sh", "g", "dash"]]},
         {"tab": "cr", "tabT": "c", "w": "crash", "icon": "💢", "tok": [["c", "c", "dot"], ["r", "c", "dot"], ["a", "v", "dot"], ["sh", "g", "dash"]]},
         {"tab": "spl", "tabT": "c", "w": "splash", "icon": "💦", "tok": [["s", "c", "dot"], ["p", "c", "dot"], ["l", "c", "dot"], ["a", "v", "dot"], ["sh", "g", "dash"]]},
         {"tab": "tr", "tabT": "c", "w": "trash", "icon": "🗑️", "tok": [["t", "c", "dot"], ["r", "c", "dot"], ["a", "v", "dot"], ["sh", "g", "dash"]]},
     ]},
    {"id": "a-sh", "series": "blue", "palm": "sh", "ipa": "/ʃ/", "sent": "A big fish swims by the ship.",
     "palmTok": [["sh", "g"]],
     "fingers": [
         {"tab": "sh-", "tabT": "g", "w": "ship", "icon": "🚢", "tok": [["sh", "g", "dash"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "sh-", "tabT": "g", "w": "shop", "icon": "🏪", "tok": [["sh", "g", "dash"], ["o", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "sh-", "tabT": "g", "w": "shed", "icon": "🛖", "tok": [["sh", "g", "dash"], ["e", "v", "dot"], ["d", "c", "dot"]]},
         {"tab": "-sh", "tabT": "g", "w": "fish", "icon": "🐟", "tok": [["f", "c", "dot"], ["i", "v", "dot"], ["sh", "g", "dash"]]},
         {"tab": "-sh", "tabT": "g", "w": "brush", "icon": "🖌️", "tok": [["b", "c", "dot"], ["r", "c", "dot"], ["u", "v", "dot"], ["sh", "g", "dash"]]},
     ]},
    {"id": "a-ch", "series": "blue", "palm": "ch", "ipa": "/tʃ/", "sent": "The chick sat on a bench.",
     "palmTok": [["ch", "g"]],
     "fingers": [
         {"tab": "ch-", "tabT": "g", "w": "chip", "icon": "🍟", "tok": [["ch", "g", "dash"], ["i", "v", "dot"], ["p", "c", "dot"]]},
         {"tab": "ch-", "tabT": "g", "w": "chick", "icon": "🐥", "tok": [["ch", "g", "dash"], ["i", "v", "dot"], ["ck", "g", "dash"]]},
         {"tab": "ch-", "tabT": "g", "w": "chin", "icon": "🙂", "tok": [["ch", "g", "dash"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "ch-", "tabT": "g", "w": "chest", "icon": "🧰", "tok": [["ch", "g", "dash"], ["e", "v", "dot"], ["s", "c", "dot"], ["t", "c", "dot"]]},
         {"tab": "-ch", "tabT": "g", "w": "bench", "icon": "🪑", "tok": [["b", "c", "dot"], ["e", "v", "dot"], ["n", "c", "dot"], ["ch", "g", "dash"]]},
     ]},
    {"id": "a-th", "series": "blue", "palm": "th", "ipa": "/θ/", "sent": "A moth flew down the path.",
     "palmTok": [["th", "g"]],
     "fingers": [
         {"tab": "th-", "tabT": "g", "w": "thumb", "icon": "👍", "tok": [["th", "g", "dash"], ["u", "v", "dot"], ["m", "c", "dot"], ["b", "s", "none"]]},
         {"tab": "th-", "tabT": "g", "w": "thin", "icon": "📏", "tok": [["th", "g", "dash"], ["i", "v", "dot"], ["n", "c", "dot"]]},
         {"tab": "-th", "tabT": "g", "w": "bath", "icon": "🛁", "tok": [["b", "c", "dot"], ["a", "v", "dot"], ["th", "g", "dash"]]},
         {"tab": "-th", "tabT": "g", "w": "path", "icon": "🛤️", "tok": [["p", "c", "dot"], ["a", "v", "dot"], ["th", "g", "dash"]]},
         {"tab": "-th", "tabT": "g", "w": "moth", "icon": "🦋", "tok": [["m", "c", "dot"], ["o", "v", "dot"], ["th", "g", "dash"]]},
     ]},
    # --- GREEN SERIES: 8 LONG VOWELS & R-CONTROLLED HANDS ---
    {"id": "a-ake", "series": "green", "palm": "-ake", "ipa": "/eɪk/", "sent": "Let us bake a cake by the lake.",
     "palmTok": [["-", "s"], ["a", "v"], ["k", "c"], ["e", "s"]],
     "fingers": [
         {"tab": "c", "tabT": "c", "w": "cake", "icon": "🎂", "tok": [["c", "c", "dot"], ["a", "v", "dot"], ["k", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "l", "tabT": "c", "w": "lake", "icon": "🏞️", "tok": [["l", "c", "dot"], ["a", "v", "dot"], ["k", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "sn", "tabT": "c", "w": "snake", "icon": "🐍", "tok": [["s", "c", "dot"], ["n", "c", "dot"], ["a", "v", "dot"], ["k", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "r", "tabT": "c", "w": "rake", "icon": "🍂", "tok": [["r", "c", "dot"], ["a", "v", "dot"], ["k", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "b", "tabT": "c", "w": "bake", "icon": "👩‍🍳", "tok": [["b", "c", "dot"], ["a", "v", "dot"], ["k", "c", "dot"], ["e", "s", "none"]]},
     ]},
    {"id": "a-ine", "series": "green", "palm": "-ine", "ipa": "/aɪn/", "sent": "Nine pine trees shine bright.",
     "palmTok": [["-", "s"], ["i", "v"], ["n", "c"], ["e", "s"]],
     "fingers": [
         {"tab": "n", "tabT": "c", "w": "nine", "icon": "9️⃣", "tok": [["n", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "p", "tabT": "c", "w": "pine", "icon": "🌲", "tok": [["p", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "v", "tabT": "c", "w": "vine", "icon": "🌿", "tok": [["v", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "l", "tabT": "c", "w": "line", "icon": "📏", "tok": [["l", "c", "dot"], ["i", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "sh", "tabT": "g", "w": "shine", "icon": "✨", "tok": [["sh", "g", "dash"], ["i", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
     ]},
    {"id": "a-one", "series": "green", "palm": "-one", "ipa": "/oʊn/", "sent": "The dog hid a bone by a stone.",
     "palmTok": [["-", "s"], ["o", "v"], ["n", "c"], ["e", "s"]],
     "fingers": [
         {"tab": "b", "tabT": "c", "w": "bone", "icon": "🦴", "tok": [["b", "c", "dot"], ["o", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "c", "tabT": "c", "w": "cone", "icon": "🍦", "tok": [["c", "c", "dot"], ["o", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "st", "tabT": "c", "w": "stone", "icon": "🪨", "tok": [["s", "c", "dot"], ["t", "c", "dot"], ["o", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "ph", "tabT": "g", "w": "phone", "icon": "📱", "tok": [["ph", "g", "dash"], ["o", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
         {"tab": "thr", "tabT": "g", "w": "throne", "icon": "👑", "tok": [["th", "g", "dash"], ["r", "c", "dot"], ["o", "v", "dot"], ["n", "c", "dot"], ["e", "s", "none"]]},
     ]},
    {"id": "a-ain", "series": "green", "palm": "-ain", "ipa": "/eɪn/", "sent": "The fast train rides in the rain.",
     "palmTok": [["-", "s"], ["ai", "g"], ["n", "c"]],
     "fingers": [
         {"tab": "r", "tabT": "c", "w": "rain", "icon": "🌧️", "tok": [["r", "c", "dot"], ["ai", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "tr", "tabT": "c", "w": "train", "icon": "🚂", "tok": [["t", "c", "dot"], ["r", "c", "dot"], ["ai", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "ch", "tabT": "g", "w": "chain", "icon": "⛓️", "tok": [["ch", "g", "dash"], ["ai", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "br", "tabT": "c", "w": "brain", "icon": "🧠", "tok": [["b", "c", "dot"], ["r", "c", "dot"], ["ai", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "gr", "tabT": "c", "w": "grain", "icon": "🌾", "tok": [["g", "c", "dot"], ["r", "c", "dot"], ["ai", "g", "dash"], ["n", "c", "dot"]]},
     ]},
    {"id": "a-ee", "series": "green", "palm": "ee", "ipa": "/iː/", "sent": "A bee flew over the green tree.",
     "palmTok": [["ee", "g"]],
     "fingers": [
         {"tab": "b-", "tabT": "c", "w": "bee", "icon": "🐝", "tok": [["b", "c", "dot"], ["ee", "g", "dash"]]},
         {"tab": "tr-", "tabT": "c", "w": "tree", "icon": "🌳", "tok": [["t", "c", "dot"], ["r", "c", "dot"], ["ee", "g", "dash"]]},
         {"tab": "f-t", "tabT": "c", "w": "feet", "icon": "🦶", "tok": [["f", "c", "dot"], ["ee", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "sh-p", "tabT": "g", "w": "sheep", "icon": "🐑", "tok": [["sh", "g", "dash"], ["ee", "g", "dash"], ["p", "c", "dot"]]},
         {"tab": "wh-l", "tabT": "g", "w": "wheel", "icon": "🛞", "tok": [["wh", "g", "dash"], ["ee", "g", "dash"], ["l", "c", "dot"]]},
     ]},
    {"id": "a-oo", "series": "green", "palm": "oo", "ipa": "/uː/", "sent": "See the moon with a bright boot.",
     "palmTok": [["oo", "g"]],
     "fingers": [
         {"tab": "m-n", "tabT": "c", "w": "moon", "icon": "🌕", "tok": [["m", "c", "dot"], ["oo", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "sp-n", "tabT": "c", "w": "spoon", "icon": "🥄", "tok": [["s", "c", "dot"], ["p", "c", "dot"], ["oo", "g", "dash"], ["n", "c", "dot"]]},
         {"tab": "b-t", "tabT": "c", "w": "boot", "icon": "🥾", "tok": [["b", "c", "dot"], ["oo", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "br-m", "tabT": "c", "w": "broom", "icon": "🧹", "tok": [["b", "c", "dot"], ["r", "c", "dot"], ["oo", "g", "dash"], ["m", "c", "dot"]]},
         {"tab": "t-th", "tabT": "g", "w": "tooth", "icon": "🦷", "tok": [["t", "c", "dot"], ["oo", "g", "dash"], ["th", "g", "dash"]]},
     ]},
    {"id": "a-ight", "series": "green", "palm": "-ight", "ipa": "/aɪt/", "sent": "The bright light shines at night.",
     "palmTok": [["-", "s"], ["igh", "g"], ["t", "c"]],
     "fingers": [
         {"tab": "l", "tabT": "c", "w": "light", "icon": "💡", "tok": [["l", "c", "dot"], ["igh", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "n", "tabT": "c", "w": "night", "icon": "🌙", "tok": [["n", "c", "dot"], ["igh", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "r", "tabT": "c", "w": "right", "icon": "➡️", "tok": [["r", "c", "dot"], ["igh", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "br", "tabT": "c", "w": "bright", "icon": "🌟", "tok": [["b", "c", "dot"], ["r", "c", "dot"], ["igh", "g", "dash"], ["t", "c", "dot"]]},
         {"tab": "fr", "tabT": "c", "w": "fright", "icon": "👻", "tok": [["f", "c", "dot"], ["r", "c", "dot"], ["igh", "g", "dash"], ["t", "c", "dot"]]},
     ]},
    {"id": "a-ar", "series": "green", "palm": "ar", "ipa": "/ɑːr/", "sent": "A red car drove to the farm.",
     "palmTok": [["ar", "g"]],
     "fingers": [
         {"tab": "c-", "tabT": "c", "w": "car", "icon": "🚗", "tok": [["c", "c", "dot"], ["ar", "g", "dash"]]},
         {"tab": "st-", "tabT": "c", "w": "star", "icon": "⭐", "tok": [["s", "c", "dot"], ["t", "c", "dot"], ["ar", "g", "dash"]]},
         {"tab": "j-", "tabT": "c", "w": "jar", "icon": "🫙", "tok": [["j", "c", "dot"], ["ar", "g", "dash"]]},
         {"tab": "f-m", "tabT": "c", "w": "farm", "icon": "🚜", "tok": [["f", "c", "dot"], ["ar", "g", "dash"], ["m", "c", "dot"]]},
         {"tab": "sh-k", "tabT": "g", "w": "shark", "icon": "🦈", "tok": [["sh", "g", "dash"], ["ar", "g", "dash"], ["k", "c", "dot"]]},
     ]},
]

# 140 Native English Phonics Deck Cards (Short A/E/I/O/U: 100, Long Vowels: 25, Heart Words: 15)
CARDS_EN = [
    # SHORT A (20)
    {"w": "cat", "suit": "a", "fam": "-at", "lvl": "CVC", "icon": "🐱", "s": "The <b>cat</b> sat on a mat.", "g": [["c", "dot", 0], ["a", "dot", 1], ["t", "dot", 1]]},
    {"w": "hat", "suit": "a", "fam": "-at", "lvl": "CVC", "icon": "🎩", "s": "Dad has a red <b>hat</b>.", "g": [["h", "dot", 0], ["a", "dot", 1], ["t", "dot", 1]]},
    {"w": "bat", "suit": "a", "fam": "-at", "lvl": "CVC", "icon": "🦇", "s": "A black <b>bat</b> can fly.", "g": [["b", "dot", 0], ["a", "dot", 1], ["t", "dot", 1]]},
    {"w": "rat", "suit": "a", "fam": "-at", "lvl": "CVC", "icon": "🐀", "s": "The <b>rat</b> ran to the bag.", "g": [["r", "dot", 0], ["a", "dot", 1], ["t", "dot", 1]]},
    {"w": "mat", "suit": "a", "fam": "-at", "lvl": "CVC", "icon": "🧘", "s": "Sit on the soft <b>mat</b>.", "g": [["m", "dot", 0], ["a", "dot", 1], ["t", "dot", 1]]},
    {"w": "man", "suit": "a", "fam": "-an", "lvl": "CVC", "icon": "👨", "s": "The <b>man</b> has a big van.", "g": [["m", "dot", 0], ["a", "dot", 1], ["n", "dot", 1]]},
    {"w": "pan", "suit": "a", "fam": "-an", "lvl": "CVC", "icon": "🍳", "s": "The <b>pan</b> is very hot.", "g": [["p", "dot", 0], ["a", "dot", 1], ["n", "dot", 1]]},
    {"w": "fan", "suit": "a", "fam": "-an", "lvl": "CVC", "icon": "🪭", "s": "Turn on the cool <b>fan</b>.", "g": [["f", "dot", 0], ["a", "dot", 1], ["n", "dot", 1]]},
    {"w": "van", "suit": "a", "fam": "-an", "lvl": "CVC", "icon": "🚐", "s": "We ride in a blue <b>van</b>.", "g": [["v", "dot", 0], ["a", "dot", 1], ["n", "dot", 1]]},
    {"w": "can", "suit": "a", "fam": "-an", "lvl": "CVC", "icon": "🥫", "s": "Put the lid on the <b>can</b>.", "g": [["c", "dot", 0], ["a", "dot", 1], ["n", "dot", 1]]},
    {"w": "map", "suit": "a", "fam": "-ap", "lvl": "CVC", "icon": "🗺️", "s": "Look at the big <b>map</b>.", "g": [["m", "dot", 0], ["a", "dot", 1], ["p", "dot", 1]]},
    {"w": "cap", "suit": "a", "fam": "-ap", "lvl": "CVC", "icon": "🧢", "s": "Sam put on his <b>cap</b>.", "g": [["c", "dot", 0], ["a", "dot", 1], ["p", "dot", 1]]},
    {"w": "tap", "suit": "a", "fam": "-ap", "lvl": "CVC", "icon": "🚰", "s": "Water drips from the <b>tap</b>.", "g": [["t", "dot", 0], ["a", "dot", 1], ["p", "dot", 1]]},
    {"w": "nap", "suit": "a", "fam": "-ap", "lvl": "CVC", "icon": "😴", "s": "The pup had a long <b>nap</b>.", "g": [["n", "dot", 0], ["a", "dot", 1], ["p", "dot", 1]]},
    {"w": "lap", "suit": "a", "fam": "-ap", "lvl": "CVC", "icon": "🪑", "s": "The cat sits on my <b>lap</b>.", "g": [["l", "dot", 0], ["a", "dot", 1], ["p", "dot", 1]]},
    {"w": "bag", "suit": "a", "fam": "-ag", "lvl": "CVC", "icon": "🎒", "s": "Pack your book in the <b>bag</b>.", "g": [["b", "dot", 0], ["a", "dot", 1], ["g", "dot", 1]]},
    {"w": "tag", "suit": "a", "fam": "-ag", "lvl": "CVC", "icon": "🏷️", "s": "The box has a red <b>tag</b>.", "g": [["t", "dot", 0], ["a", "dot", 1], ["g", "dot", 1]]},
    {"w": "flag", "suit": "a", "fam": "-ag", "lvl": "Blend", "icon": "🚩", "s": "See the <b>flag</b> wave up high.", "g": [["f", "dot", 0], ["l", "dot", 0], ["a", "dot", 1], ["g", "dot", 1]]},
    {"w": "rag", "suit": "a", "fam": "-ag", "lvl": "CVC", "icon": "🧻", "s": "Wipe the spill with a <b>rag</b>.", "g": [["r", "dot", 0], ["a", "dot", 1], ["g", "dot", 1]]},
    {"w": "wag", "suit": "a", "fam": "-ag", "lvl": "CVC", "icon": "🐕", "s": "My dog will <b>wag</b> its tail.", "g": [["w", "dot", 0], ["a", "dot", 1], ["g", "dot", 1]]},
    # SHORT E (20)
    {"w": "hen", "suit": "e", "fam": "-en", "lvl": "CVC", "icon": "🐔", "s": "The red <b>hen</b> laid an egg.", "g": [["h", "dot", 0], ["e", "dot", 1], ["n", "dot", 1]]},
    {"w": "pen", "suit": "e", "fam": "-en", "lvl": "CVC", "icon": "🖊️", "s": "I write with a blue <b>pen</b>.", "g": [["p", "dot", 0], ["e", "dot", 1], ["n", "dot", 1]]},
    {"w": "ten", "suit": "e", "fam": "-en", "lvl": "CVC", "icon": "🔟", "s": "I can count up to <b>ten</b>.", "g": [["t", "dot", 0], ["e", "dot", 1], ["n", "dot", 1]]},
    {"w": "men", "suit": "e", "fam": "-en", "lvl": "CVC", "icon": "👥", "s": "The <b>men</b> fixed the truck.", "g": [["m", "dot", 0], ["e", "dot", 1], ["n", "dot", 1]]},
    {"w": "den", "suit": "e", "fam": "-en", "lvl": "CVC", "icon": "🦊", "s": "The fox naps in its <b>den</b>.", "g": [["d", "dot", 0], ["e", "dot", 1], ["n", "dot", 1]]},
    {"w": "net", "suit": "e", "fam": "-et", "lvl": "CVC", "icon": "🥅", "s": "Catch the bug in the <b>net</b>.", "g": [["n", "dot", 0], ["e", "dot", 1], ["t", "dot", 1]]},
    {"w": "pet", "suit": "e", "fam": "-et", "lvl": "CVC", "icon": "🐶", "s": "My dog is a fun <b>pet</b>.", "g": [["p", "dot", 0], ["e", "dot", 1], ["t", "dot", 1]]},
    {"w": "jet", "suit": "e", "fam": "-et", "lvl": "CVC", "icon": "✈️", "s": "The fast <b>jet</b> is in the sky.", "g": [["j", "dot", 0], ["e", "dot", 1], ["t", "dot", 1]]},
    {"w": "vet", "suit": "e", "fam": "-et", "lvl": "CVC", "icon": "🩺", "s": "The <b>vet</b> helps my sick pup.", "g": [["v", "dot", 0], ["e", "dot", 1], ["t", "dot", 1]]},
    {"w": "wet", "suit": "e", "fam": "-et", "lvl": "CVC", "icon": "💧", "s": "The rain got my hat <b>wet</b>.", "g": [["w", "dot", 0], ["e", "dot", 1], ["t", "dot", 1]]},
    {"w": "bed", "suit": "e", "fam": "-ed", "lvl": "CVC", "icon": "🛏️", "s": "Jump into your warm <b>bed</b>.", "g": [["b", "dot", 0], ["e", "dot", 1], ["d", "dot", 1]]},
    {"w": "red", "suit": "e", "fam": "-ed", "lvl": "CVC", "icon": "🔴", "s": "She has a bright <b>red</b> cup.", "g": [["r", "dot", 0], ["e", "dot", 1], ["d", "dot", 1]]},
    {"w": "sled", "suit": "e", "fam": "-ed", "lvl": "Blend", "icon": "🛷", "s": "We go fast on the <b>sled</b>.", "g": [["s", "dot", 0], ["l", "dot", 0], ["e", "dot", 1], ["d", "dot", 1]]},
    {"w": "shed", "suit": "e", "fam": "-ed", "lvl": "Digraph", "icon": "🛖", "s": "The bike is in the <b>shed</b>.", "g": [["sh", "dash", 0], ["e", "dot", 1], ["d", "dot", 1]]},
    {"w": "fed", "suit": "e", "fam": "-ed", "lvl": "CVC", "icon": "🥣", "s": "Ben <b>fed</b> the big dog.", "g": [["f", "dot", 0], ["e", "dot", 1], ["d", "dot", 1]]},
    {"w": "bell", "suit": "e", "fam": "-ell", "lvl": "FLSZ", "icon": "🔔", "s": "Ring the loud gold <b>bell</b>.", "g": [["b", "dot", 0], ["e", "dot", 1], ["ll", "dash", 1]]},
    {"w": "shell", "suit": "e", "fam": "-ell", "lvl": "Digraph", "icon": "🐚", "s": "I found a pink sea <b>shell</b>.", "g": [["sh", "dash", 0], ["e", "dot", 1], ["ll", "dash", 1]]},
    {"w": "well", "suit": "e", "fam": "-ell", "lvl": "FLSZ", "icon": "⛲", "s": "Drop a coin in the <b>well</b>.", "g": [["w", "dot", 0], ["e", "dot", 1], ["ll", "dash", 1]]},
    {"w": "smell", "suit": "e", "fam": "-ell", "lvl": "Blend", "icon": "👃", "s": "Stop and <b>smell</b> the rose.", "g": [["s", "dot", 0], ["m", "dot", 0], ["e", "dot", 1], ["ll", "dash", 1]]},
    {"w": "yell", "suit": "e", "fam": "-ell", "lvl": "FLSZ", "icon": "🗣️", "s": "Do not <b>yell</b> in the room.", "g": [["y", "dot", 0], ["e", "dot", 1], ["ll", "dash", 1]]},
    # SHORT I (20)
    {"w": "pig", "suit": "i", "fam": "-ig", "lvl": "CVC", "icon": "🐷", "s": "The pink <b>pig</b> is in mud.", "g": [["p", "dot", 0], ["i", "dot", 1], ["g", "dot", 1]]},
    {"w": "wig", "suit": "i", "fam": "-ig", "lvl": "CVC", "icon": "🧑‍🎤", "s": "He wore a silly blue <b>wig</b>.", "g": [["w", "dot", 0], ["i", "dot", 1], ["g", "dot", 1]]},
    {"w": "dig", "suit": "i", "fam": "-ig", "lvl": "CVC", "icon": "🪏", "s": "My dog likes to <b>dig</b> holes.", "g": [["d", "dot", 0], ["i", "dot", 1], ["g", "dot", 1]]},
    {"w": "fig", "suit": "i", "fam": "-ig", "lvl": "CVC", "icon": "🫐", "s": "I ate a sweet <b>fig</b> snack.", "g": [["f", "dot", 0], ["i", "dot", 1], ["g", "dot", 1]]},
    {"w": "twig", "suit": "i", "fam": "-ig", "lvl": "Blend", "icon": "🪵", "s": "The bird got a small <b>twig</b>.", "g": [["t", "dot", 0], ["w", "dot", 0], ["i", "dot", 1], ["g", "dot", 1]]},
    {"w": "pin", "suit": "i", "fam": "-in", "lvl": "CVC", "icon": "📌", "s": "Do not step on the <b>pin</b>.", "g": [["p", "dot", 0], ["i", "dot", 1], ["n", "dot", 1]]},
    {"w": "bin", "suit": "i", "fam": "-in", "lvl": "CVC", "icon": "🗑️", "s": "Put the cup in the <b>bin</b>.", "g": [["b", "dot", 0], ["i", "dot", 1], ["n", "dot", 1]]},
    {"w": "fin", "suit": "i", "fam": "-in", "lvl": "CVC", "icon": "🦈", "s": "A big fish has a <b>fin</b>.", "g": [["f", "dot", 0], ["i", "dot", 1], ["n", "dot", 1]]},
    {"w": "tin", "suit": "i", "fam": "-in", "lvl": "CVC", "icon": "🥫", "s": "The mints are in a <b>tin</b>.", "g": [["t", "dot", 0], ["i", "dot", 1], ["n", "dot", 1]]},
    {"w": "win", "suit": "i", "fam": "-in", "lvl": "CVC", "icon": "🏆", "s": "Our team wants to <b>win</b>!", "g": [["w", "dot", 0], ["i", "dot", 1], ["n", "dot", 1]]},
    {"w": "lip", "suit": "i", "fam": "-ip", "lvl": "CVC", "icon": "👄", "s": "He bit his top <b>lip</b>.", "g": [["l", "dot", 0], ["i", "dot", 1], ["p", "dot", 1]]},
    {"w": "zip", "suit": "i", "fam": "-ip", "lvl": "CVC", "icon": "🤐", "s": "<b>Zip</b> up your warm coat.", "g": [["z", "dot", 0], ["i", "dot", 1], ["p", "dot", 1]]},
    {"w": "ship", "suit": "i", "fam": "-ip", "lvl": "Digraph", "icon": "🚢", "s": "The big <b>ship</b> can go fast.", "g": [["sh", "dash", 0], ["i", "dot", 1], ["p", "dot", 1]]},
    {"w": "dip", "suit": "i", "fam": "-ip", "lvl": "CVC", "icon": "🥣", "s": "<b>Dip</b> the chip in the cup.", "g": [["d", "dot", 0], ["i", "dot", 1], ["p", "dot", 1]]},
    {"w": "clip", "suit": "i", "fam": "-ip", "lvl": "Blend", "icon": "📎", "s": "Use a <b>clip</b> for the map.", "g": [["c", "dot", 0], ["l", "dot", 0], ["i", "dot", 1], ["p", "dot", 1]]},
    {"w": "king", "suit": "i", "fam": "-ing", "lvl": "Digraph", "icon": "🤴", "s": "The <b>king</b> sits on a throne.", "g": [["k", "dot", 0], ["i", "dot", 1], ["ng", "dash", 1]]},
    {"w": "ring", "suit": "i", "fam": "-ing", "lvl": "Digraph", "icon": "💍", "s": "Mom has a gold <b>ring</b>.", "g": [["r", "dot", 0], ["i", "dot", 1], ["ng", "dash", 1]]},
    {"w": "wing", "suit": "i", "fam": "-ing", "lvl": "Digraph", "icon": "🪽", "s": "The duck flapped its <b>wing</b>.", "g": [["w", "dot", 0], ["i", "dot", 1], ["ng", "dash", 1]]},
    {"w": "swing", "suit": "i", "fam": "-ing", "lvl": "Blend+Dig", "icon": "🛝", "s": "Push me high on the <b>swing</b>.", "g": [["s", "dot", 0], ["w", "dot", 0], ["i", "dot", 1], ["ng", "dash", 1]]},
    {"w": "sing", "suit": "i", "fam": "-ing", "lvl": "Digraph", "icon": "🎤", "s": "We love to <b>sing</b> a song.", "g": [["s", "dot", 0], ["i", "dot", 1], ["ng", "dash", 1]]},
    # SHORT O (20)
    {"w": "mop", "suit": "o", "fam": "-op", "lvl": "CVC", "icon": "🧹", "s": "Use the <b>mop</b> on the floor.", "g": [["m", "dot", 0], ["o", "dot", 1], ["p", "dot", 1]]},
    {"w": "top", "suit": "o", "fam": "-op", "lvl": "CVC", "icon": "🪀", "s": "Spin the red <b>top</b> fast.", "g": [["t", "dot", 0], ["o", "dot", 1], ["p", "dot", 1]]},
    {"w": "hop", "suit": "o", "fam": "-op", "lvl": "CVC", "icon": "🐇", "s": "The frog can <b>hop</b> up.", "g": [["h", "dot", 0], ["o", "dot", 1], ["p", "dot", 1]]},
    {"w": "pop", "suit": "o", "fam": "-op", "lvl": "CVC", "icon": "🍿", "s": "Hear the hot corn <b>pop</b>!", "g": [["p", "dot", 0], ["o", "dot", 1], ["p", "dot", 1]]},
    {"w": "shop", "suit": "o", "fam": "-op", "lvl": "Digraph", "icon": "🏪", "s": "We got milk at the <b>shop</b>.", "g": [["sh", "dash", 0], ["o", "dot", 1], ["p", "dot", 1]]},
    {"w": "pot", "suit": "o", "fam": "-ot", "lvl": "CVC", "icon": "🍲", "s": "Stir the soup in the <b>pot</b>.", "g": [["p", "dot", 0], ["o", "dot", 1], ["t", "dot", 1]]},
    {"w": "dot", "suit": "o", "fam": "-ot", "lvl": "CVC", "icon": "🔵", "s": "Draw a blue <b>dot</b> here.", "g": [["d", "dot", 0], ["o", "dot", 1], ["t", "dot", 1]]},
    {"w": "hot", "suit": "o", "fam": "-ot", "lvl": "CVC", "icon": "🔥", "s": "The bright sun is <b>hot</b>.", "g": [["h", "dot", 0], ["o", "dot", 1], ["t", "dot", 1]]},
    {"w": "cot", "suit": "o", "fam": "-ot", "lvl": "CVC", "icon": "🛏️", "s": "The baby naps on a <b>cot</b>.", "g": [["c", "dot", 0], ["o", "dot", 1], ["t", "dot", 1]]},
    {"w": "spot", "suit": "o", "fam": "-ot", "lvl": "Blend", "icon": "🐾", "s": "The pup has a black <b>spot</b>.", "g": [["s", "dot", 0], ["p", "dot", 0], ["o", "dot", 1], ["t", "dot", 1]]},
    {"w": "dog", "suit": "o", "fam": "-og", "lvl": "CVC", "icon": "🐶", "s": "The happy <b>dog</b> can run.", "g": [["d", "dot", 0], ["o", "dot", 1], ["g", "dot", 1]]},
    {"w": "frog", "suit": "o", "fam": "-og", "lvl": "Blend", "icon": "🐸", "s": "A green <b>frog</b> sat on a log.", "g": [["f", "dot", 0], ["r", "dot", 0], ["o", "dot", 1], ["g", "dot", 1]]},
    {"w": "log", "suit": "o", "fam": "-og", "lvl": "CVC", "icon": "🪵", "s": "Sit on the big wet <b>log</b>.", "g": [["l", "dot", 0], ["o", "dot", 1], ["g", "dot", 1]]},
    {"w": "fog", "suit": "o", "fam": "-og", "lvl": "CVC", "icon": "🌫️", "s": "I see thick gray <b>fog</b>.", "g": [["f", "dot", 0], ["o", "dot", 1], ["g", "dot", 1]]},
    {"w": "jog", "suit": "o", "fam": "-og", "lvl": "CVC", "icon": "🏃", "s": "Mom likes to <b>jog</b> fast.", "g": [["j", "dot", 0], ["o", "dot", 1], ["g", "dot", 1]]},
    {"w": "sock", "suit": "o", "fam": "-ock", "lvl": "Digraph", "icon": "🧦", "s": "I lost one red <b>sock</b>.", "g": [["s", "dot", 0], ["o", "dot", 1], ["ck", "dash", 1]]},
    {"w": "rock", "suit": "o", "fam": "-ock", "lvl": "Digraph", "icon": "🪨", "s": "A bug hid by the <b>rock</b>.", "g": [["r", "dot", 0], ["o", "dot", 1], ["ck", "dash", 1]]},
    {"w": "clock", "suit": "o", "fam": "-ock", "lvl": "Blend+Dig", "icon": "⏰", "s": "The <b>clock</b> says it is ten.", "g": [["c", "dot", 0], ["l", "dot", 0], ["o", "dot", 1], ["ck", "dash", 1]]},
    {"w": "lock", "suit": "o", "fam": "-ock", "lvl": "Digraph", "icon": "🔒", "s": "Turn the key in the <b>lock</b>.", "g": [["l", "dot", 0], ["o", "dot", 1], ["ck", "dash", 1]]},
    {"w": "block", "suit": "o", "fam": "-ock", "lvl": "Blend+Dig", "icon": "🧱", "s": "Stack one more red <b>block</b>.", "g": [["b", "dot", 0], ["l", "dot", 0], ["o", "dot", 1], ["ck", "dash", 1]]},
    # SHORT U (20)
    {"w": "bug", "suit": "u", "fam": "-ug", "lvl": "CVC", "icon": "🐞", "s": "A tiny red <b>bug</b> is here.", "g": [["b", "dot", 0], ["u", "dot", 1], ["g", "dot", 1]]},
    {"w": "mug", "suit": "u", "fam": "-ug", "lvl": "CVC", "icon": "☕", "s": "Dad has a big hot <b>mug</b>.", "g": [["m", "dot", 0], ["u", "dot", 1], ["g", "dot", 1]]},
    {"w": "rug", "suit": "u", "fam": "-ug", "lvl": "CVC", "icon": "🧶", "s": "The cat sits on the <b>rug</b>.", "g": [["r", "dot", 0], ["u", "dot", 1], ["g", "dot", 1]]},
    {"w": "hug", "suit": "u", "fam": "-ug", "lvl": "CVC", "icon": "🤗", "s": "Give your mom a big <b>hug</b>.", "g": [["h", "dot", 0], ["u", "dot", 1], ["g", "dot", 1]]},
    {"w": "jug", "suit": "u", "fam": "-ug", "lvl": "CVC", "icon": "🏺", "s": "Pour milk from the <b>jug</b>.", "g": [["j", "dot", 0], ["u", "dot", 1], ["g", "dot", 1]]},
    {"w": "sun", "suit": "u", "fam": "-un", "lvl": "CVC", "icon": "☀️", "s": "The bright <b>sun</b> is up.", "g": [["s", "dot", 0], ["u", "dot", 1], ["n", "dot", 1]]},
    {"w": "bun", "suit": "u", "fam": "-un", "lvl": "CVC", "icon": "🥯", "s": "I ate a warm soft <b>bun</b>.", "g": [["b", "dot", 0], ["u", "dot", 1], ["n", "dot", 1]]},
    {"w": "run", "suit": "u", "fam": "-un", "lvl": "CVC", "icon": "🏃‍♂️", "s": "See the fast dog <b>run</b>!", "g": [["r", "dot", 0], ["u", "dot", 1], ["n", "dot", 1]]},
    {"w": "nun", "suit": "u", "fam": "-un", "lvl": "CVC", "icon": "🙏", "s": "The kind <b>nun</b> smiled at us.", "g": [["n", "dot", 0], ["u", "dot", 1], ["n", "dot", 1]]},
    {"w": "fun", "suit": "u", "fam": "-un", "lvl": "CVC", "icon": "🎉", "s": "This card game is <b>fun</b>!", "g": [["f", "dot", 0], ["u", "dot", 1], ["n", "dot", 1]]},
    {"w": "tub", "suit": "u", "fam": "-ub", "lvl": "CVC", "icon": "🛁", "s": "The duck is in the <b>tub</b>.", "g": [["t", "dot", 0], ["u", "dot", 1], ["b", "dot", 1]]},
    {"w": "cub", "suit": "u", "fam": "-ub", "lvl": "CVC", "icon": "🐻", "s": "The bear <b>cub</b> likes to play.", "g": [["c", "dot", 0], ["u", "dot", 1], ["b", "dot", 1]]},
    {"w": "sub", "suit": "u", "fam": "-ub", "lvl": "CVC", "icon": "🥪", "s": "I had a fresh <b>sub</b> for lunch.", "g": [["s", "dot", 0], ["u", "dot", 1], ["b", "dot", 1]]},
    {"w": "club", "suit": "u", "fam": "-ub", "lvl": "Blend", "icon": "♣️", "s": "We are in the book <b>club</b>.", "g": [["c", "dot", 0], ["l", "dot", 0], ["u", "dot", 1], ["b", "dot", 1]]},
    {"w": "rub", "suit": "u", "fam": "-ub", "lvl": "CVC", "icon": "🧼", "s": "<b>Rub</b> your hands with soap.", "g": [["r", "dot", 0], ["u", "dot", 1], ["b", "dot", 1]]},
    {"w": "duck", "suit": "u", "fam": "-uck", "lvl": "Digraph", "icon": "🦆", "s": "The yellow <b>duck</b> can swim.", "g": [["d", "dot", 0], ["u", "dot", 1], ["ck", "dash", 1]]},
    {"w": "truck", "suit": "u", "fam": "-uck", "lvl": "Blend+Dig", "icon": "🚚", "s": "The big red <b>truck</b> is loud.", "g": [["t", "dot", 0], ["r", "dot", 0], ["u", "dot", 1], ["ck", "dash", 1]]},
    {"w": "luck", "suit": "u", "fam": "-uck", "lvl": "Digraph", "icon": "🍀", "s": "Wish me good <b>luck</b> today!", "g": [["l", "dot", 0], ["u", "dot", 1], ["ck", "dash", 1]]},
    {"w": "puck", "suit": "u", "fam": "-uck", "lvl": "Digraph", "icon": "🏒", "s": "Hit the black ice <b>puck</b>.", "g": [["p", "dot", 0], ["u", "dot", 1], ["ck", "dash", 1]]},
    {"w": "buck", "suit": "u", "fam": "-uck", "lvl": "Digraph", "icon": "🦌", "s": "A tall <b>buck</b> ran in the woods.", "g": [["b", "dot", 0], ["u", "dot", 1], ["ck", "dash", 1]]},
    # LONG VOWELS (25)
    {"w": "cake", "suit": "long", "fam": "-ake", "lvl": "Magic-e", "icon": "🎂", "s": "We ate pink birthday <b>cake</b>.", "g": [["c", "dot", 0], ["a_k_e", "vce", 1]]},
    {"w": "lake", "suit": "long", "fam": "-ake", "lvl": "Magic-e", "icon": "🏞️", "s": "Ducks swim in the blue <b>lake</b>.", "g": [["l", "dot", 0], ["a_k_e", "vce", 1]]},
    {"w": "snake", "suit": "long", "fam": "-ake", "lvl": "Magic-e", "icon": "🐍", "s": "A green <b>snake</b> slid by.", "g": [["s", "dot", 0], ["n", "dot", 0], ["a_k_e", "vce", 1]]},
    {"w": "rake", "suit": "long", "fam": "-ake", "lvl": "Magic-e", "icon": "🍂", "s": "Use the <b>rake</b> on the leaves.", "g": [["r", "dot", 0], ["a_k_e", "vce", 1]]},
    {"w": "bake", "suit": "long", "fam": "-ake", "lvl": "Magic-e", "icon": "👩‍🍳", "s": "Let us <b>bake</b> a warm bun.", "g": [["b", "dot", 0], ["a_k_e", "vce", 1]]},
    {"w": "nine", "suit": "long", "fam": "-ine", "lvl": "Magic-e", "icon": "9️⃣", "s": "I have <b>nine</b> red blocks.", "g": [["n", "dot", 0], ["i_n_e", "vce", 1]]},
    {"w": "pine", "suit": "long", "fam": "-ine", "lvl": "Magic-e", "icon": "🌲", "s": "Look at the tall <b>pine</b> tree.", "g": [["p", "dot", 0], ["i_n_e", "vce", 1]]},
    {"w": "vine", "suit": "long", "fam": "-ine", "lvl": "Magic-e", "icon": "🌿", "s": "Grapes grow on a green <b>vine</b>.", "g": [["v", "dot", 0], ["i_n_e", "vce", 1]]},
    {"w": "line", "suit": "long", "fam": "-ine", "lvl": "Magic-e", "icon": "📏", "s": "Stand in a straight <b>line</b>.", "g": [["l", "dot", 0], ["i_n_e", "vce", 1]]},
    {"w": "shine", "suit": "long", "fam": "-ine", "lvl": "Magic-e", "icon": "✨", "s": "The bright sun will <b>shine</b>.", "g": [["sh", "dash", 0], ["i_n_e", "vce", 1]]},
    {"w": "bone", "suit": "long", "fam": "-one", "lvl": "Magic-e", "icon": "🦴", "s": "The dog hid its big <b>bone</b>.", "g": [["b", "dot", 0], ["o_n_e", "vce", 1]]},
    {"w": "cone", "suit": "long", "fam": "-one", "lvl": "Magic-e", "icon": "🍦", "s": "I want an ice cream <b>cone</b>.", "g": [["c", "dot", 0], ["o_n_e", "vce", 1]]},
    {"w": "stone", "suit": "long", "fam": "-one", "lvl": "Magic-e", "icon": "🪨", "s": "Skip the flat <b>stone</b> on the lake.", "g": [["s", "dot", 0], ["t", "dot", 0], ["o_n_e", "vce", 1]]},
    {"w": "phone", "suit": "long", "fam": "-one", "lvl": "Magic-e", "icon": "📱", "s": "Dad picked up the <b>phone</b>.", "g": [["ph", "dash", 0], ["o_n_e", "vce", 1]]},
    {"w": "throne", "suit": "long", "fam": "-one", "lvl": "Magic-e", "icon": "👑", "s": "The queen sat on her <b>throne</b>.", "g": [["th", "dash", 0], ["r", "dot", 0], ["o_n_e", "vce", 1]]},
    {"w": "rain", "suit": "long", "fam": "-ain", "lvl": "Vowel Team", "icon": "🌧️", "s": "Put on boots in the <b>rain</b>.", "g": [["r", "dot", 0], ["ai", "dash", 1], ["n", "dot", 1]]},
    {"w": "train", "suit": "long", "fam": "-ain", "lvl": "Vowel Team", "icon": "🚂", "s": "The long <b>train</b> goes fast.", "g": [["t", "dot", 0], ["r", "dot", 0], ["ai", "dash", 1], ["n", "dot", 1]]},
    {"w": "chain", "suit": "long", "fam": "-ain", "lvl": "Vowel Team", "icon": "⛓️", "s": "Fix the bike <b>chain</b> now.", "g": [["ch", "dash", 0], ["ai", "dash", 1], ["n", "dot", 1]]},
    {"w": "brain", "suit": "long", "fam": "-ain", "lvl": "Vowel Team", "icon": "🧠", "s": "Reading makes your <b>brain</b> grow.", "g": [["b", "dot", 0], ["r", "dot", 0], ["ai", "dash", 1], ["n", "dot", 1]]},
    {"w": "grain", "suit": "long", "fam": "-ain", "lvl": "Vowel Team", "icon": "🌾", "s": "The hen pecks at the <b>grain</b>.", "g": [["g", "dot", 0], ["r", "dot", 0], ["ai", "dash", 1], ["n", "dot", 1]]},
    {"w": "light", "suit": "long", "fam": "-ight", "lvl": "Trigraph", "icon": "💡", "s": "Turn on the bright <b>light</b>.", "g": [["l", "dot", 0], ["igh", "dash", 1], ["t", "dot", 1]]},
    {"w": "night", "suit": "long", "fam": "-ight", "lvl": "Trigraph", "icon": "🌙", "s": "Stars shine in the <b>night</b>.", "g": [["n", "dot", 0], ["igh", "dash", 1], ["t", "dot", 1]]},
    {"w": "right", "suit": "long", "fam": "-ight", "lvl": "Trigraph", "icon": "➡️", "s": "Turn <b>right</b> at the red shop.", "g": [["r", "dot", 0], ["igh", "dash", 1], ["t", "dot", 1]]},
    {"w": "bright", "suit": "long", "fam": "-ight", "lvl": "Trigraph", "icon": "🌟", "s": "The sun is so <b>bright</b>!", "g": [["b", "dot", 0], ["r", "dot", 0], ["igh", "dash", 1], ["t", "dot", 1]]},
    {"w": "fright", "suit": "long", "fam": "-ight", "lvl": "Trigraph", "icon": "👻", "s": "The loud clap gave me a <b>fright</b>.", "g": [["f", "dot", 0], ["r", "dot", 0], ["igh", "dash", 1], ["t", "dot", 1]]},
    # HEART WORDS (15)
    {"w": "the", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "☝️", "s": "<b>The</b> cat sat on a mat.", "g": [["th", "dash", 0], ["e", "heart", 0]]},
    {"w": "I", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🙋", "s": "<b>I</b> can read this card!", "g": [["I", "heart", 0]]},
    {"w": "to", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "👉", "s": "We go <b>to</b> the big park.", "g": [["t", "dot", 0], ["o", "heart", 0]]},
    {"w": "no", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🚫", "s": "There is <b>no</b> bug in my mug.", "g": [["n", "dot", 0], ["o", "heart", 0]]},
    {"w": "go", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🟢", "s": "Ready, set, <b>go</b> run fast!", "g": [["g", "dot", 0], ["o", "heart", 0]]},
    {"w": "is", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🟰", "s": "My dog <b>is</b> so much fun.", "g": [["i", "dot", 0], ["s", "heart", 0]]},
    {"w": "was", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "⏪", "s": "The red hat <b>was</b> on the bed.", "g": [["w", "dot", 0], ["a", "heart", 0], ["s", "heart", 0]]},
    {"w": "said", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "💬", "s": "Mom <b>said</b> it is time to nap.", "g": [["s", "dot", 0], ["ai", "heart", 0], ["d", "dot", 0]]},
    {"w": "you", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🫵", "s": "Can <b>you</b> hop like a frog?", "g": [["y", "dot", 0], ["ou", "heart", 0]]},
    {"w": "of", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "🧃", "s": "I had a cup <b>of</b> cold milk.", "g": [["o", "heart", 0], ["f", "heart", 0]]},
    {"w": "he", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "👦", "s": "<b>He</b> has a fast red jet.", "g": [["h", "dot", 0], ["e", "heart", 0]]},
    {"w": "she", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "👧", "s": "<b>She</b> found a pink shell.", "g": [["sh", "dash", 0], ["e", "heart", 0]]},
    {"w": "we", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "👫", "s": "<b>We</b> love to sing and play.", "g": [["w", "dot", 0], ["e", "heart", 0]]},
    {"w": "my", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "❤️", "s": "This is <b>my</b> best red cap.", "g": [["m", "dot", 0], ["y", "heart", 0]]},
    {"w": "one", "suit": "heart", "fam": "♥ Heart", "lvl": "Heart Word", "icon": "1️⃣", "s": "I see <b>one</b> duck in the tub.", "g": [["one", "heart", 0]]},
]


def wslug(w: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-")


def strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


def synth_piper_ipa(ipa: str, dur: float, out_path: Path) -> None:
    if out_path.exists() and out_path.stat().st_size > 512:
        return
    with tempfile.TemporaryDirectory() as tmpd:
        wav = Path(tmpd) / "raw.wav"
        subprocess.run(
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


def concat_words_ffmpeg(word_paths: list[Path], out_path: Path) -> None:
    with tempfile.TemporaryDirectory() as tmpd:
        cleaned: list[Path] = []
        for idx, wp in enumerate(word_paths):
            c_wav = Path(tmpd) / f"w{idx}.wav"
            af = (
                "silenceremove=start_periods=1:start_threshold=-38dB:detection=peak,"
                "areverse,silenceremove=start_periods=1:start_threshold=-38dB:detection=peak,areverse,"
                "apad=pad_dur=0.22"
            )
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wp), "-ar", "24000", "-ac", "1", "-af", af, str(c_wav)],
                check=True,
            )
            cleaned.append(c_wav)
        list_txt = Path(tmpd) / "concat.txt"
        list_txt.write_text("\n".join(f"file '{p}'" for p in cleaned), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(list_txt), "-b:a", "96k", str(out_path)],
            check=True,
        )


async def synth_edge(sem: asyncio.Semaphore, text: str, rate: str, out_path: Path) -> None:
    if out_path.exists() and out_path.stat().st_size > 512:
        return
    async with sem:
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(text, voice=VOICE_EN, rate=rate)
                await comm.save(str(out_path))
                if out_path.exists() and out_path.stat().st_size > 512:
                    return
            except Exception as exc:
                if attempt == 2:
                    raise RuntimeError(f"TTS failed for {out_path.name} ({text!r}): {exc}") from exc
                await asyncio.sleep(0.8 * (attempt + 1))


async def main() -> None:
    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    es_deck = json.loads(ES_DECK_PATH.read_text(encoding="utf-8"))

    # Build lookup of existing real unclipped photos by English word
    photo_by_word: dict[str, str] = {}
    for c in es_deck["cards"]:
        en = c["word_en"].lower().strip()
        photo_by_word[en] = c["photo_img"]
        # Friendly single-word aliases for real photos
        if en == "hand fan":
            photo_by_word["fan"] = c["photo_img"]
        elif en == "pine tree":
            photo_by_word["pine"] = c["photo_img"]
        elif en == "soccer ball":
            photo_by_word["ball"] = c["photo_img"]
        elif en == "ice cream":
            photo_by_word["cone"] = c["photo_img"]
        elif en == "coffee":
            photo_by_word["mug"] = c["photo_img"]

    # Collect unique words & sentences to synthesize
    unique_words: dict[str, str] = {}
    sent_tasks: list[tuple[str, str, Path]] = []

    for h in HANDS_EN:
        h["audio_rime"] = f"/audio/coleccion-mindy/en-phonics/rime-{h['id']}.mp3"
        h["audio_hand"] = f"/audio/coleccion-mindy/en-phonics/hand-{h['id']}.mp3"
        h["audio_sent"] = f"/audio/coleccion-mindy/en-phonics/hsent-{h['id']}.mp3"
        sent_tasks.append((h["sent"], "-6%", AUDIO_OUT / f"hsent-{h['id']}.mp3"))
        for fg in h["fingers"]:
            wl = fg["w"].lower()
            sl = wslug(fg["w"])
            fg["audio"] = f"/audio/coleccion-mindy/en-phonics/word-{sl}.mp3"
            if wl in photo_by_word:
                fg["photo_img"] = photo_by_word[wl]
            unique_words[sl] = fg["w"]

    for idx, c in enumerate(CARDS_EN, 1):
        c["id"] = f"en{idx:03d}"
        wl = c["w"].lower()
        sl = wslug(c["w"])
        c["audio_word"] = f"/audio/coleccion-mindy/en-phonics/word-{sl}.mp3"
        c["audio_sent"] = f"/audio/coleccion-mindy/en-phonics/csent-{c['id']}.mp3"
        if wl in photo_by_word:
            c["photo_img"] = photo_by_word[wl]
        unique_words[sl] = c["w"]
        sent_tasks.append((strip_html(c["s"]), "-6%", AUDIO_OUT / f"csent-{c['id']}.mp3"))

    matched_photos = sum(1 for c in CARDS_EN if "photo_img" in c)
    print(f"Prepared {len(HANDS_EN)} EN Hands + {len(CARDS_EN)} EN Cards ({matched_photos} matched real photos).")

    # Save JSON dataset
    EN_DATA_OUT.write_text(
        json.dumps(
            {
                "version": 1,
                "lang": "en",
                "back_img": "/img/coleccion-mindy/cards/back.webp",
                "hands": HANDS_EN,
                "cards": CARDS_EN,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Phase 1: Pure isolated digraphs / vowel teams via GitHub rhasspy/piper raw IPA
    print("Phase 1: Generating isolated digraphs & vowel teams via GitHub rhasspy/piper IPA...")
    for hid, (ipa, dur) in PIPER_RIME_IPA.items():
        synth_piper_ipa(ipa, dur, AUDIO_OUT / f"rime-{hid}.mp3")

    # Phase 2: All words, rimes, and decodable sentences via en-US-AnaNeural
    tasks: list[tuple[str, str, Path]] = []
    for sl, w in unique_words.items():
        tasks.append((w, "-10%", AUDIO_OUT / f"word-{sl}.mp3"))
    for hid, spoken in RIME_SPEECH_EN.items():
        tasks.append((spoken, "-12%", AUDIO_OUT / f"rime-{hid}.mp3"))
    tasks.extend(sent_tasks)

    sem = asyncio.Semaphore(12)
    print(f"Phase 2: Synthesizing {len(tasks)} native en-US neural clips...")
    await asyncio.gather(*(synth_edge(sem, t, r, p) for t, r, p in tasks))

    # Phase 3: Concatenate 5-word rhyming sequences for all 30 Hands via ffmpeg
    print("Phase 3: Concatenating 30 5-word hand sequences via ffmpeg...")
    for h in HANDS_EN:
        wps = [AUDIO_OUT / f"word-{wslug(fg['w'])}.mp3" for fg in h["fingers"]]
        concat_words_ffmpeg(wps, AUDIO_OUT / f"hand-{h['id']}.mp3")

    print("Done! mindy-phonics-en.json & all en-US Phonics audio ready.")


if __name__ == "__main__":
    asyncio.run(main())
