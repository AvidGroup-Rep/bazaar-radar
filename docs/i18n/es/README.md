<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Inteligencia comercial determinista para agentes de compra y tiendas online — sin claves API de LLM y en menos de 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#por-qué-existe-bazaar-radar)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · **Español** · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Por qué existe Bazaar Radar

Si conectas un LLM directamente a catálogos crudos o páginas de tiendas, en la primera hora aparecen los mismos fallos:

- **Un cero mal puesto arruina el catálogo:** un cargador de `$30` sale publicado a `$300`, o un envase de `500 g` baja a `420 g` al mismo precio y el modelo sigue recomendándolo como oferta.
- **Las reseñas falsas y los publirreportajes engañan al prompt:** veinte reseñas de 5 estrellas en una hora o el mismo texto patrocinado en quince blogs parecen consenso real.
- **Variantes mal agrupadas y falsificaciones:** un sérum de `30 ml` se mezcla con uno de `50 ml`, o una batería de `20.000 mAh` que pesa `110 g` pasa sin aviso.

**Bazaar Radar resuelve todo esto de forma determinista en Python 3.12+.** Cada ruta crítica tarda **menos de 5 ms**, no lee cookies del navegador, bloquea `SSRF` en cada redirección y **no necesita claves API de LLM**.

## Qué incluye (`v0.7.0`)
- **Validador dual `Google UCP + OpenAI/Stripe ACP 2026` y plugin WooCommerce en 1 clic:** expone tu tienda para Google Gemini y ChatGPT Shopping con `/acp-feed` y `/llms.txt` cacheados (`Transient + ETag/304`), gobernanza opcional de `robots.txt`, auditoría GEO en el panel y **cero impacto en la velocidad para tus clientes**.
- **Auditoría SEO y GEO para e-commerce (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`):** audita `robots.txt` (bots de búsqueda IA frente a bots de entrenamiento), exceso de URLs con filtros (`Facet Bloat`), canibalización, páginas sin stock (`OOS`), puntuación GEO (`0–100`) y `/llms.txt`.
- **Emparejamiento de productos con veto estricto (`Spec-Veto ER`):** bloqueo exacto por `GTIN/MPN` y veto por specs (`30ml != 50ml`, `2-pack != 4-pack`, `128GB != 256GB`).
- **Validador `GS1 / GTIN` + puente `Open Beauty, Food & Products Facts`:** verifica códigos de barras en `< 0.01 ms`, descarta prefijos internos de báscula y consulta marca/ingredientes automáticamente sin claves API.
- **Precio unitario y detector de reduflación (`Shrinkflation`):** compara precios por `100 g / 100 ml / 1 ud.` y detecta recortes ocultos de cantidad.
- **Detector de falsificaciones y sanidad física:** detecta contradicciones («Original» vs «Réplica / Sin caja») y especificaciones físicamente imposibles.
- **Reglas de compatibilidad (`bazaar_check_compatibility`):** alertas en `< 0.05 ms` para electrónica (`E-Marker`, `PPS`) y cosmética (`Retinol + AHA/BHA`).
- **9 herramientas MCP + recibos `Ed25519` y borradores `Google AP2`:** respaldo criptográfico sin cargos automáticos.
- **Búsqueda sin API (`SearXNG / ddgs`), poda `BM25` (`0.43 ms`) y verificación `HTTP/2` multiformato:** extrae `JSON-LD`, `Microdata` y `OpenGraph` en `0.15 ms`, recorta ~78% del ruido HTML, lee RSS y subtítulos de YouTube, filtra reseñas falsas y detecta descuentos inflados (60–90 días).
- **Modo librería en un solo servidor, conectores y seguimiento semanal de Google Schema:** funciona in-process en FastAPI/Taskiq (`< 10 MB` RAM, ranking `Zero-Bias`, `AIMD Recrawl`) con adaptadores oficiales para Shopify y WooCommerce.

## Instalación rápida
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Consulta el [README completo en inglés](../../../README.md) para ver la configuración MCP, benchmarks y esquemas.
