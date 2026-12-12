<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Schnelle, deterministische Commerce-Intelligenz für KI-Shopping-Agenten und Online-Shops — ohne LLM-API-Keys, unter 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#warum-es-bazaar-radar-gibt)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · **Deutsch** · [Français](../fr/README.md)

</div>

---

## Warum es Bazaar Radar gibt

Schließt man ein Sprachmodell direkt an rohe Produkt-Feeds oder Shop-Seiten an, treten schon in der ersten Stunde dieselben Fehler auf:

- **Eine fehlende Null zerstört den Katalog:** Ein `30 €`-Ladegerät landet für `300 €` im Feed, oder eine `500 g`-Packung schrumpft still auf `420 g` bei gleichem Preis — und das Modell nennt es trotzdem ein Schnäppchen.
- **Fake-Bewertungen und kopierte Advertorials täuschen den Prompt:** Zwanzig 5-Sterne-Bewertungen in einer Stunde wirken auf das Modell wie echter Käuferkonsens.
- **Falsch zusammengeführte Varianten & Fälschungen:** Ein `30 ml`-Serum wird mit `50 ml` gemischt, oder eine `20.000 mAh`-Powerbank mit `110 g` Gewicht rutscht ohne Warnung durch.

**Bazaar Radar löst all das deterministisch in Python 3.12+.** Alle Hot Paths laufen **unter 5 ms**, lesen keine Browser-Cookies, prüfen `SSRF` auf jedem Redirect und **benötigen keine LLM-API-Keys**.

## Highlights (`v0.7.0`)
- **Dual-Protokoll Feed-Linter (`Google UCP + OpenAI/Stripe ACP 2026`) & 1-Klick-WooCommerce-Plugin:** Macht Shops für Google Gemini und ChatGPT Shopping lesbar — mit `Transient`-Cache & `ETag/304` für `/acp-feed` und `/llms.txt`, optionaler `robots.txt`-Steuerung, GEO-Score-Check im Admin und **null Verlangsamung im Frontend**.
- **E-Commerce SEO & GEO Audit (`bazaar_audit_seo_geo` + `seo-audit` CLI, `< 0.5 ms`):** Prüft `robots.txt` (KI-Suche vs. Trainings-Crawler), Facet-URL-Bloat, Keyword-Kannibalisierung, OOS-Equity, GEO-Readiness (`0–100`) und `/llms.txt`.
- **Spec-Veto Entity Resolution (`< 0.2 ms`):** Exaktes `GTIN/MPN`-Blocking plus hartes Varianten-Veto (`30ml != 50ml`, `2-Pack != 4-Pack`, `128GB != 256GB`).
- **`GS1 / GTIN`-Prüfziffern + `Open Beauty, Food & Products Facts`-Bridge:** Validiert Barcodes in `< 0.01 ms`, filtert interne Waagen-Präfixe und lädt Marken/Inhaltsstoffe automatisch ohne API-Key.
- **Grundpreis-Normalisierung & Shrinkflation-Erkennung:** Berechnet Preise pro `100 g / 100 ml / 1 Stk.` und deckt versteckte Füllmengen-Kürzungen auf.
- **Fälschungs- & Physik-Plausibilitätsprüfung:** Erkennt Widersprüche („Original“ im Titel vs. „Grade A / Ohne Box“ im Text) und physikalisch unmögliche Angaben.
- **Kompatibilitätsregeln (`bazaar_check_compatibility`):** `< 0.05 ms` Checks für Elektronik (`E-Marker`, `PPS`, fehlendes Netzteil) und Hautpflege (`Retinol + AHA/BHA`).
- **9 MCP-Tools + `Ed25519`-Quittungen & `Google AP2`-Mandatsentwürfe:** Kryptografischer Nachweis ohne automatische Abbuchung.
- **API-freie Suche (`SearXNG / ddgs`), `BM25`-Filter (`0.43 ms`) & `HTTP/2`-Multiformat-Check:** Extrahiert `JSON-LD`, `Microdata` und `OpenGraph` in `0.15 ms`, entfernt ~78 % Seitenrauschen, liest RSS und YouTube-Transkripte und erkennt Scheinrabatte (60–90 Tage).
- **In-Process-Bibliotheksmodus, Konnektoren & wöchentlicher Google-Schema-Check:** Läuft direkt in FastAPI/Taskiq (`< 10 MB` RAM, `Zero-Bias`-Ranking, `AIMD Recrawl`) mit Adaptern für Shopify und WooCommerce.

## Schnellstart
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Vollständige MCP-Konfigurationen, Benchmarks und Schemas findest du im [englischen Haupt-README](../../../README.md).
