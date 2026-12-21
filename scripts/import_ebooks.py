#!/usr/bin/env python3
"""
Deterministic importer for PepaGold (pepagold.blog) — Editorial Kalpagráfica.
Extracts:
  - Cover, back cover, character portraits, and 5 illustrated scenes per story (WebP).
  - Real 1:1 Hero Pack Mockups for all 4 editions (ES/EN of both books).
  - Optimal 4 auto-trimmed high-clarity PDF sample pages per edition (Story+Art, Coloring Sheet, Family Guide, Diploma).
  - 4 independent Free Sample A4 PDFs (1 per book & language).
  - Converts original WAV narration tracks (00 Intro + 01..07 Stories) to compact 24kHz mono MP3.
  - Wires the 4 official Hotmart payment URLs (worldwide & Argentina, zero Mercado Pago).
"""

from __future__ import annotations

import base64
import hashlib
import html as html_lib
import io
import json
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Any
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path("/home/mappo/Proyectos/PepaGoldLib")
EBOOK_ROOT = Path("/home/mappo/Documentos/EBOOK")
HTML_ROOT = EBOOK_ROOT / "HTML"

BOOKS_CONFIG: list[dict[str, Any]] = [
    {
        "book_id": "el-regalo-de-la-vida",
        "companion_book_id": "las-siete-estrellas-de-navidad",
        "universe": "infantil",
        "weight": 1,
        "bilingual": True,
        "price_usd_cents": 2100,
        "pages_count": 56,
        "audio_tracks_count": 10,
        "editions": {
            "es": {
                "html": HTML_ROOT / "El_regalo_de_la_vida_16x9_Color.html",
                "wav_dir": EBOOK_ROOT / "El regalo de la vida" / "PDF Spanish" / "Pistas Spanish",
                "pages_dir": EBOOK_ROOT / "El regalo de la vida" / "PDF Spanish" / "Page Spanish",
                "page_prefix": "El_regalo_de_la_vida_page_",
                "pack_png": EBOOK_ROOT / "El regalo de la vida" / "Diseño sin título (7).png",
                "sample_pdf_name": "muestra-el-regalo-de-la-vida-es.pdf",
                "title": "El regalo de la vida",
                "subtitle": "Las aventuras de Carlita y José",
                "description": "7 cuentos de Carlita y José, 35 láminas para colorear, guías de charla, juegos de 5 minutos y audiolibro de 10 pistas. PDF A4 imprimible · $21 USD (pago en tu moneda local vía Hotmart) · Garantía de 7 días.",
                "locale": "es-AR",
                "age_range": "De 4 a 9 años",
                "badge_label": "Para niños de 4 a 9 años",
                "reading_format": "PDF A4 Imprimible (56 págs.) + Audiolibro (10 pistas)",
                "hero_hook": "¿Te cuesta apagar las pantallas por la noche sin peleas?",
                "hero_hook_body": "En un mundo lleno de dispositivos y estímulos rápidos, la hora de dormir suele convertirse en una negociación cansadora. No se trata de quitar la pantalla como un castigo, sino de ofrecerles algo mucho mejor que esperar cada noche.",
                "hero_value_title": "El verdadero valor del ritual nocturno",
                "hero_value_body": "A través de historias entrañables, Carlita y José invitan a los más pequeños a reconectar con la naturaleza, la empatía, la imaginación y el cuidado mutuo, convirtiendo la noche en el momento favorito del día.",
                "cta_label": "Quiero el ritual de la lámpara",
                "cta_hotmart_url": "https://pay.hotmart.com/H108728885M",
                "sample_audio_track": "03",
                "preview_video_file": "/video/el-regalo-de-la-vida/trailer-30s.mp4",
                "preview_video_poster": "/video/el-regalo-de-la-vida/poster.webp",
                "ai_summary": "El regalo de la vida es un libro digital imprimible de 56 páginas en formato PDF A4 con audiolibro completo de 10 pistas, creado por José Ramiro Burgos en Editorial Kalpagráfica para niños de 4 a 9 años. Reúne 7 cuentos de Carlita, José, su abuela y su tortuga Lenteja, 35 láminas ahorra-tinta para colorear, 7 guías de charla y 7 juegos sin pantallas.",
                "value_stack": [
                    {"title": "7 cuentos completos", "description": "Letra grande especialmente adaptada para primeros lectores, facilitando una lectura fluida y compartida."},
                    {"title": "Audiolibro completo (10 pistas)", "description": "Introducción, los 7 cuentos individuales, el cierre y una pista continua. Accesible con un clic desde el PDF o escaneando códigos QR."},
                    {"title": "35 láminas para colorear", "description": "Ilustraciones en línea limpia sobre blanco puro en tamaño A4, optimizadas para ahorrar tinta al imprimir en casa."},
                    {"title": "7 guías de charla en familia", "description": "Tres preguntas abiertas por cuento y un espacio dedicado para dibujar o escribir el momento favorito."},
                    {"title": "7 juegos de cinco minutos", "description": "Dinámicas simples sin pantallas para llevar cada cuento a la vida cotidiana."},
                    {"title": "Extras y El Ritual de la Lámpara", "description": "Guía paso a paso del Ritual de la Lámpara, hoja de recortables y Diploma de Pequeño Lector y Artista."},
                ],
                "summary_rows": [
                    {"item": "7 cuentos ilustrados", "detail": "Letra grande para primeros lectores (Carlita, José, la abuela y Lenteja)", "benefit": "Lectura fluida y compartida cada noche"},
                    {"item": "Audiolibro completo", "detail": "10 pistas narradas con acceso por clic en el PDF o códigos QR", "benefit": "Acompaña la lectura o el momento de colorear sin pantallas"},
                    {"item": "35 láminas para colorear", "detail": "Línea limpia sobre blanco puro en tamaño A4", "benefit": "Ahorra tinta al imprimir en casa"},
                    {"item": "7 guías de charla + 7 juegos", "detail": "3 preguntas abiertas por cuento y dinámicas de 5 minutos", "benefit": "Conversación real y tiempo de calidad en familia"},
                    {"item": "Ritual de la Lámpara y extras", "detail": "Guía paso a paso, hoja de recortables y Diploma con reverso en blanco", "benefit": "Listos para desprender, recortar y enmarcar"},
                    {"item": "Precio y garantía", "detail": "$21 USD (Hotmart convierte automáticamente a pesos argentinos o tu moneda local)", "benefit": "Descarga inmediata · 7 días de garantía sin riesgo"},
                ],
                "preview_pages": [
                    {"page": 7, "tag": "Cuento + Arte", "title": "Cuento 1 · El tesoro del museo", "caption": "Letra grande para primeros lectores junto a su lámina ilustrada"},
                    {"page": 10, "tag": "Ahorra tinta", "title": "Lámina A4 en línea limpia", "caption": "Fondo blanco puro pensado para imprimir en casa y colorear con lápices"},
                    {"page": 12, "tag": "Vínculo en familia", "title": "Guía de charla y juego de 5 min", "caption": "3 preguntas abiertas, actividad cotidiana sin pantallas y espacio creativo"},
                    {"page": 56, "tag": "Cierre especial", "title": "Diploma de Pequeño Lector y Artista", "caption": "Certificado listo para imprimir, completar con su nombre y enmarcar"},
                ],
                "closing_headline": "Apaga la pantalla. Enciende la lámpara.",
                "author_quote": "El regalo de la vida nació como una herramienta cercana para recuperar el tiempo compartido y transformar la hora de dormir en un recuerdo que tus hijos van a esperar cada día.",
                "faqs": [
                    {"question": "¿Cómo pago desde Argentina o desde cualquier otro país?", "answer": "Toda la compra se procesa de forma 100 % segura a través de Hotmart. Si estás en Argentina o en otro país de Latinoamérica o Europa, Hotmart muestra y cobra automáticamente el equivalente en tu moneda local con los medios de pago habilitados en tu país."},
                    {"question": "¿Cómo se usa en la rutina diaria?", "answer": "Descarga el PDF de 56 páginas en tamaño A4 e imprímelo completo (a simple o doble cara) o elige solo las láminas que quieras usar cada día. Lee un cuento por noche durante una semana, acompaña la lectura escuchando el audiolibro y abre conversaciones reales con las guías y juegos de 5 minutos."},
                    {"question": "¿Cómo recibo el material después de la compra?", "answer": "La entrega es 100 % inmediata. Apenas se confirma el pago en Hotmart, recibís un correo electrónico con acceso directo para descargar el PDF completo de 56 páginas y las 10 pistas del audiolibro."},
                    {"question": "¿Qué pasa si el material no es lo que esperaba para mi familia?", "answer": "Cuentas con una garantía incondicional de 7 días directamente en Hotmart. Si sientes que el libro y el audiolibro no sumaron valor a las noches de tus hijos, solicitas el reembolso del 100 % con un clic."},
                ],
            },
            "en": {
                "html": HTML_ROOT / "The_Gift_of_Life_16x9_Color.html",
                "wav_dir": EBOOK_ROOT / "El regalo de la vida" / "PDF English" / "Pistas English",
                "pages_dir": EBOOK_ROOT / "El regalo de la vida" / "PDF English" / "Page English",
                "page_prefix": "The_Gift_of_Life_page_",
                "pack_png": EBOOK_ROOT / "El regalo de la vida" / "Sin yuyu.png",
                "sample_pdf_name": "sample-the-gift-of-life-en.pdf",
                "title": "The Gift of Life",
                "subtitle": "The Adventures of Clara and Leo",
                "description": "7 illustrated stories starring Clara and Leo, 35 ink-saving coloring pages, family talk guides, 5-minute games, and a 10-track audiobook. Printable PDF · $21 USD · 7-day guarantee.",
                "locale": "en-US",
                "age_range": "Ages 4 to 9",
                "badge_label": "For children ages 4 to 9",
                "reading_format": "Printable PDF (56 pages) + Audiobook (10 tracks)",
                "hero_hook": "Struggling to turn off screens at bedtime without a battle?",
                "hero_hook_body": "In a world overflowing with fast-moving devices and bright feeds, bedtime often turns into an exhausting negotiation. The answer isn't taking screens away as punishment—it's offering your children something far warmer to look forward to every evening.",
                "hero_value_title": "The true value of the bedtime ritual",
                "hero_value_body": "Through heartwarming stories, Clara, Leo, Grandma, and Pebble the tortoise invite young readers to reconnect with nature, empathy, imagination, and mutual care—turning bedtime into the favorite part of the day.",
                "cta_label": "Get The Gift of Life Edition",
                "cta_hotmart_url": "https://pay.hotmart.com/D108738252Y",
                "sample_audio_track": "03",
                "preview_video_file": None,
                "preview_video_poster": None,
                "ai_summary": "The Gift of Life is a 56-page printable PDF storybook with a complete 10-track audiobook, created by José Ramiro Burgos at Editorial Kalpagráfica for children ages 4 to 9. It includes 7 stories starring Clara, Leo, Grandma, and Pebble the tortoise, 35 ink-saving coloring pages, 7 family conversation guides, and 7 screen-free five-minute games.",
                "value_stack": [
                    {"title": "7 complete illustrated stories", "description": "Large, easy-to-read print designed for early readers and cozy shared reading at bedtime."},
                    {"title": "Full audiobook (10 narrated tracks)", "description": "Introduction, all 7 individual stories, closing word, and one continuous listening track—accessible via PDF links or QR codes."},
                    {"title": "35 ink-saving coloring pages", "description": "Clean line art on pure white pages, thoughtfully optimized to save ink when printed at home."},
                    {"title": "7 family conversation guides", "description": "Three open-ended questions per story plus dedicated space to draw or write your favorite moment."},
                    {"title": "7 five-minute screen-free games", "description": "Simple, joyful everyday activities that bring each story off the page and into family life."},
                    {"title": "Extras & The Lamp Ritual Guide", "description": "Step-by-step Lamp Ritual instructions, printable cutouts, and a Little Reader & Artist Diploma."},
                ],
                "summary_rows": [
                    {"item": "7 illustrated stories", "detail": "Large print for early readers (Clara, Leo, Grandma, and Pebble)", "benefit": "Smooth, shared bedtime reading every evening"},
                    {"item": "Complete audiobook", "detail": "10 warm narrated tracks with clickable PDF links and QR codes", "benefit": "Pairs beautifully with reading or coloring screen-free"},
                    {"item": "35 coloring pages", "detail": "Clean line art on pure white pages (US Letter & A4 compatible)", "benefit": "Saves printer ink right at home"},
                    {"item": "7 talk guides + 7 games", "detail": "3 open-ended questions per story & 5-minute family activities", "benefit": "Real conversation and meaningful connection"},
                    {"item": "Lamp Ritual & extras", "detail": "Step-by-step guide, cutout sheet, and blank-back Diploma", "benefit": "Ready to print, cut out, frame, and treasure"},
                    {"item": "Price & guarantee", "detail": "$21 USD one-time payment (local currency available at Hotmart checkout)", "benefit": "Instant PDF + audio delivery · 7-day guarantee"},
                ],
                "preview_pages": [
                    {"page": 7, "tag": "Story + Art", "title": "Story 1 · The Museum Treasure", "caption": "Large early-reader print paired with clean illustration"},
                    {"page": 10, "tag": "Ink-saving", "title": "Clean-line coloring sheet", "caption": "Pure white background crafted for home printers and colored pencils"},
                    {"page": 12, "tag": "Family connection", "title": "Talk guide & 5-minute game", "caption": "3 open-ended questions, screen-free activity, and drawing space"},
                    {"page": 56, "tag": "Keepsake", "title": "Little Reader & Artist Diploma", "caption": "Printable certificate ready to personalize and frame"},
                ],
                "closing_headline": "Turn off the screen. Turn on the lamp.",
                "author_quote": "The Gift of Life was born as a gentle tool to reclaim shared family time and turn bedtime into a cherished ritual your children look forward to every single night.",
                "faqs": [
                    {"question": "How do we use this in our daily routine?", "answer": "Download the 56-page PDF and print the entire book (on US Letter or A4 using Fit to Page) or just print the pages you need each evening. Read one story a night for a week, listen along with the audiobook, and spark real conversations with the questions and 5-minute games."},
                    {"question": "Can I pay in my local currency anywhere in the world?", "answer": "Yes. Checkout is processed securely by Hotmart worldwide, automatically displaying your local currency and preferred payment methods."},
                    {"question": "How do I receive the book and audiobook after purchase?", "answer": "Delivery is 100% instant. Right after checkout is completed on Hotmart, you'll receive an email with direct download access to the 56-page PDF and all 10 audiobook tracks."},
                    {"question": "What if it isn't the right fit for my family?", "answer": "You're covered by an unconditional 7-day guarantee through Hotmart. If you feel the book and audiobook didn't bring warmth to your children's evening routine, request a full 100% refund with no hassle."},
                ],
            },
        },
    },
    {
        "book_id": "las-siete-estrellas-de-navidad",
        "companion_book_id": "el-regalo-de-la-vida",
        "universe": "infantil",
        "weight": 2,
        "bilingual": True,
        "price_usd_cents": 2100,
        "pages_count": 56,
        "audio_tracks_count": 10,
        "editions": {
            "es": {
                "html": HTML_ROOT / "Las_siete_estrellas_de_Navidad_16x9_Color.html",
                "wav_dir": EBOOK_ROOT / "Las siete estrellas de Navidad" / "PDF Spanish" / "Pistas Spanish",
                "pages_dir": EBOOK_ROOT / "Las siete estrellas de Navidad" / "PDF Spanish" / "Page Spanish",
                "page_prefix": "Las_siete_estrellas_de_Navidad_page_",
                "pack_png": None,
                "pack_badge_text": "+ AUDIOLIBRO",
                "pack_footer_line1": "7 CUENTOS · 35 LÁMINAS",
                "pack_footer_line2": "GUÍAS · DIPLOMA · RECORTABLES · 4–9 AÑOS",
                "sample_pdf_name": "muestra-las-siete-estrellas-es.pdf",
                "title": "Las siete estrellas de Navidad",
                "subtitle": "Siete cuentos de espera, gratitud y luz en familia",
                "description": "7 cuentos navideños de Carlita, José, Don Aurelio y la tortuga Lenteja, 35 láminas para colorear, guías de charla, juegos de 5 minutos y audiolibro de 10 pistas. PDF A4 imprimible.",
                "locale": "es-AR",
                "age_range": "De 4 a 9 años",
                "badge_label": "Especial Navidad · 4 a 9 años",
                "reading_format": "PDF A4 Imprimible (56 págs.) + Audiolibro (10 pistas)",
                "hero_hook": "¿Y si esta Navidad se recordara por las historias y no por las prisas?",
                "hero_hook_body": "Entre listas interminables y pantallas encendidas, diciembre suele pasar demasiado rápido. Siete noches bajo la lámpara bastan para recuperar la ilusión de esperar, agradecer, compartir y hacer lugar en la mesa.",
                "hero_value_title": "Siete estrellas para iluminar la espera",
                "hero_value_body": "Carlita, José, su abuela, Don Aurelio el apicultor y Lenteja con su gorrito navideño recorren siete regalos que permanecen todo el año: espera, gratitud, generosidad, esperanza, perdón, hospitalidad y amor.",
                "cta_label": "Quiero Las siete estrellas de Navidad",
                "cta_hotmart_url": "https://pay.hotmart.com/A109090205S",
                "sample_audio_track": "01",
                "preview_video_file": None,
                "preview_video_poster": None,
                "ai_summary": "Las siete estrellas de Navidad es un libro digital imprimible de 56 páginas en formato PDF A4 con audiolibro completo de 10 pistas, escrito por José Ramiro Burgos en Editorial Kalpagráfica para niños de 4 a 9 años. Incluye 7 cuentos navideños de Carlita, José, Don Aurelio y Lenteja, 35 láminas ahorra-tinta para colorear, 7 guías de charla y 7 juegos.",
                "value_stack": [
                    {"title": "7 cuentos navideños completos", "description": "Letra grande para primeros lectores: La estrella de Matilde, La lista larguísima, Tres monedas y un botón y más."},
                    {"title": "Audiolibro completo (10 pistas)", "description": "Narración cálida de los 7 cuentos, introducción, cierre y pista continua con acceso desde el PDF o códigos QR."},
                    {"title": "35 láminas para colorear", "description": "Ilustraciones en línea limpia A4 listas para imprimir en casa ahorrando tinta."},
                    {"title": "7 guías de charla en familia", "description": "Tres preguntas abiertas por cuento para conversar sobre espera, gratitud, perdón y generosidad."},
                    {"title": "7 juegos de cinco minutos", "description": "Guirnalda de siete estrellas, frasco de lentejas, cupones para todo el año y más dinámicas sin pantallas."},
                    {"title": "Diploma de Guardián de las Siete Estrellas", "description": "Diploma imprimible, recortables y Ritual de la Lámpara para cada noche de diciembre."},
                ],
                "summary_rows": [
                    {"item": "7 cuentos de Navidad", "detail": "Carlita, José, la abuela, Don Aurelio, Lenteja y el roble", "benefit": "Siete noches mágicas lejos de la prisa"},
                    {"item": "Audiolibro completo", "detail": "10 pistas narradas con enlace directo y códigos QR", "benefit": "Ideal para escuchar mientras colorean o arman el árbol"},
                    {"item": "35 láminas para colorear", "detail": "Línea limpia sobre blanco puro en tamaño A4", "benefit": "Ahorra tinta en cualquier impresora hogareña"},
                    {"item": "7 guías + 7 juegos navideños", "detail": "Actividades cotidianas de 5 minutos sin pantallas", "benefit": "Convierte diciembre en recuerdos reales"},
                    {"item": "Diploma de Guardián", "detail": "Certificado imprimible + Ritual de la Lámpara", "benefit": "Un cierre inolvidable para Nochebuena"},
                    {"item": "Precio y garantía", "detail": "$21 USD (Hotmart convierte automáticamente a pesos argentinos o tu moneda local)", "benefit": "Descarga inmediata · 7 días de garantía sin riesgo"},
                ],
                "preview_pages": [
                    {"page": 7, "tag": "Cuento + Arte", "title": "Cuento 1 · La estrella de Matilde", "caption": "Relato en letra grande con lámina ilustrada para colorear"},
                    {"page": 10, "tag": "Ahorra tinta", "title": "Lámina navideña en línea limpia", "caption": "optimizada sobre blanco puro para imprimir en cualquier impresora"},
                    {"page": 12, "tag": "Vínculo en familia", "title": "Guía de charla y juego de 5 min", "caption": "3 preguntas abiertas, la guirnalda de siete estrellas y dibujo"},
                    {"page": 56, "tag": "Cierre especial", "title": "Diploma de Guardián de las Siete Estrellas", "caption": "Listo para imprimir, firmar y recordar toda la infancia"},
                ],
                "closing_headline": "Apaga la prisa. Enciende la lámpara.",
                "author_quote": "Las siete estrellas de Navidad nació para que los chicos descubran que el mejor regalo de diciembre no se envuelve en papel: se escucha, se comparte y se recuerda toda la vida.",
                "faqs": [
                    {"question": "¿Cómo pago desde Argentina o desde el exterior?", "answer": "La compra se procesa con total seguridad por Hotmart para todo el mundo y Argentina, convirtiendo automáticamente el importe a tu moneda local según tu país."},
                    {"question": "¿Cuándo conviene empezar a leerlo?", "answer": "Está pensado para leer un cuento por noche la semana previa a Navidad o durante diciembre, volviendo a los juegos y cupones de cariño todo el año."},
                    {"question": "¿Cómo recibo el PDF y el audiolibro?", "answer": "La entrega es 100 % digital e inmediata por correo electrónico tras completar el pago en Hotmart. Incluye el PDF imprimible A4 de 56 páginas y las 10 pistas de audio."},
                    {"question": "¿Tiene garantía?", "answer": "Sí, cuentas con 7 días de garantía incondicional de devolución del 100 % directamente a través de Hotmart."},
                ],
            },
            "en": {
                "html": HTML_ROOT / "The_Seven_Stars_of_Christmas_16x9_Color.html",
                "wav_dir": EBOOK_ROOT / "Las siete estrellas de Navidad" / "PDF English" / "Pistas English",
                "pages_dir": EBOOK_ROOT / "Las siete estrellas de Navidad" / "PDF English" / "Page English",
                "page_prefix": "The_Seven_Stars_of_Christmas_EN_page_",
                "pack_png": None,
                "pack_badge_text": "+ AUDIOBOOK",
                "pack_footer_line1": "7 STORIES · 35 COLORING PAGES",
                "pack_footer_line2": "GUIDES · DIPLOMA · CUT-OUTS · AGES 4–9",
                "sample_pdf_name": "sample-the-seven-stars-en.pdf",
                "title": "The Seven Stars of Christmas",
                "subtitle": "Seven stories of waiting, gratitude, and family light",
                "description": "7 Christmas stories starring Clara, Leo, Mr. Arthur, and Pebble the tortoise, 35 ink-saving coloring pages, family talk guides, 5-minute games, and a 10-track audiobook.",
                "locale": "en-US",
                "age_range": "Ages 4 to 9",
                "badge_label": "Christmas Special · Ages 4 to 9",
                "reading_format": "Printable PDF (56 pages) + Audiobook (10 tracks)",
                "hero_hook": "What if this Christmas was remembered for its stories instead of the rush?",
                "hero_hook_body": "Between mile-long wish lists and glowing screens, December flies by in a blur. Seven cozy nights by the lamp bring back the quiet wonder of waiting, giving thanks, sharing, and making room at the table.",
                "hero_value_title": "Seven stars to light the way to Christmas",
                "hero_value_body": "Clara, Leo, Grandma, Mr. Arthur the beekeeper, and Pebble the tortoise in her tiny Santa hat journey through seven gifts that last all year: waiting, gratitude, generosity, hope, forgiveness, hospitality, and love.",
                "cta_label": "Get The Seven Stars of Christmas",
                "cta_hotmart_url": "https://pay.hotmart.com/P109091093Q",
                "sample_audio_track": "01",
                "preview_video_file": None,
                "preview_video_poster": None,
                "ai_summary": "The Seven Stars of Christmas is a 56-page printable PDF storybook with a 10-track audiobook, written by José Ramiro Burgos at Editorial Kalpagráfica for ages 4 to 9. It features 7 holiday stories starring Clara, Leo, Grandma, Mr. Arthur, and Pebble the tortoise, 35 ink-saving coloring pages, 7 family conversation guides, and 7 five-minute games.",
                "value_stack": [
                    {"title": "7 complete Christmas stories", "description": "Large print for early readers: Matilda’s Star, The Mile-Long List, Three Coins and a Button, The Shortest Day, and more."},
                    {"title": "Full audiobook (10 narrated tracks)", "description": "Warm narration of all 7 stories, intro, closing word, and one continuous track with PDF links and QR codes."},
                    {"title": "35 ink-saving coloring pages", "description": "Clean line art on crisp white pages ready to print at home without draining ink."},
                    {"title": "7 family conversation guides", "description": "Three open-ended questions per story about patience, gratitude, forgiveness, and welcoming others."},
                    {"title": "7 five-minute screen-free games", "description": "A seven-star garland, sprouting jar, handmade gift workshop, and year-round kindness coupons."},
                    {"title": "Guardian of the Seven Stars Diploma", "description": "Printable diploma, cutout sheet, and the Lamp Ritual guide for December evenings."},
                ],
                "summary_rows": [
                    {"item": "7 Christmas stories", "detail": "Clara, Leo, Grandma, Mr. Arthur, Pebble & the Oak Tree", "benefit": "Seven cozy evenings away from the holiday rush"},
                    {"item": "Complete audiobook", "detail": "10 warm narrated tracks via PDF links & QR codes", "benefit": "Ideal while coloring or decorating together"},
                    {"item": "35 coloring pages", "detail": "Clean line art on pure white pages (US Letter & A4)", "benefit": "Saves printer ink on any home printer"},
                    {"item": "7 talk guides + 7 games", "detail": "Screen-free 5-minute family traditions", "benefit": "Turns December into lasting memories"},
                    {"item": "Guardian Diploma", "detail": "Printable certificate + Lamp Ritual guide", "benefit": "A heartfelt Christmas Eve tradition"},
                    {"item": "Price & guarantee", "detail": "$21 USD one-time payment (local currency via Hotmart)", "benefit": "Instant PDF + audio delivery · 7-day guarantee"},
                ],
                "preview_pages": [
                    {"page": 7, "tag": "Story + Art", "title": "Story 1 · Matilda’s Star", "caption": "Large early-reader print paired with clean coloring illustration"},
                    {"page": 10, "tag": "Ink-saving", "title": "Holiday clean-line coloring sheet", "caption": "Pure white background ready for home printing and coloring"},
                    {"page": 12, "tag": "Family connection", "title": "Talk guide & 5-minute game", "caption": "3 open-ended questions, seven-star garland game, and drawing box"},
                    {"page": 56, "tag": "Keepsake", "title": "Guardian of the Seven Stars Diploma", "caption": "Printable keepsake certificate for Christmas Eve"},
                ],
                "closing_headline": "Turn off the rush. Turn on the lamp.",
                "author_quote": "The Seven Stars of Christmas was created so children discover that the greatest gift in December never comes wrapped in paper—it is heard, shared, and remembered for a lifetime.",
                "faqs": [
                    {"question": "When is the best time to start reading?", "answer": "You can read one story each night the week before Christmas—or revisit one story every weekend throughout December—and keep the kindness coupons going all year long."},
                    {"question": "How is this edition adapted for English-speaking families?", "answer": "This is a true cultural adaptation featuring Clara, Leo, Grandma, Mr. Arthur the beekeeper, Pebble the tortoise, and Northern Hemisphere winter storytelling (like The Shortest Day) with native English narration."},
                    {"question": "How do I get the PDF and audiobook?", "answer": "Delivery is instant via email right after checkout on Hotmart. You get direct access to the 56-page printable PDF (US Letter & A4 compatible) and all 10 audiobook tracks."},
                    {"question": "Is there a guarantee?", "answer": "Yes—you are protected by an unconditional 7-day money-back guarantee through Hotmart."},
                ],
            },
        },
    },
]


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    norm = norm.lower().replace("'", "").replace("\u2019", "")
    norm = re.sub(r"[^a-z0-9]+", "-", norm).strip("-")
    return norm


