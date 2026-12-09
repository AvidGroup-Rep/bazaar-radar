<div align="center">

# Bazaar Radar

**Inteligencia de comercio determinista, filtro de reseñas falsas y publirreportajes, validador de feeds de tienda, memoria compacta escalable (`<= 100 MB` por defecto) y servidor `UCP-over-MCP`.**

[![Version](https://img.shields.io/badge/release-v0.4.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#qué-problema-resuelve-bazaar-radar)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#rendimiento-y-memoria)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#rendimiento-y-memoria)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · **Español** · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Qué problema resuelve Bazaar Radar

Si conectas un modelo de lenguaje común directamente a búsquedas de compra o catálogos de tiendas, tres fallos aparecen desde el primer día:

1. **Errores con precios coloquiales y monedas:** Quien compra escribe cosas como *"cargador carga rápida tipo C por menos de 40 dólares"* o *"powerbank barato bajo 500 pesos"*. Un prompt sin reglas confunde divisas, mezcla vatios con capacidad y pierde ceros con facilidad.
2. **Publirreportajes y reseñas compradas:** El mismo texto patrocinado copiado en quince blogs, o veinte reseñas de 5 estrellas publicadas en la misma hora, engañan a cualquier chatbot normal.
3. **Feeds de catálogo rotos:** Un cero de más convierte un producto de $30 en $300, el precio del feed no coincide con la página de pago o faltan especificaciones obligatorias.

Bazaar Radar resuelve estos tres puntos con **lógica determinista** en Python 3.12+. Las rutas críticas corren por debajo de 5 ms, no lee cookies del navegador, valida cada redirección contra SSRF (`SSRFGuard`) y mantiene una memoria compacta (`< 50 MB` por defecto, o sin techo con `StorageLimits.unlimited()` si tu volumen crece).

> [!IMPORTANT]
> **Nativo para el modelo anfitrión — <mark>Cero claves API de LLM requeridas</mark>**
>
> Cuando ejecutas Bazaar Radar como servidor MCP o Agent Skill dentro de Antigravity, Claude, Codex o Cursor, **tu propio modelo anfitrión ya hace el razonamiento**. Llamar a un segundo LLM dentro de una herramienta MCP duplica el gasto en tokens, suma segundos de latencia y rompe las instalaciones directas con `uvx`. Bazaar Radar corre local, determinista y al instante; el puerto opcional `ILlmRouter` sigue disponible si necesitas resúmenes independientes desde CLI.

---

## Para quién sirve

### Dueños de tiendas y administradores de WooCommerce

> [!TIP]
> **Dos formas sin código de hacer tu tienda legible para agentes de compra:**
> 1. **Plugin de WooCommerce en 1 clic (`8 KB` zip):** Descarga `bazaar-radar-woocommerce.zip` desde [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases), súbelo en WordPress y actívalo. Tu tienda expone al instante `/.well-known/ucp`, un endpoint MCP de solo lectura, caché `ETag/304`, `ProductGroup` JSON-LD y detección de errores de precio de 10x.
> 2. **Validador web local gratuito:** Pega o sube tu feed JSON para detectar errores de escala 10x, especificaciones faltantes y desfases con la página real de producto.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Abre http://127.0.0.1:8088/linter en tu navegador
```

### Compradores y asistentes de compra
- **Hechos separados de promesas comerciales:** Cada afirmación se etiqueta con `W3C PROV-O` como **verificada por fabricante**, **declarada por vendedor**, **contradictoria** o **desconocida**.
- **Limpieza de spam y redes de reseñas:** Agrupa textos promocionales repetidos (`SimHash` + `MinHashLSH`) y detecta ráfagas coordinadas de reseñas falsas con grafos (`NetworkX`).
- **¿Comprar ahora o esperar? + descuentos falsos:** Evalúa la posición del precio en 30 días, detecta subidas artificiales de 60–90 días antes de rebajas (`detect_fake_discount`) y calcula el coste total real con envío y comisiones de cuotas (`calculate_total_landed_cost`).
- **Recibo firmado:** Firma opcional `Ed25519` con precio exacto, vendedor, variante y hora de comprobación.

---

## Instalación y configuración MCP

```bash
# Instalar como Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# O instalar el binario global CLI y MCP con uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) y Claude Desktop
```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/AvidGroup-Rep/bazaar-radar.git",
        "bazaar-radar",
        "mcp",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

### Las 7 herramientas MCP (`MIOU-Safe-v1`)

| Herramienta | `readOnlyHint` | `openWorldHint` | Función |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Limpieza Unicode/BiDi, sinónimos `O(n)` y extracción exacta de moneda |
| `bazaar_research_market` | `true` | `true` | Investigación de 30 días, filtro anti-slop y carril `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Errores 10x, especificaciones faltantes, reclamos vagos y frescura |
| `bazaar_verify_offer_evidence` | `true` | `true` | Contraste `W3C PROV-O` + recibo firmado `Ed25519` |
| `bazaar_assess_regret` | `true` | `false` | Decisión determinista de 30 días: comprar ahora o esperar |
| `bazaar_catalog_search` | `true` | `false` | Búsqueda en catálogo vía plugins `ICatalogProvider` |
| `bazaar_create_checkout_link` | `false` | `false` | Enlace de compra idempotente sin cobro automático |

---

## Rendimiento y memoria

Medido localmente en Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Ruta / Límite | Medido (p95) | Presupuesto | Estado |
| :--- | :---: | :---: | :---: |
| Normalización de consulta + moneda | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 docs) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Confianza bayesiana de vendedor (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Firma y verificación `Ed25519` | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Revisión de feed de 100 productos | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Almacenamiento compacto (10M eventos/año simulados) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Añadir el paquete de idioma español (`locales/es/`)

El núcleo incluye `en` y `fa` listos para usar. Puedes añadir el paquete completo de español (`locales/es/`) en menos de 30 minutos **sin tocar el código Python** siguiendo [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md).

### Documentación y esquemas
- **Arquitectura:** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **Guía MCP y UCP:** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Esquemas y seguridad:** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
