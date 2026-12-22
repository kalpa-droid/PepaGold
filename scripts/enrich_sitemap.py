#!/usr/bin/env python3
"""Enriquece public/sitemap.xml con xhtml:link hreflang (es, en, x-default).

Espeja exactamente la lógica de enrich_multilingual_sitemap en tools/site-guard
para entornos de despliegue (como Vercel) donde solo corre Zola sin compilar Rust.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITEMAP_PATH = ROOT / "public" / "sitemap.xml"
CATALOG_PATH = ROOT / "data" / "_generated_catalog.json"


def main() -> None:
    if not SITEMAP_PATH.exists() or not CATALOG_PATH.exists():
        return

    raw_xml = SITEMAP_PATH.read_text(encoding="utf-8")
    if "xmlns:xhtml=" in raw_xml:
        return

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    base_url = str(catalog.get("base_url", "https://pepagold.blog")).rstrip("/")

    pairs: dict[str, tuple[str, str]] = {}

    def register_pair(es_rel: str, en_rel: str) -> None:
        es_full = f"{base_url}{es_rel}"
        en_full = f"{base_url}{en_rel}"
        pairs[es_full] = (es_full, en_full)
        pairs[en_full] = (es_full, en_full)

    register_pair("/", "/en/")
    register_pair("/infantil/", "/en/infantil/")
    register_pair("/montessori/", "/en/montessori/")
    register_pair("/montessori/coleccion-mindy/practicar/", "/en/montessori/coleccion-mindy/practicar/")
    register_pair("/sobre-el-autor/", "/en/sobre-el-autor/")

    tmap = catalog.get("translation_map", {})
    for group_key in ("books", "stories"):
        group = tmap.get(group_key, {})
        if isinstance(group, dict):
            for langs in group.values():
                if isinstance(langs, dict) and "es" in langs and "en" in langs:
                    register_pair(str(langs["es"]), str(langs["en"]))

    enriched = raw_xml.replace(
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    )

    for loc_url in sorted(pairs):
        es_url, en_url = pairs[loc_url]
        needle = f"<loc>{loc_url}</loc>"
        replacement = (
            f"<loc>{loc_url}</loc>\n"
            f'        <xhtml:link rel="alternate" hreflang="es" href="{es_url}"/>\n'
            f'        <xhtml:link rel="alternate" hreflang="en" href="{en_url}"/>\n'
            f'        <xhtml:link rel="alternate" hreflang="x-default" href="{es_url}"/>'
        )
        enriched = enriched.replace(needle, replacement)

    SITEMAP_PATH.write_text(enriched, encoding="utf-8")
    print("[vercel-build] public/sitemap.xml enriquecido con xhtml:link hreflang (es/en/x-default)")


if __name__ == "__main__":
    main()