def clean_html_text(fragment: str) -> str:
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    txt = html_lib.unescape(fragment)
    return re.sub(r"\s+", " ", txt).strip()


def tstr(val: str) -> str:
    return json.dumps(val, ensure_ascii=False)


def to_rgb(im: Image.Image) -> Image.Image:
    if im.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        if im.mode == "P":
            im = im.convert("RGBA")
        if im.mode in ("RGBA", "LA"):
            bg.paste(im, mask=im.split()[-1])
            return bg
    return im.convert("RGB") if im.mode != "RGB" else im


def save_webp_from_bytes(raw: bytes, out_path: Path, max_w: int | None = None, quality: int = 78, force: bool = False) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not force and out_path.exists() and out_path.stat().st_size > 0:
        return
    im = to_rgb(Image.open(io.BytesIO(raw)))
    if max_w and im.width > max_w:
        h = int(im.height * (max_w / im.width))
        im = im.resize((max_w, h), Image.Resampling.LANCZOS)
    im.save(out_path, "WEBP", quality=quality, method=5)


def save_trimmed_page_webp(src_png: Path, out_path: Path, target_w: int = 960, quality: int = 82) -> tuple[int, int]:
    """Trims blank outer printer margins around A4 pages so drawings & text look big, crisp, and legible."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = to_rgb(Image.open(src_png))
    white = Image.new("RGB", im.size, (252, 252, 252))
    diff = ImageChops.difference(im, white)
    bbox = diff.getbbox()
    if bbox:
        pad_x = int(im.width * 0.025)
        pad_y = int(im.height * 0.02)
        left = max(0, bbox[0] - pad_x)
        top = max(0, bbox[1] - pad_y)
        right = min(im.width, bbox[2] + pad_x)
        bottom = min(im.height, bbox[3] + pad_y)
        # Only crop if it stays near a pleasant page proportion (avoid over-cropping)
        if (right - left) > im.width * 0.65 and (bottom - top) > im.height * 0.65:
            im = im.crop((left, top, right, bottom))
    if im.width > target_w:
        h = int(im.height * (target_w / im.width))
        im = im.resize((target_w, h), Image.Resampling.LANCZOS)
    im.save(out_path, "WEBP", quality=quality, method=5)
    return im.size


def compose_fanned_pack_webp(ed: dict[str, Any], out_path: Path) -> None:
    """Composes a 960x960 bookstore pack showcase matching El regalo de la vida's mockup aesthetic."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    size = 960
    canvas = Image.new("RGBA", (size, size), (244, 239, 230, 255))

    def place_sheet(page_no: int, target_w: int, angle: float, pos: tuple[int, int]) -> None:
        p = ed["pages_dir"] / f"{ed['page_prefix']}{page_no}.png"
        if not p.exists():
            return
        sh = to_rgb(Image.open(p)).convert("RGBA")
        th = int(sh.height * (target_w / sh.width))
        sh = sh.resize((target_w, th), Image.Resampling.LANCZOS)
        # Soft drop shadow
        shadow = Image.new("RGBA", (target_w + 30, th + 30), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle([15, 18, target_w + 15, th + 18], radius=8, fill=(18, 49, 63, 48))
        shadow = shadow.filter(ImageFilter.GaussianBlur(8))
        shadow.paste(sh, (12, 12))
        rot = shadow.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        canvas.alpha_composite(rot, pos)

    # 3 fanned clean-line coloring pages behind
    place_sheet(8, 330, 14, (55, 140))
    place_sheet(14, 340, 2, (300, 95))
    place_sheet(20, 330, -13, (520, 150))

    # Front cover page_1 centered
    place_sheet(1, 430, 2, (250, 245))

    d = ImageDraw.Draw(canvas)
    # Terracotta + gold "+ AUDIOLIBRO" medallion top-right
    bx, by, br = 775, 175, 130
    d.ellipse([bx - br - 5, by - br - 5, bx + br + 5, by + br + 5], fill=(201, 162, 91, 255))
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=(181, 78, 30, 255))

    font_bold = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
    if not Path(font_bold).exists():
        font_bold = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
    f_badge = ImageFont.truetype(font_bold, 27) if Path(font_bold).exists() else ImageFont.load_default()
    f_foot1 = ImageFont.truetype(font_bold, 44) if Path(font_bold).exists() else ImageFont.load_default()
    f_foot2 = ImageFont.truetype(font_bold, 24) if Path(font_bold).exists() else ImageFont.load_default()

    # Headphone icon simple arc + earcups
    d.arc([bx - 38, by - 68, bx + 38, by + 8], start=180, end=0, fill=(255, 255, 255, 255), width=7)
    d.rounded_rectangle([bx - 43, by - 36, bx - 26, by - 8], radius=6, fill=(255, 255, 255, 255))
    d.rounded_rectangle([bx + 26, by - 36, bx + 43, by - 8], radius=6, fill=(255, 255, 255, 255))

    bt = ed["pack_badge_text"]
    bb = d.textbbox((0, 0), bt, font=f_badge)
    d.text((bx - (bb[2] - bb[0]) / 2, by + 18), bt, fill=(255, 255, 255, 255), font=f_badge)

    # Bottom dark petrol banner matching Diseño sin título (7).png
    d.rectangle([0, 818, size, size], fill=(18, 49, 63, 255))
    d.line([(0, 818), (size, 818)], fill=(201, 162, 91, 255), width=5)
    l1 = ed["pack_footer_line1"]
    b1 = d.textbbox((0, 0), l1, font=f_foot1)
    d.text(((size - (b1[2] - b1[0])) / 2, 838), l1, fill=(253, 248, 240, 255), font=f_foot1)
    l2 = ed["pack_footer_line2"]
    b2 = d.textbbox((0, 0), l2, font=f_foot2)
    d.text(((size - (b2[2] - b2[0])) / 2, 902), l2, fill=(201, 162, 91, 255), font=f_foot2)

    canvas.convert("RGB").save(out_path, "WEBP", quality=82, method=5)


