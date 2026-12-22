#!/usr/bin/env python3
"""
build_mindy_assets.py — Deterministic asset compiler for Colección Mindy (Editorial Kalpagráfica).
Extracts and optimizes all 150 Baraja cards, Patrón Infinito card back, 147 clean object photos,
28 Libro Manos Silábicas spreads (full + front/back fold-over halves), HD 960x960 pack mockup,
wide catalog cover, 5 showcase images, free A4 sample PDFs (ES & EN), and static/data/mindy-deck.json.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas as pdf_canvas

SRC_ROOT = Path("/home/mappo/Documentos/EBOOK/Coleccion Mindy")
REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")

IMG_ROOT = REPO_ROOT / "static" / "img" / "coleccion-mindy"
DATA_OUT = REPO_ROOT / "static" / "data" / "mindy-deck.json"
SAMPLES_DIR = REPO_ROOT / "static" / "samples"

DIR_LLAVERO = SRC_ROOT / "1- Colección Mindy- LLAVERO MANOS SILÁBICAS (Edición Portátil)"
DIR_MURAL_A3 = SRC_ROOT / "2- Colección Mindy - MURALES GIGANTES A3"
DIR_MOSAICO = SRC_ROOT / "3- Colección Mindy - MURALES GIGANTES- Mosaico A4"
DIR_BARAJA = SRC_ROOT / "4- Colección Mindy - BARAJA DE ASOCIACIÓN"
DIR_LIBRO = SRC_ROOT / "5- Colección Mindy - LIBRO MANOS SILÁBICAS"
MANUAL_PDF = SRC_ROOT / "MANUAL - ARQUITECTURA DE MATERIALES DIDÁCTICOS.pdf"

VOWELS = {"A", "E", "I", "O", "U"}

# Exact 15-card pixel coordinates on 3509x2484 Baraja sheets
# Row 0 & Row 1: 6 upright cards each (552x902)
# Row 2: 3 cards rotated 90° CCW (901x552 -> rotate(-90) -> 552x901)
BARAJA_SLOTS = [
    # Row 0 (0..5)
    ((86, 58, 639, 960), 0),
    ((643, 58, 1195, 960), 0),
    ((1200, 58, 1752, 960), 0),
    ((1756, 58, 2309, 960), 0),
    ((2313, 58, 2865, 960), 0),
    ((2870, 58, 3422, 960), 0),
    # Row 1 (6..11)
    ((86, 965, 639, 1867), 0),
    ((643, 965, 1195, 1867), 0),
    ((1200, 965, 1752, 1867), 0),
    ((1756, 965, 2309, 1867), 0),
    ((2313, 965, 2865, 1867), 0),
    ((2870, 965, 3422, 1867), 0),
    # Row 2 (12..14) - rotated 90 deg CCW on sheet -> rotate(-90) to stand upright
    ((86, 1880, 987, 2425), -90),
    ((1328, 1880, 2229, 2425), -90),
    ((2521, 1880, 3422, 2425), -90),
]

# 147 verified vocabulary cards in exact sheet/slot order (pages 1..10, 0..14)
# Format: (letter, word_es, word_en, syllable)
CARDS_CATALOG: list[tuple[str, str, str, str]] = [
    # Page 1
    ("A", "Abanico", "Hand fan", "A"),
    ("A", "Anillo", "Ring", "A"),
    ("A", "Araña", "Spider", "A"),
    ("A", "Árbol", "Tree", "A"),
    ("A", "Abeja", "Bee", "A"),
    ("E", "Espejo", "Mirror", "E"),
    ("E", "Escalera", "Ladder", "E"),
    ("E", "Elefante", "Elephant", "E"),
    ("E", "Edificio", "Building", "E"),
    ("E", "Estrella", "Starfish", "E"),
    ("I", "Isla", "Island", "I"),
    ("I", "Imán", "Magnet", "I"),
    ("I", "Iguana", "Iguana", "I"),
    ("I", "Iglú", "Igloo", "I"),
    ("I", "Iglesia", "Church", "I"),
    # Page 2
    ("O", "Ojo", "Eye", "O"),
    ("O", "Ola", "Wave", "O"),
    ("O", "Oreja", "Ear", "O"),
    ("O", "Oso", "Bear", "O"),
    ("O", "Oveja", "Sheep", "O"),
    ("U", "Ukelele", "Ukulele", "U"),
    ("U", "Uva", "Grapes", "U"),
    ("U", "Uña", "Fingernail", "U"),
    ("U", "Urraca", "Magpie", "U"),
    ("U", "Unicornio", "Unicorn", "U"),
    ("B", "Ballena", "Whale", "Ba"),
    ("B", "Barco", "Ship", "Ba"),
    ("B", "Bebé", "Baby", "Be"),
    ("B", "Bicicleta", "Bicycle", "Bi"),
    ("B", "Botella", "Bottle", "Bo"),
    # Page 3
    ("B", "Búho", "Owl", "Bu"),
    ("C", "Caramelo", "Candy", "Ca"),
    ("C", "Cebolla", "Onion", "Ce"),
    ("C", "Coco", "Coconut", "Co"),
    ("C", "Cisne", "Swan", "Ci"),
    ("C", "Cuerda", "Rope", "Cu"),
    ("D", "Dado", "Die", "Da"),
    ("D", "Delfín", "Dolphin", "De"),
    ("D", "Diamante", "Diamond", "Di"),
    ("D", "Dona", "Donut", "Do"),
    ("D", "Durazno", "Peach", "Du"),
    ("F", "Farol", "Lantern", "Fa"),
    ("F", "Feliz", "Happy", "Fe"),
    ("F", "Fémur", "Femur", "Fe"),
    ("F", "Fideos", "Pasta", "Fi"),
    # Page 4
    ("F", "Fósforo", "Matches", "Fo"),
    ("F", "Foca", "Seal", "Fo"),
    ("F", "Fuego", "Fire", "Fu"),
    ("G", "Gato", "Cat", "Ga"),
    ("G", "Gecko", "Gecko", "Ge"),
    ("G", "Girasol", "Sunflower", "Gi"),
    ("G", "Gorila", "Gorilla", "Go"),
    ("G", "Gusano", "Worm", "Gu"),
    ("H", "Hacha", "Axe", "Ha"),
    ("H", "Helicóptero", "Helicopter", "He"),
    ("H", "Hiena", "Hyena", "Hi"),
    ("H", "Hormiga", "Ant", "Ho"),
    ("H", "Huevo", "Egg", "Hu"),
    ("J", "Jarra", "Pitcher", "Ja"),
    ("J", "Jeringa", "Syringe", "Je"),
    # Page 5
    ("J", "Jirafa", "Giraffe", "Ji"),
    ("J", "Joya", "Jewel", "Jo"),
    ("J", "Jugo", "Juice", "Ju"),
    ("K", "Katana", "Katana", "Ka"),
    ("K", "Kétchup", "Ketchup", "Ke"),
    ("K", "Kiwi", "Kiwi", "Ki"),
    ("K", "Koala", "Koala", "Ko"),
    ("K", "Kung fu", "Kung fu", "Ku"),
    ("L", "Lata", "Tin can", "La"),
    ("L", "Libro", "Book", "Li"),
    ("L", "León", "Lion", "Le"),
    ("L", "Limón", "Lemon", "Li"),
    ("L", "Loro", "Parrot", "Lo"),
    ("L", "Luna", "Moon", "Lu"),
    ("L", "Lupa", "Magnifying glass", "Lu"),
    # Page 6
    ("M", "Manzana", "Apple", "Ma"),
    ("M", "Melón", "Melon", "Me"),
    ("M", "Mesa", "Table", "Me"),
    ("M", "Micrófono", "Microphone", "Mi"),
    ("M", "Miel", "Honey", "Mi"),
    ("M", "Mosquito", "Mosquito", "Mo"),
    ("M", "Muleta", "Crutch", "Mu"),
    ("N", "Naranja", "Orange", "Na"),
    ("N", "Neumático", "Tire", "Ne"),
    ("N", "Nido", "Nest", "Ni"),
    ("N", "Nopal", "Cactus", "No"),
    ("N", "Nuez", "Walnut", "Nu"),
    ("N", "Nutria", "Otter", "Nu"),
    ("Ñ", "Ñandú", "Rhea", "Ña"),
    ("Ñ", "Montaña", "Mountain", "Ña"),
    # Page 7
    ("Ñ", "Muñeca", "Doll", "Ñe"),
    ("Ñ", "Meñique", "Pinky finger", "Ñi"),
    ("Ñ", "Moño", "Bow", "Ño"),
    ("Ñ", "Ñoqui", "Gnocchi", "Ño"),
    ("Ñ", "Ñu", "Wildebeest", "Ñu"),
    ("P", "Pato", "Duck", "Pa"),
    ("P", "Pera", "Pear", "Pe"),
    ("P", "Pino", "Pine tree", "Pi"),
    ("P", "Pomelo", "Grapefruit", "Po"),
    ("P", "Pulpo", "Octopus", "Pu"),
    ("Q", "Quaker", "Oatmeal", "Qua"),
    ("Q", "Queso", "Cheese", "Que"),
    ("Q", "Quetzal", "Quetzal", "Que"),
    ("Q", "Quijada", "Jaw", "Qui"),
    ("Q", "Quinoa", "Quinoa", "Qui"),
    # Page 8
    ("Q", "Quórum", "Quorum", "Quo"),
    ("R", "Ratón", "Mouse", "Ra"),
    ("R", "Reloj", "Watch", "Re"),
    ("R", "Rinoceronte", "Rhinoceros", "Ri"),
    ("R", "Robot", "Robot", "Ro"),
    ("R", "Rueda", "Wheel", "Ru"),
    ("S", "Saxofón", "Saxophone", "Sa"),
    ("S", "Serrucho", "Handsaw", "Se"),
    ("S", "Silbato", "Whistle", "Si"),
    ("S", "Sol", "Sun", "So"),
    ("S", "Submarino", "Submarine", "Su"),
    ("T", "Tambor", "Drum", "Ta"),
    ("T", "Televisor", "Television", "Te"),
    ("T", "Tiburón", "Shark", "Ti"),
    ("T", "Tortuga", "Turtle", "To"),
    # Page 9
    ("T", "Tuerca", "Hex nut", "Tu"),
    ("V", "Vaso", "Glass", "Va"),
    ("V", "Venado", "Deer", "Ve"),
    ("V", "Víbora", "Viper", "Vi"),
    ("V", "Volcán", "Volcano", "Vo"),
    ("V", "Vuelo", "Flight", "Vu"),
    ("W", "Wafle", "Waffle", "Wa"),
    ("W", "Webcam", "Webcam", "We"),
    ("W", "Windsurf", "Windsurfing", "Wi"),
    ("W", "Wok", "Wok", "Wo"),
    ("W", "Wushu", "Wushu", "Wu"),
    ("X", "Hexágono", "Hexagon", "Xa"),
    ("X", "Xerocopia", "Photocopier", "Xe"),
    ("X", "Xilofón", "Xylophone", "Xi"),
    ("X", "Xoconostle", "Prickly pear", "Xo"),
    # Page 10 (0..11)
    ("X", "Xuncos", "Reeds", "Xu"),
    ("Y", "Yacaré", "Caiman", "Ya"),
    ("Y", "Yema", "Egg yolk", "Ye"),
    ("Y", "Yerba", "Yerba mate", "Ye"),
    ("Y", "Yisca", "Woven bag", "Yi"),
    ("Y", "Yoyó", "Yo-yo", "Yo"),
    ("Y", "Yunque", "Anvil", "Yu"),
    ("Z", "Zanahoria", "Carrot", "Za"),
    ("Z", "Zepelín", "Zeppelin", "Ze"),
    ("Z", "Zigzag", "Zigzag", "Zi"),
    ("Z", "Zorro", "Fox", "Zo"),
    ("Z", "Zueco", "Clog", "Zu"),
]

# Spanish alphabet in exact order of 5- LIBRO MANOS SILÁBICAS (pages 2..28)
ALPHABET_ORDER = [
    ("A", "a", "a", ["A", "A", "A", "A", "A"], "a"),
    ("B", "b", "b", ["Ba", "Be", "Bi", "Bo", "Bu"], "b"),
    ("C", "c", "c", ["Ca", "Ce", "Ci", "Co", "Cu"], "c"),
    ("D", "d", "d", ["Da", "De", "Di", "Do", "Du"], "d"),
    ("E", "e", "e", ["E", "E", "E", "E", "E"], "e"),
    ("F", "f", "f", ["Fa", "Fe", "Fi", "Fo", "Fu"], "f"),
    ("G", "g", "g", ["Ga", "Ge", "Gi", "Go", "Gu"], "g"),
    ("H", "h", "h", ["Ha", "He", "Hi", "Ho", "Hu"], "h"),
    ("I", "i", "i", ["I", "I", "I", "I", "I"], "i"),
    ("J", "j", "j", ["Ja", "Je", "Ji", "Jo", "Ju"], "j"),
    ("K", "k", "k", ["Ka", "Ke", "Ki", "Ko", "Ku"], "k"),
    ("L", "l", "l", ["La", "Le", "Li", "Lo", "Lu"], "l"),
    ("M", "m", "m", ["Ma", "Me", "Mi", "Mo", "Mu"], "m"),
    ("N", "n", "n", ["Na", "Ne", "Ni", "No", "Nu"], "n"),
    ("Ñ", "ñ", "enie", ["Ña", "Ñe", "Ñi", "Ño", "Ñu"], "enie"),
    ("O", "o", "o", ["O", "O", "O", "O", "O"], "o"),
    ("P", "p", "p", ["Pa", "Pe", "Pi", "Po", "Pu"], "p"),
    ("Q", "q", "q", ["Qua", "Que", "Qui"], "q"),
    ("R", "r", "r", ["Ra", "Re", "Ri", "Ro", "Ru"], "r"),
    ("S", "s", "s", ["Sa", "Se", "Si", "So", "Su"], "s"),
    ("T", "t", "t", ["Ta", "Te", "Ti", "To", "Tu"], "t"),
    ("U", "u", "u", ["U", "U", "U", "U", "U"], "u"),
    ("V", "v", "v", ["Va", "Ve", "Vi", "Vo", "Vu"], "v"),
    ("W", "w", "w", ["Wa", "We", "Wi", "Wo", "Wu"], "w"),
    ("X", "x", "x", ["Xa", "Xe", "Xi", "Xo", "Xu"], "x"),
    ("Y", "y", "y", ["Ya", "Ye", "Yi", "Yo", "Yu"], "y"),
    ("Z", "z", "z", ["Za", "Ze", "Zi", "Zo", "Zu"], "z"),
]


def ensure_dirs() -> None:
    for d in [
        IMG_ROOT / "shared",
        IMG_ROOT / "es",
        IMG_ROOT / "en",
        IMG_ROOT / "cards",
        IMG_ROOT / "photos",
        IMG_ROOT / "hands",
        DATA_OUT.parent,
        SAMPLES_DIR,
    ]:
        d.mkdir(parents=True, exist_ok=True)


def add_rounded_corners(im: Image.Image, radius: int) -> Image.Image:
    im = im.convert("RGBA")
    mask = Image.new("L", im.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([(0, 0), (im.size[0] - 1, im.size[1] - 1)], radius=radius, fill=255)
    im.putalpha(mask)
    return im


def paste_card_with_shadow(
    canvas: Image.Image,
    card: Image.Image,
    pos: tuple[int, int],
    angle: float = 0.0,
    shadow_alpha: int = 95,
    blur: int = 16,
    offset: tuple[int, int] = (8, 14),
) -> None:
    c = card.convert("RGBA")
    if angle != 0.0:
        c = c.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    # Shadow layer
    pad = blur * 3
    sh = Image.new("RGBA", (c.width + pad * 2, c.height + pad * 2), (0, 0, 0, 0))
    alpha = c.split()[3]
    shadow_fill = Image.new("RGBA", c.size, (18, 28, 36, shadow_alpha))
    sh.paste(shadow_fill, (pad, pad), alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh, (pos[0] - pad + offset[0], pos[1] - pad + offset[1]))
    canvas.alpha_composite(c, pos)


def extract_clean_photo_from_a3(poster_path: Path) -> Image.Image:
    """Extracts 100% unclipped real-object photo from a 3508x4961 A3 poster on pure white."""
    import numpy as np

    im = Image.open(poster_path).convert("RGB")
    # Downscale 4x first for fast, accurate mask detection (~877x1240)
    w0, h0 = im.size
    small = im.resize((w0 // 4, h0 // 4), Image.Resampling.LANCZOS)
    arr = np.array(small)
    sh, sw, _ = arr.shape

    # Inside the outer decorative frame border (~4.5% inset) and above bottom word band (~65.5%)
    x_min, x_max = int(sw * 0.055), int(sw * 0.945)
    y_min, y_max = int(sh * 0.045), int(sh * 0.658)
    region = arr[y_min:y_max, x_min:x_max].copy()
    rh, rw, _ = region.shape

    # Remove pure saturated red (#FF0000) or pure saturated blue (#0000FF) top header letters
    # ONLY in the top 22% header zone (so red/blue parts of objects in the center stay 100% intact!)
    top_h = int(rh * 0.34)
    top_slice = region[:top_h, :, :]
    r = top_slice[:, :, 0].astype(np.int16)
    g = top_slice[:, :, 1].astype(np.int16)
    b = top_slice[:, :, 2].astype(np.int16)
    pure_red = (r > 180) & (g < 55) & (b < 55)
    pure_blue = (b > 180) & (r < 55) & (g < 55)
    letter_ink = pure_red | pure_blue

    # Dilate letter_ink by 3px in top zone to wipe anti-aliased red/blue letter fringes
    dil = letter_ink.copy()
    for dy in (-3, -2, -1, 0, 1, 2, 3):
        for dx in (-3, -2, -1, 0, 1, 2, 3):
            ys = slice(max(0, dy), top_h + min(0, dy))
            xs = slice(max(0, dx), rw + min(0, dx))
            yd = slice(max(0, -dy), top_h + min(0, -dy))
            xd = slice(max(0, -dx), rw + min(0, -dx))
            dil[yd, xd] |= letter_ink[ys, xs]

    # Mask out top-left & top-right letter ink (keep center band safe if object is pure red/blue)
    top_slice[dil] = [255, 255, 255]
    region[:top_h, :, :] = top_slice

    # Also wipe cursive descender tips (j, g, p, q, y) in outer left/right columns down to 46%
    desc_h = int(rh * 0.46)
    for col_slice in (slice(0, int(rw * 0.34)), slice(int(rw * 0.58), rw)):
        sub = region[top_h:desc_h, col_slice, :]
        sr = sub[:, :, 0].astype(np.int16)
        sg = sub[:, :, 1].astype(np.int16)
        sb = sub[:, :, 2].astype(np.int16)
        sub_ink = ((sr > 180) & (sg < 55) & (sb < 55)) | ((sb > 180) & (sr < 55) & (sg < 55))
        if sub_ink.any():
            sh2, sw2 = sub_ink.shape
            sdil = sub_ink.copy()
            for dy in (-3, -2, -1, 0, 1, 2, 3):
                for dx in (-3, -2, -1, 0, 1, 2, 3):
                    ys2 = slice(max(0, dy), sh2 + min(0, dy))
                    xs2 = slice(max(0, dx), sw2 + min(0, dx))
                    yd2 = slice(max(0, -dy), sh2 + min(0, -dy))
                    xd2 = slice(max(0, -dx), sw2 + min(0, -dx))
                    sdil[yd2, xd2] |= sub_ink[ys2, xs2]
            sub[sdil] = [255, 255, 255]
            region[top_h:desc_h, col_slice, :] = sub

    # Tight non-white bounding box of the isolated object photograph
    nonwhite = region.min(axis=2) < 244
    ys = np.where(nonwhite.any(axis=1))[0]
    xs = np.where(nonwhite.any(axis=0))[0]
    if len(ys) > 10 and len(xs) > 10:
        pad = 6
        cy0 = max(0, int(ys[0]) - pad)
        cy1 = min(rh, int(ys[-1]) + pad + 1)
        cx0 = max(0, int(xs[0]) - pad)
        cx1 = min(rw, int(xs[-1]) + pad + 1)
        obj_crop = Image.fromarray(region[cy0:cy1, cx0:cx1])
    else:
        obj_crop = Image.fromarray(region)

    # Fit cleanly into 320x280 pure-white canvas with generous padding so nothing ever clips!
    obj_crop.thumbnail((292, 254), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (320, 280), (255, 255, 255))
    canvas.paste(obj_crop, ((320 - obj_crop.width) // 2, (280 - obj_crop.height) // 2))
    return canvas


def build_cards_and_photos() -> list[dict]:
    assert len(CARDS_CATALOG) == 147
    cards_out: list[dict] = []

    # 1) Crop Patrón Infinito card back from page 11
    back_sheet = Image.open(DIR_BARAJA / "4- Colección Mindy - BARAJA DE ASOCIACIÓN_page_11.png").convert("RGB")
    bw, bh = back_sheet.size
    # Take centered patch matching card aspect ratio (552/902 = 0.612) across rich red->violet->blue diagonal
    patch_h = int(bh * 0.86)
    patch_w = int(patch_h * (552 / 902))
    bx0 = (bw - patch_w) // 2
    by0 = (bh - patch_h) // 2
    back_crop = back_sheet.crop((bx0, by0, bx0 + patch_w, by0 + patch_h)).resize((320, 522), Image.Resampling.LANCZOS)
    # Add clean white border frame matching the front cards
    framed_back = Image.new("RGB", (320, 522), (255, 255, 255))
    inner = back_crop.resize((298, 500), Image.Resampling.LANCZOS)
    framed_back.paste(inner, (11, 11))
    framed_back = add_rounded_corners(framed_back, 18)
    framed_back.save(IMG_ROOT / "cards" / "back.webp", "WEBP", quality=86, method=6)

    # 2) Crop all 150 cards across pages 1..10
    idx = 0
    for page_num in range(1, 11):
        sheet_path = DIR_BARAJA / f"4- Colección Mindy - BARAJA DE ASOCIACIÓN_page_{page_num}.png"
        sheet = Image.open(sheet_path).convert("RGB")
        for slot_i, (box, rot) in enumerate(BARAJA_SLOTS):
            crop = sheet.crop(box)
            if rot != 0:
                crop = crop.rotate(rot, expand=True)
            # Trim 2px outer light grey cut guideline so card looks crisp in UI
            cw, ch = crop.size
            clean = crop.crop((4, 4, cw - 4, ch - 4))
            card_resized = clean.resize((320, 522), Image.Resampling.LANCZOS)

            if idx < 147:
                letter, word_es, word_en, syllable = CARDS_CATALOG[idx]
                card_id = f"c{idx+1:03d}"
                card_file = IMG_ROOT / "cards" / f"{card_id}.webp"
                card_resized.save(card_file, "WEBP", quality=82, method=5)

                # Extract 100% unclipped isolated real-object photo from the 3508x4961 A3 poster!
                poster_path = DIR_MURAL_A3 / f"2- Colección Mindy - MURALES GIGANTES A3_page_{idx + 1}.png"
                if poster_path.exists():
                    photo_bg = extract_clean_photo_from_a3(poster_path)
                else:
                    py0 = int(clean.height * 0.278)
                    py1 = int(clean.height * 0.625)
                    px0 = int(clean.width * 0.085)
                    px1 = int(clean.width * 0.915)
                    photo = clean.crop((px0, py0, px1, py1))
                    photo.thumbnail((292, 254), Image.Resampling.LANCZOS)
                    photo_bg = Image.new("RGB", (320, 280), (255, 255, 255))
                    photo_bg.paste(photo, ((320 - photo.width) // 2, (280 - photo.height) // 2))
                photo_bg.save(IMG_ROOT / "photos" / f"{card_id}.webp", "WEBP", quality=85, method=5)

                cards_out.append({
                    "id": card_id,
                    "num": idx + 1,
                    "letter": letter,
                    "is_vowel": letter in VOWELS,
                    "syllable": syllable,
                    "word_es": word_es,
                    "word_en": word_en,
                    "card_img": f"/img/coleccion-mindy/cards/{card_id}.webp",
                    "photo_img": f"/img/coleccion-mindy/photos/{card_id}.webp",
                    "audio_es": f"/audio/coleccion-mindy/es/{card_id}.mp3",
                    "audio_en": f"/audio/coleccion-mindy/en/{card_id}.mp3",
                })
            else:
                # 147 -> Cover, 148 -> Red Joker, 149 -> Blue Joker
                special_name = ["card-cover", "joker-red", "joker-blue"][idx - 147]
                card_resized.save(IMG_ROOT / "cards" / f"{special_name}.webp", "WEBP", quality=86, method=6)
            idx += 1

    print(f"Cropped {len(cards_out)} vocabulary cards + 3 special cards + back.webp")
    return cards_out


def build_hands() -> list[dict]:
    def load_hand_src(page_num: int) -> Image.Image:
        webp_src = DIR_LIBRO / f"5- Colección Mindy - LIBRO MANOS SILÁBICAS_page_{page_num}.webp"
        if webp_src.exists():
            return Image.open(webp_src).convert("RGBA")
        png_src = DIR_LIBRO / f"5- Colección Mindy - LIBRO MANOS SILÁBICAS_page_{page_num}.png"
        return Image.open(png_src).convert("RGBA")

    # Cover spread (transparent RGBA WebP)
    cover = load_hand_src(1)
    cover.thumbnail((1160, 640), Image.Resampling.LANCZOS)
    cover.save(IMG_ROOT / "hands" / "h00-cover.webp", "WEBP", quality=86, method=6)

    hands_out: list[dict] = []
    for i, (upper, lower, slug, syllables, audio_slug) in enumerate(ALPHABET_ORDER):
        page_num = i + 2  # pages 2..28
        im = load_hand_src(page_num)
        w, h = im.size
        mid = w // 2

        # Clean full double-hand spread (remove tiny 12px center dotted cut guide if present, preserve RGBA alpha)
        spread_clean = im.copy()
        px = spread_clean.load()
        for x in range(max(0, mid - 6), min(w, mid + 6)):
            for y in range(h):
                r, g, b, a = px[x, y]
                # Only clear isolated dotted guide pixels near top/bottom outside the wrist band
                if y < int(h * 0.34) or y > int(h * 0.78):
                    px[x, y] = (0, 0, 0, 0)
        bbox = spread_clean.getbbox()
        if bbox:
            spread_clean = spread_clean.crop(bbox)
        spread_clean.thumbnail((1160, 620), Image.Resampling.LANCZOS)
        spread_clean.save(IMG_ROOT / "hands" / f"h-{slug}-spread.webp", "WEBP", quality=86, method=5)

        # Left half = Cursiva + real fingertip photos (Back of Fold-Over validation)
        left = im.crop((0, 0, mid - 6, h))
        lb = left.getbbox()
        if lb:
            left = left.crop(lb)
        left.thumbnail((680, 680), Image.Resampling.LANCZOS)
        left.save(IMG_ROOT / "hands" / f"h-{slug}-photos.webp", "WEBP", quality=86, method=5)

        # Right half = Imprenta + Syllables (Front of Fold-Over reading side)
        right = im.crop((mid + 6, 0, w, h))
        rb = right.getbbox()
        if rb:
            right = right.crop(rb)
        right.thumbnail((680, 680), Image.Resampling.LANCZOS)
        right.save(IMG_ROOT / "hands" / f"h-{slug}-syllables.webp", "WEBP", quality=86, method=5)

        hands_out.append({
            "letter": upper,
            "lower": lower,
            "slug": slug,
            "is_vowel": upper in VOWELS,
            "syllables": syllables,
            "spread_img": f"/img/coleccion-mindy/hands/h-{slug}-spread.webp",
            "front_img": f"/img/coleccion-mindy/hands/h-{slug}-syllables.webp",
            "back_img": f"/img/coleccion-mindy/hands/h-{slug}-photos.webp",
            "audio_es": f"/audio/coleccion-mindy/es/letter-{audio_slug}.mp3",
            "audio_en": f"/audio/coleccion-mindy/en/letter-{audio_slug}.mp3",
        })

    print(f"Built {len(hands_out)} transparent RGBA Manos Silábicas sets (spread + front + back)")
    return hands_out


def build_shared_brand_and_showcases() -> None:
    # Copy Logo_mindy.svg and convert Mascota transparent WebP
    shutil.copy2(SRC_ROOT / "Logo_mindy.svg", IMG_ROOT / "shared" / "logo-mindy.svg")
    mascota = Image.open(SRC_ROOT / "mascota.png").convert("RGBA")
    # Tight trim transparent margins
    bbox = mascota.getbbox()
    if bbox:
        mascota = mascota.crop(bbox)
    m_web = mascota.copy()
    m_web.thumbnail((540, 620), Image.Resampling.LANCZOS)
    m_web.save(IMG_ROOT / "shared" / "mascota.webp", "WEBP", quality=88, method=6)

    # Render Manual PDF pages 1, 2, 3 via pdftoppm for crisp showcase
    with tempfile.TemporaryDirectory() as tmpd:
        subprocess.run(
            ["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "3", str(MANUAL_PDF), f"{tmpd}/man"],
            check=True,
        )
        man_pages = sorted(Path(tmpd).glob("man-*.png"))
        man_p1 = Image.open(man_pages[0]).convert("RGB")
        man_p2 = Image.open(man_pages[1]).convert("RGB")
        man_p3 = Image.open(man_pages[2]).convert("RGB")

        # Showcase 5: Manual spread (960x680 warm cream editorial showcase)
        s5 = Image.new("RGBA", (960, 680), (247, 244, 238, 255))
        p1_r = add_rounded_corners(man_p1.resize((350, 495), Image.Resampling.LANCZOS), 14)
        p2_r = add_rounded_corners(man_p2.resize((350, 495), Image.Resampling.LANCZOS), 14)
        p3_r = add_rounded_corners(man_p3.resize((320, 452), Image.Resampling.LANCZOS), 14)
        paste_card_with_shadow(s5, p3_r, (590, 128), angle=6)
        paste_card_with_shadow(s5, p2_r, (318, 92), angle=2)
        paste_card_with_shadow(s5, p1_r, (52, 86), angle=-4)
        s5.convert("RGB").save(IMG_ROOT / "shared" / "sample-05-manual.webp", "WEBP", quality=86, method=6)

        # Keep p1 for pack mockup
        man_cover_small = add_rounded_corners(man_p1.resize((255, 360), Image.Resampling.LANCZOS), 12)

    # Showcase 1: Llavero Fold-Over (real sheet page 2: Bb & Cc)
    llav = Image.open(DIR_LLAVERO / "1- Colección Mindy- LLAVERO MANOS SILÁBICAS (Edición Portátil)_page_2.png").convert("RGB")
    llav = llav.rotate(90, expand=True)
    llav.thumbnail((960, 680), Image.Resampling.LANCZOS)
    s1 = Image.new("RGB", (960, 680), (255, 255, 255))
    s1.paste(llav, ((960 - llav.width) // 2, (680 - llav.height) // 2))
    s1.save(IMG_ROOT / "shared" / "sample-01-llavero.webp", "WEBP", quality=86, method=6)

    # Showcase 2: Libro Manos Silábicas spread Bb (real sheet page 3)
    lib_b = Image.open(DIR_LIBRO / "5- Colección Mindy - LIBRO MANOS SILÁBICAS_page_3.png").convert("RGB")
    lib_b.thumbnail((960, 680), Image.Resampling.LANCZOS)
    s2 = Image.new("RGB", (960, 680), (255, 255, 255))
    s2.paste(lib_b, ((960 - lib_b.width) // 2, (680 - lib_b.height) // 2))
    s2.save(IMG_ROOT / "shared" / "sample-02-libro.webp", "WEBP", quality=86, method=6)

    # Showcase 3: Mural Gigante A3 + Mosaico A4 1 cm overlap visual
    mural_a = Image.open(DIR_MURAL_A3 / "2- Colección Mindy - MURALES GIGANTES A3_page_1.png").convert("RGB")
    mos_top = Image.open(DIR_MOSAICO / "3- Colección Mindy - MURALES GIGANTES- Mosaico A4_page_1.png").convert("RGB")
    mos_bot = Image.open(DIR_MOSAICO / "3- Colección Mindy - MURALES GIGANTES- Mosaico A4_page_2.png").convert("RGB")
    s3 = Image.new("RGBA", (960, 680), (247, 244, 238, 255))
    m_full = add_rounded_corners(mural_a.resize((390, 552), Image.Resampling.LANCZOS), 14)
    paste_card_with_shadow(s3, m_full, (58, 64), angle=-1.5)
    mt = add_rounded_corners(mos_top.resize((360, 255), Image.Resampling.LANCZOS), 10)
    mb = add_rounded_corners(mos_bot.resize((360, 255), Image.Resampling.LANCZOS), 10)
    paste_card_with_shadow(s3, mt, (526, 74), angle=2)
    paste_card_with_shadow(s3, mb, (534, 360), angle=-1.5)
    # Subtle dashed line indicating 1 cm join
    d3 = ImageDraw.Draw(s3)
    for x in range(525, 895, 16):
        d3.line([(x, 344), (x + 8, 344)], fill=(196, 82, 34, 210), width=3)
    s3.convert("RGB").save(IMG_ROOT / "shared" / "sample-03-mural-mosaico.webp", "WEBP", quality=86, method=6)

    # Showcase 4: Baraja de Asociación + Patrón Infinito + Comodines Mindy
    s4 = Image.new("RGBA", (960, 680), (247, 244, 238, 255))
    c_back = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "back.webp").resize((245, 400), Image.Resampling.LANCZOS), 16)
    c_joker = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "joker-blue.webp").resize((245, 400), Image.Resampling.LANCZOS), 16)
    c_aba = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "c001.webp").resize((255, 416), Image.Resampling.LANCZOS), 16)
    c_ele = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "c008.webp").resize((255, 416), Image.Resampling.LANCZOS), 16)
    c_zor = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "c146.webp").resize((255, 416), Image.Resampling.LANCZOS), 16)
    paste_card_with_shadow(s4, c_back, (58, 150), angle=-12)
    paste_card_with_shadow(s4, c_joker, (635, 148), angle=12)
    paste_card_with_shadow(s4, c_ele, (220, 128), angle=-5)
    paste_card_with_shadow(s4, c_zor, (478, 126), angle=6)
    paste_card_with_shadow(s4, c_aba, (352, 108), angle=0)
    s4.convert("RGB").save(IMG_ROOT / "shared" / "sample-04-baraja.webp", "WEBP", quality=86, method=6)

    # HD Pack Mockup (960x960) — Composed 5-in-1 Editorial Pack!
    pack = Image.new("RGBA", (960, 960), (250, 247, 241, 255))
    # Subtle soft radial warmth in center
    glow = Image.new("RGBA", (960, 960), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.ellipse([(110, 110), (850, 850)], fill=(232, 220, 200, 115))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    pack.alpha_composite(glow)

    # 1. Back-left: Mural Gigante A3
    pm_mural = add_rounded_corners(mural_a.resize((350, 495), Image.Resampling.LANCZOS), 16)
    paste_card_with_shadow(pack, pm_mural, (56, 70), angle=-7)

    # 2. Back-right: Manual 25p
    paste_card_with_shadow(pack, man_cover_small, (615, 76), angle=8)

    # 3. Center hero: Libro Manos Silábicas open spread Bb
    pm_libro = add_rounded_corners(lib_b.resize((570, 403), Image.Resampling.LANCZOS), 18)
    paste_card_with_shadow(pack, pm_libro, (195, 295), angle=-1.5)

    # 4. Bottom-left fanned Baraja cards (Patrón Infinito + Abanico + Zorro)
    pc_back = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "back.webp").resize((175, 286), Image.Resampling.LANCZOS), 14)
    pc_a = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "c001.webp").resize((175, 286), Image.Resampling.LANCZOS), 14)
    pc_z = add_rounded_corners(Image.open(IMG_ROOT / "cards" / "c146.webp").resize((175, 286), Image.Resampling.LANCZOS), 14)
    paste_card_with_shadow(pack, pc_back, (48, 565), angle=-16)
    paste_card_with_shadow(pack, pc_a, (162, 580), angle=-5)
    paste_card_with_shadow(pack, pc_z, (272, 602), angle=7)

    # 5. Bottom-right: Mascota Mindy smiling proudly!
    m_pack = mascota.copy()
    m_pack.thumbnail((310, 360), Image.Resampling.LANCZOS)
    paste_card_with_shadow(pack, m_pack, (620, 560), angle=0, shadow_alpha=75, blur=18, offset=(6, 12))

    # Save ES and EN pack mockups (same crisp visual pack)
    pack.convert("RGB").save(IMG_ROOT / "es" / "pack-mockup.webp", "WEBP", quality=88, method=6)
    pack.convert("RGB").save(IMG_ROOT / "en" / "pack-mockup.webp", "WEBP", quality=88, method=6)

    # Wide Catalog Cover (960x540) for Drawer & Catalog Card
    cov = Image.new("RGBA", (960, 540), (244, 241, 234, 255))
    glow2 = Image.new("RGBA", (960, 540), (0, 0, 0, 0))
    ImageDraw.Draw(glow2).ellipse([(140, 20), (820, 520)], fill=(214, 230, 248, 120))
    glow2 = glow2.filter(ImageFilter.GaussianBlur(55))
    cov.alpha_composite(glow2)
    cov_libro = add_rounded_corners(lib_b.resize((490, 346), Image.Resampling.LANCZOS), 16)
    paste_card_with_shadow(cov, cov_libro, (42, 96), angle=-2.5)
    paste_card_with_shadow(cov, pc_back.resize((138, 225), Image.Resampling.LANCZOS), (495, 225), angle=-10)
    paste_card_with_shadow(cov, pc_a.resize((138, 225), Image.Resampling.LANCZOS), (570, 235), angle=4)
    m_cov = mascota.copy()
    m_cov.thumbnail((250, 320), Image.Resampling.LANCZOS)
    paste_card_with_shadow(cov, m_cov, (695, 118), angle=0, shadow_alpha=70, blur=14, offset=(5, 10))
    cov.convert("RGB").save(IMG_ROOT / "shared" / "cover.webp", "WEBP", quality=88, method=6)
    print("Built all 5 showcases, HD pack-mockup.webp (ES/EN), and cover.webp")


def build_sample_pdfs() -> None:
    """Builds downloadable A4 free sample PDFs (ES & EN) directly from 300 DPI Mindy PNGs."""
    w_a4, h_a4 = A4
    w_land, h_land = landscape(A4)

    img_llav_a = DIR_LLAVERO / "1- Colección Mindy- LLAVERO MANOS SILÁBICAS (Edición Portátil)_page_1.png"
    img_lib_a = DIR_LIBRO / "5- Colección Mindy - LIBRO MANOS SILÁBICAS_page_2.png"
    img_bar_1 = DIR_BARAJA / "4- Colección Mindy - BARAJA DE ASOCIACIÓN_page_1.png"
    img_bar_back = DIR_BARAJA / "4- Colección Mindy - BARAJA DE ASOCIACIÓN_page_11.png"
    img_mural_a = DIR_MURAL_A3 / "2- Colección Mindy - MURALES GIGANTES A3_page_1.png"

    with tempfile.TemporaryDirectory() as tmpd:
        # Downscale source images to clean 150 DPI JPEGs so PDF stays crisp (~2.2 MB) and fast to download
        def prep_jpg(src: Path, name: str, max_px: int = 1650) -> str:
            im = Image.open(src).convert("RGB")
            im.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
            out = str(Path(tmpd) / f"{name}.jpg")
            im.save(out, "JPEG", quality=86, optimize=True)
            return out

        j_llav = prep_jpg(img_llav_a, "llav")
        j_lib = prep_jpg(img_lib_a, "lib")
        j_bar = prep_jpg(img_bar_1, "bar")
        j_back = prep_jpg(img_bar_back, "back")
        j_mural = prep_jpg(img_mural_a, "mural")

        for lang_code, filename, copy in [
            (
                "es",
                "muestra-coleccion-mindy-es.pdf",
                {
                    "tag": "MUESTRA GRATUITA A4 · PEPAGOLD EBOOKS · SELLO EDITORIAL KALPAGRÁFICA",
                    "title": "Colección Mindy — Método de Lectura Táctil",
                    "sub": "Prueba «Cero Errores» en casa: Letra A (Llavero Fold-Over, Libro, 15 Fichas + Patrón Infinito y Mural)",
                    "bullets": [
                        "1. Imprime en Escala 100 % (sin ajustar a márgenes) en papel fotográfico u opalina mate de 170–230 g.",
                        "2. Hoja 2: Portada + Letra A del Llavero Manos Silábicas (pliega por la línea central Fold-Over).",
                        "3. Hoja 3: Pliego abierto del Libro Manos Silábicas (Cursiva con fotos + Imprenta).",
                        "4. Hojas 4 y 5: Plancha de 15 cartas (Vocales A, E, I) + reverso de «Patrón Infinito» para impresión doble faz.",
                        "5. Hoja 6: Mural de la letra Aa (Abanico) en código Montessori (vocales azules, consonantes rojas).",
                    ],
                    "footer": "Ecosistema completo 5 en 1 (147 láminas, 28 manos llavero, 28 pliegos libro, 147 fichas y manual de 25 p.): https://pepagold.blog/montessori/coleccion-mindy/",
                },
            ),
            (
                "en",
                "muestra-coleccion-mindy-en.pdf",
                {
                    "tag": "FREE A4 PRINTABLE SAMPLE · PEPAGOLD EBOOKS · EDITORIAL KALPAGRÁFICA",
                    "title": "Mindy Collection — Spanish Montessori Tactile Reading",
                    "sub": "Zero-Error Home Print Test: Letter A (Fold-Over Keychain, Book Spread, 15 Flashcards + Infinite Pattern Back & Poster)",
                    "bullets": [
                        "1. Print at 100% Scale (never Fit to Page) on 170–230 gsm matte photo paper or heavy cardstock.",
                        "2. Page 2: Cover + Letter A Syllabic Hands Keychain (fold along the center Fold-Over line).",
                        "3. Page 3: Open Book Spread of Syllabic Hands (Spanish cursive with real photos + print).",
                        "4. Pages 4 & 5: 15 Spanish Vowel Flashcards (A, E, I) + full-bleed Infinite Pattern card back for duplex printing.",
                        "5. Page 6: Letter Aa Wall Poster (Abanico) using Montessori color coding (blue vowels, red consonants).",
                    ],
                    "footer": "Complete 5-in-1 Spanish Montessori Ecosystem (147 posters, 28 keychain hands, 28 book spreads, 147 flashcards & 25-p. manual): https://pepagold.blog/en/montessori/coleccion-mindy/",
                },
            ),
        ]:
            out_pdf = SAMPLES_DIR / filename
            c = pdf_canvas.Canvas(str(out_pdf), pagesize=A4)
            c.setTitle(copy["title"])
            c.setAuthor("Editorial Kalpagráfica — PepaGold Ebooks")

            # Page 1: Editorial Instructions Cover
            c.setFillColorRGB(0.98, 0.97, 0.95)
            c.rect(0, 0, w_a4, h_a4, fill=1, stroke=0)
            c.setFillColorRGB(0.08, 0.21, 0.29)
            c.setFont("Helvetica-Bold", 9.5)
            c.drawString(48, h_a4 - 64, copy["tag"])
            c.setFont("Helvetica-Bold", 22)
            c.drawString(48, h_a4 - 102, copy["title"])
            c.setFillColorRGB(0.66, 0.26, 0.09)
            c.setFont("Helvetica", 11.5)
            c.drawString(48, h_a4 - 126, copy["sub"][:92])
            if len(copy["sub"]) > 92:
                c.drawString(48, h_a4 - 142, copy["sub"][92:])

            # Pack preview image centered
            pack_jpg = prep_jpg(IMG_ROOT / lang_code / "pack-mockup.webp", f"pack_{lang_code}", 960)
            c.drawImage(pack_jpg, (w_a4 - 300) / 2, h_a4 - 470, width=300, height=300, preserveAspectRatio=True)

            # Bullets
            c.setFillColorRGB(0.11, 0.16, 0.20)
            y = h_a4 - 510
            c.setFont("Helvetica", 10.5)
            for b in copy["bullets"]:
                c.drawString(48, y, b)
                y -= 24

            c.setFillColorRGB(0.08, 0.21, 0.29)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(48, 46, copy["footer"])
            c.showPage()

            # Page 2: Llavero A4 Portrait
            c.setPageSize(A4)
            c.drawImage(j_llav, 0, 0, width=w_a4, height=h_a4, preserveAspectRatio=True, anchor="c")
            c.showPage()

            # Page 3: Libro Manos Silábicas A4 Landscape
            c.setPageSize(landscape(A4))
            c.drawImage(j_lib, 0, 0, width=w_land, height=h_land, preserveAspectRatio=True, anchor="c")
            c.showPage()

            # Page 4: Baraja Plancha 1 A4 Landscape
            c.setPageSize(landscape(A4))
            c.drawImage(j_bar, 0, 0, width=w_land, height=h_land, preserveAspectRatio=True, anchor="c")
            c.showPage()

            # Page 5: Patrón Infinito Back A4 Landscape
            c.setPageSize(landscape(A4))
            c.drawImage(j_back, 0, 0, width=w_land, height=h_land, preserveAspectRatio=True, anchor="c")
            c.showPage()

            # Page 6: Mural Aa A4 Portrait
            c.setPageSize(A4)
            c.drawImage(j_mural, 0, 0, width=w_a4, height=h_a4, preserveAspectRatio=True, anchor="c")
            c.showPage()

            c.save()
            print(f"Generated {out_pdf.name} ({out_pdf.stat().st_size // 1024} KB)")


def main() -> None:
    ensure_dirs()
    cards = build_cards_and_photos()
    hands = build_hands()
    build_shared_brand_and_showcases()
    build_sample_pdfs()

    deck = {
        "version": 1,
        "back_img": "/img/coleccion-mindy/cards/back.webp",
        "joker_red_img": "/img/coleccion-mindy/cards/joker-red.webp",
        "joker_blue_img": "/img/coleccion-mindy/cards/joker-blue.webp",
        "cover_card_img": "/img/coleccion-mindy/cards/card-cover.webp",
        "mascota_img": "/img/coleccion-mindy/shared/mascota.webp",
        "logo_svg": "/img/coleccion-mindy/shared/logo-mindy.svg",
        "hands": hands,
        "cards": cards,
    }
    DATA_OUT.write_text(json.dumps(deck, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {DATA_OUT} ({DATA_OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