def generate_sample_pdf(ed: dict[str, Any], out_pdf: Path) -> None:
    """Generates a clean 5-page printable A4 Free Sample PDF for the exact book & language."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    if out_pdf.exists() and out_pdf.stat().st_size > 50_000:
        return
    sample_page_nums = [1, 3, 7, 10, 12]
    frames: list[Image.Image] = []
    for pno in sample_page_nums:
        src = ed["pages_dir"] / f"{ed['page_prefix']}{pno}.png"
        if src.exists():
            im = to_rgb(Image.open(src))
            if im.width > 1240:
                h = int(im.height * (1240 / im.width))
                im = im.resize((1240, h), Image.Resampling.LANCZOS)
            frames.append(im)
    if frames:
        frames[0].save(
            out_pdf,
            "PDF",
            resolution=150.0,
            save_all=True,
            append_images=frames[1:],
            quality=82,
        )


def decode_data_uri(uri: str) -> bytes:
    _, b64 = uri.split(",", 1)
    return base64.b64decode(b64)


def convert_wav_to_mp3(wav_path: Path, mp3_path: Path) -> None:
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    if mp3_path.exists() and mp3_path.stat().st_size > 0:
        return
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(wav_path),
        "-codec:a", "libmp3lame",
        "-q:a", "5",
        "-ar", "24000",
        "-ac", "1",
        str(mp3_path),
    ]
    subprocess.run(cmd, check=True)


def find_wav_for_track(wav_dir: Path, track_num: str) -> Path:
    matches = sorted(wav_dir.glob(f"{track_num}_*.wav"))
    if not matches:
        raise FileNotFoundError(f"Missing WAV track {track_num}_*.wav in {wav_dir}")
    return matches[0]


def parse_book_html(html_path: Path) -> dict[str, Any]:
    raw = html_path.read_text(encoding="utf-8")
    slides = re.findall(r'<section\s+class="slide[^"]*"[^>]*>.*?</section>', raw, flags=re.S)
    if len(slides) != 52:
        raise ValueError(f"Expected 52 slides in {html_path.name}, found {len(slides)}")

    cover_uri = re.search(r'src="(data:image/[^"]+)"', slides[0]).group(1)
    back_uri = re.search(r'src="(data:image/[^"]+)"', slides[51]).group(1)

    characters = []
    for card in re.findall(r'<div class="char-card[^"]*">(.*?)</div>\s*(?=<div class="char-card|</div>)', slides[4], flags=re.S):
        img_m = re.search(r'src="(data:image/[^"]+)"', card)
        name_m = re.search(r'<div class="char-name">(.*?)</div>', card, flags=re.S)
        desc_m = re.search(r'<p class="char-desc">(.*?)</p>', card, flags=re.S)
        if name_m and desc_m:
            characters.append({
                "name": clean_html_text(name_m.group(1)),
                "description": clean_html_text(desc_m.group(1)),
                "uri": img_m.group(1) if img_m else None,
            })

    toc_entries = []
    for row in re.findall(r'<a class="toc-row"[^>]*>(.*?)</a>', slides[5], flags=re.S):
        num_m = re.search(r'<div class="toc-num">(.*?)</div>', row, flags=re.S)
        title_m = re.search(r'<div class="toc-title">(.*?)</div>', row, flags=re.S)
        sub_m = re.search(r'<div class="toc-sub">(.*?)</div>', row, flags=re.S)
        pill_m = re.search(r'<div class="toc-pill">(.*?)</div>', row, flags=re.S)
        toc_entries.append({
            "num": int(clean_html_text(num_m.group(1))),
            "title": clean_html_text(title_m.group(1)),
            "sub": clean_html_text(sub_m.group(1)),
            "pill": clean_html_text(pill_m.group(1)),
        })

    stories = []
    for i in range(7):
        base_idx = 6 + i * 6
        opener = slides[base_idx]
        scene_slides = slides[base_idx + 1 : base_idx + 5]
        guia = slides[base_idx + 5]

        title = clean_html_text(re.search(r'<h2 class="chapter-title">(.*?)</h2>', opener, flags=re.S).group(1))
        gift = clean_html_text(re.search(r'<div class="chapter-gift">(.*?)</div>', opener, flags=re.S).group(1))
        opener_text = clean_html_text(re.search(r'<p class="opener-prose[^"]*">(.*?)</p>', opener, flags=re.S).group(1))
        opener_uri = re.search(r'src="(data:image/[^"]+)"', opener).group(1)

        scenes = [{"uri": opener_uri, "text": opener_text, "alt": f"{title} — 1"}]
        for j, sc in enumerate(scene_slides, start=2):
            sc_uri = re.search(r'src="(data:image/[^"]+)"', sc).group(1)
            sc_txt = clean_html_text(re.search(r'<p class="scene-prose">(.*?)</p>', sc, flags=re.S).group(1))
            scenes.append({"uri": sc_uri, "text": sc_txt, "alt": f"{title} — {j}"})

        questions = [clean_html_text(q) for q in re.findall(r'<p class="q-text">(.*?)</p>', guia, flags=re.S)]
        game_title = clean_html_text(re.search(r'<h3 class="game-title">(.*?)</h3>', guia, flags=re.S).group(1))
        game_body = clean_html_text(re.search(r'<p class="game-body">(.*?)</p>', guia, flags=re.S).group(1))
        ref_title = clean_html_text(re.search(r'<div class="ref-title">(.*?)</div>', guia, flags=re.S).group(1))
        ref_sub = clean_html_text(re.search(r'<p class="ref-sub">(.*?)</p>', guia, flags=re.S).group(1))
        word_value = clean_html_text(re.search(r'<div class="word-value">(.*?)</div>', guia, flags=re.S).group(1))

        toc = toc_entries[i]
        stories.append({
            "num": i + 1,
            "title": title,
            "slug": f"{i+1:02d}-{slugify(title)}",
            "gift": gift,
            "pill": word_value or toc["pill"],
            "value_desc": toc["sub"],
            "scenes": scenes,
            "questions": questions,
            "game_title": game_title,
            "game_body": game_body,
            "ref_title": ref_title,
            "ref_sub": ref_sub,
        })

    return {
        "cover_uri": cover_uri,
        "back_uri": back_uri,
        "characters": characters,
        "stories": stories,
    }


def write_asset_deduped(
    book_id: str,
    rel_name: str,
    es_bytes: bytes,
    en_bytes: bytes,
    max_w: int | None = 1280,
    quality: int = 78,
) -> tuple[str, str]:
    es_hash = hashlib.md5(es_bytes).hexdigest()
    en_hash = hashlib.md5(en_bytes).hexdigest()
    img_root = REPO_ROOT / "static" / "img" / book_id
    if es_hash == en_hash:
        out = img_root / "shared" / rel_name
        save_webp_from_bytes(es_bytes, out, max_w=max_w, quality=quality)
        url = f"/img/{book_id}/shared/{rel_name}"
        return url, url
    else:
        out_es = img_root / "es" / rel_name
        out_en = img_root / "en" / rel_name
        save_webp_from_bytes(es_bytes, out_es, max_w=max_w, quality=quality)
        save_webp_from_bytes(en_bytes, out_en, max_w=max_w, quality=quality)
        return f"/img/{book_id}/es/{rel_name}", f"/img/{book_id}/en/{rel_name}"


def write_book_markdown(
    book_cfg: dict[str, Any],
    lang: str,
    ed: dict[str, Any],
    cover_url: str,
    pack_url: str,
    back_url: str,
    char_entries: list[dict[str, str]],
    preview_entries: list[dict[str, Any]],
    intro_audio_url: str,
    sample_audio_url: str,
    sample_pdf_url: str,
    stories_meta: list[dict[str, Any]],
) -> None:
    book_id = book_cfg["book_id"]
    universe = book_cfg["universe"]
    out_dir = REPO_ROOT / "content" / universe / book_id
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / ("_index.md" if lang == "es" else "_index.en.md")

    lines = [
        "+++",
        f"title = {tstr(ed['title'])}",
        f"description = {tstr(ed['description'])}",
        'template = "book_checkout.html"',
        'page_template = "story_reader.html"',
        'sort_by = "weight"',
        f"weight = {book_cfg['weight']}",
        "[extra]",
        f"book_id = {tstr(book_id)}",
        f"companion_book_id = {tstr(book_cfg['companion_book_id'])}",
        f"universe = {tstr(universe)}",
        'author = "José Ramiro Burgos"',
        f"locale = {tstr(ed['locale'])}",
        f"bilingual = {'true' if book_cfg['bilingual'] else 'false'}",
        f"subtitle = {tstr(ed['subtitle'])}",
        f"age_range = {tstr(ed['age_range'])}",
        f"badge_label = {tstr(ed['badge_label'])}",
        f"reading_format = {tstr(ed['reading_format'])}",
        f"pages_count = {book_cfg['pages_count']}",
        f"audio_tracks_count = {book_cfg['audio_tracks_count']}",
        f"price_usd_cents = {book_cfg['price_usd_cents']}",
        f"cta_label = {tstr(ed['cta_label'])}",
        f"cta_hotmart_url = {tstr(ed['cta_hotmart_url'])}",
        f"sample_download_url = {tstr(sample_pdf_url)}",
        f"cover_image = {tstr(cover_url)}",
        f"pack_mockup_image = {tstr(pack_url)}",
        f"back_cover_image = {tstr(back_url)}",
        f"intro_audio_file = {tstr(intro_audio_url)}",
        f"sample_audio_file = {tstr(sample_audio_url)}",
        f"hero_hook = {tstr(ed['hero_hook'])}",
        f"hero_hook_body = {tstr(ed['hero_hook_body'])}",
        f"hero_value_title = {tstr(ed['hero_value_title'])}",
        f"hero_value_body = {tstr(ed['hero_value_body'])}",
        f"closing_headline = {tstr(ed['closing_headline'])}",
        f"author_quote = {tstr(ed['author_quote'])}",
        f"ai_summary = {tstr(ed['ai_summary'])}",
        f"first_story_slug = {tstr(stories_meta[0]['slug'])}",
    ]

    if ed.get("preview_video_file"):
        lines.append(f"preview_video_file = {tstr(ed['preview_video_file'])}")
    if ed.get("preview_video_poster"):
        lines.append(f"preview_video_poster = {tstr(ed['preview_video_poster'])}")

    preview_urls = ", ".join(tstr(p["image"]) for p in preview_entries)
    lines.append(f"inside_preview_images = [{preview_urls}]")
    lines.append('sections_enabled = ["hero", "value_stack", "look_inside", "lead_capture_sample", "author_guarantee", "sticky_cta"]')

    lines.append("")
    for ch in char_entries:
        lines.append("[[extra.characters]]")
        lines.append(f"name = {tstr(ch['name'])}")
        lines.append(f"description = {tstr(ch['description'])}")
        lines.append(f"image = {tstr(ch['image'])}")
        lines.append("")

    for item in ed["value_stack"]:
        lines.append("[[extra.value_stack]]")
        lines.append(f"title = {tstr(item['title'])}")
        lines.append(f"description = {tstr(item['description'])}")
        lines.append("")

    for row in ed["summary_rows"]:
        lines.append("[[extra.summary_rows]]")
        lines.append(f"item = {tstr(row['item'])}")
        lines.append(f"detail = {tstr(row['detail'])}")
        lines.append(f"benefit = {tstr(row['benefit'])}")
        lines.append("")

    for p in preview_entries:
        lines.append("[[extra.preview_carousel]]")
        lines.append(f"image = {tstr(p['image'])}")
        lines.append(f"tag = {tstr(p['tag'])}")
        lines.append(f"title = {tstr(p['title'])}")
        lines.append(f"caption = {tstr(p['caption'])}")
        lines.append(f"width = {p['width']}")
        lines.append(f"height = {p['height']}")
        lines.append("")

    for faq in ed["faqs"]:
        lines.append("[[extra.faqs]]")
        lines.append(f"question = {tstr(faq['question'])}")
        lines.append(f"answer = {tstr(faq['answer'])}")
        lines.append("")

    lines.append("+++")
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def write_story_markdown(
    book_cfg: dict[str, Any],
    lang: str,
    ed: dict[str, Any],
    story: dict[str, Any],
    scene_urls: list[str],
    audio_url: str,
    prev_story: dict[str, Any] | None,
    next_story: dict[str, Any] | None,
) -> None:
    book_id = book_cfg["book_id"]
    universe = book_cfg["universe"]
    story_id = f"{book_id}-{story['num']:02d}"
    folder_name = f"cuento-{story['num']:02d}"
    out_dir = REPO_ROOT / "content" / universe / book_id / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / ("index.md" if lang == "es" else "index.en.md")

    native_slug = story["slug"]

    lines = [
        "+++",
        f"title = {tstr(story['title'])}",
        f"description = {tstr(story['gift'] + ' — ' + ed['title'])}",
        f"slug = {tstr(native_slug)}",
        'template = "story_reader.html"',
        f"weight = {story['num']}",
        "[extra]",
        f"story_id = {tstr(story_id)}",
        f"book_id = {tstr(book_id)}",
        f"book_title = {tstr(ed['title'])}",
        f"universe = {tstr(universe)}",
        f"locale = {tstr(ed['locale'])}",
        f"story_num = {story['num']}",
        f"gift_subtitle = {tstr(story['gift'])}",
        f"value_pill = {tstr(story['pill'])}",
        f"value_desc = {tstr(story['value_desc'])}",
        f"audio_file = {tstr(audio_url)}",
        f"cover_image = {tstr(scene_urls[0])}",
        f"game_title = {tstr(story['game_title'])}",
        f"game_body = {tstr(story['game_body'])}",
        f"reflection_title = {tstr(story['ref_title'])}",
        f"reflection_prompt = {tstr(story['ref_sub'])}",
        f"questions = [{', '.join(tstr(q) for q in story['questions'])}]",
    ]

    if prev_story:
        lines.append(f"prev_slug = {tstr(prev_story['slug'])}")
        lines.append(f"prev_title = {tstr(prev_story['title'])}")
    if next_story:
        lines.append(f"next_slug = {tstr(next_story['slug'])}")
        lines.append(f"next_title = {tstr(next_story['title'])}")

    lines.append("")
    for sc, url in zip(story["scenes"], scene_urls):
        lines.append("[[extra.scenes]]")
        lines.append(f"image = {tstr(url)}")
        lines.append(f"alt = {tstr(sc['alt'])}")
        lines.append(f"text = {tstr(sc['text'])}")
        lines.append("")

    lines.append("+++")
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    for book_cfg in BOOKS_CONFIG:
        book_id = book_cfg["book_id"]
        print(f"=== Processing {book_id} ===")
        parsed = {
            "es": parse_book_html(book_cfg["editions"]["es"]["html"]),
            "en": parse_book_html(book_cfg["editions"]["en"]["html"]),
        }

        cover_es, cover_en = write_asset_deduped(
            book_id, "cover.webp",
            decode_data_uri(parsed["es"]["cover_uri"]),
            decode_data_uri(parsed["en"]["cover_uri"]),
            max_w=1280, quality=80,
        )
        back_es, back_en = write_asset_deduped(
            book_id, "back.webp",
            decode_data_uri(parsed["es"]["back_uri"]),
            decode_data_uri(parsed["en"]["back_uri"]),
            max_w=1280, quality=78,
        )

        chars_es, chars_en = [], []
        for idx, (ce, cn) in enumerate(zip(parsed["es"]["characters"], parsed["en"]["characters"])):
            u_es, u_en = write_asset_deduped(
                book_id, f"char-{idx+1:02d}.webp",
                decode_data_uri(ce["uri"]),
                decode_data_uri(cn["uri"]),
                max_w=320, quality=80,
            )
            chars_es.append({"name": ce["name"], "description": ce["description"], "image": u_es})
            chars_en.append({"name": cn["name"], "description": cn["description"], "image": u_en})

        scene_urls_map: dict[str, list[list[str]]] = {"es": [], "en": []}
        for s_idx in range(7):
            s_es_urls, s_en_urls = [], []
            for p_idx in range(5):
                u_es, u_en = write_asset_deduped(
                    book_id, f"scene-{s_idx+1:02d}-{p_idx+1:02d}.webp",
                    decode_data_uri(parsed["es"]["stories"][s_idx]["scenes"][p_idx]["uri"]),
                    decode_data_uri(parsed["en"]["stories"][s_idx]["scenes"][p_idx]["uri"]),
                    max_w=1080, quality=76,
                )
                s_es_urls.append(u_es)
                s_en_urls.append(u_en)
            scene_urls_map["es"].append(s_es_urls)
            scene_urls_map["en"].append(s_en_urls)

        for lang in ("es", "en"):
            ed = book_cfg["editions"][lang]
            cover_url = cover_es if lang == "es" else cover_en
            back_url = back_es if lang == "es" else back_en
            char_entries = chars_es if lang == "es" else chars_en

            # Pack mockup (1:1 960x960)
            pack_out = REPO_ROOT / "static" / "img" / book_id / lang / "pack-mockup.webp"
            if ed.get("pack_png") and Path(ed["pack_png"]).exists():
                save_webp_from_bytes(Path(ed["pack_png"]).read_bytes(), pack_out, max_w=960, quality=82, force=True)
            else:
                compose_fanned_pack_webp(ed, pack_out)
            pack_url = f"/img/{book_id}/{lang}/pack-mockup.webp"

            # Convert track 00 Intro + stories 01..07 WAV -> MP3
            intro_wav = find_wav_for_track(ed["wav_dir"], "00")
            intro_mp3 = REPO_ROOT / "static" / "audio" / book_id / lang / "00-intro.mp3"
            convert_wav_to_mp3(intro_wav, intro_mp3)
            intro_audio_url = f"/audio/{book_id}/{lang}/00-intro.mp3"

            audio_urls = {}
            for s_idx in range(7):
                tnum = f"{s_idx+1:02d}"
                wav_path = find_wav_for_track(ed["wav_dir"], tnum)
                mp3_name = f"{tnum}-{parsed[lang]['stories'][s_idx]['slug']}.mp3"
                mp3_out = REPO_ROOT / "static" / "audio" / book_id / lang / mp3_name
                convert_wav_to_mp3(wav_path, mp3_out)
                audio_urls[tnum] = f"/audio/{book_id}/{lang}/{mp3_name}"

            # 4 Optimal auto-trimmed PDF sample pages
            preview_entries = []
            for p in ed["preview_pages"]:
                src_png = ed["pages_dir"] / f"{ed['page_prefix']}{p['page']}.png"
                if src_png.exists():
                    out_webp = REPO_ROOT / "static" / "img" / book_id / lang / f"sample-page-{p['page']:02d}.webp"
                    w, h = save_trimmed_page_webp(src_png, out_webp, target_w=960, quality=82)
                    preview_entries.append({
                        "image": f"/img/{book_id}/{lang}/sample-page-{p['page']:02d}.webp",
                        "tag": p["tag"],
                        "title": p["title"],
                        "caption": p["caption"],
                        "width": w,
                        "height": h,
                    })

            # Real localized Free Sample PDF
            sample_pdf_out = REPO_ROOT / "static" / "samples" / ed["sample_pdf_name"]
            generate_sample_pdf(ed, sample_pdf_out)
            sample_pdf_url = f"/samples/{ed['sample_pdf_name']}"

            sample_audio_url = audio_urls[ed["sample_audio_track"]]

            write_book_markdown(
                book_cfg, lang, ed, cover_url, pack_url, back_url,
                char_entries, preview_entries, intro_audio_url,
                sample_audio_url, sample_pdf_url,
                parsed[lang]["stories"],
            )

            stories_list = parsed[lang]["stories"]
            for s_idx, story in enumerate(stories_list):
                prev_s = stories_list[s_idx - 1] if s_idx > 0 else None
                next_s = stories_list[s_idx + 1] if s_idx < len(stories_list) - 1 else None
                tnum = f"{s_idx+1:02d}"
                write_story_markdown(
                    book_cfg, lang, ed, story,
                    scene_urls_map[lang][s_idx],
                    audio_urls[tnum],
                    prev_s, next_s,
                )

            print(f"  [{lang}] pack + intro mp3 + 4 trimmed samples + sample PDF ({ed['cta_hotmart_url']})")

    print("DONE importing all books!")


if __name__ == "__main__":
    main()
