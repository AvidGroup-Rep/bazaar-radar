<div align="center">

# Bazaar Radar

**Deterministische E-Commerce-Analyse, Filter gegen Fake-Bewertungen und Advertorials, Merchant-Feed-Linter, kompakter skalierbarer Speicher (Standard `<= 100 MB`) und `UCP-over-MCP`-Server.**

[![Version](https://img.shields.io/badge/release-v0.3.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#welches-problem-bazaar-radar-löst)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#benchmarks-und-speicherbudget)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#benchmarks-und-speicherbudget)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · **Deutsch** · [Français](../fr/README.md)

</div>

---

## Welches Problem Bazaar Radar löst

Sobald ein allgemeines Sprachmodell direkt auf Shopping-Anfragen oder rohe Produkt-Feeds losgelassen wird, treten ab Tag eins drei typische Fehler auf:

1. **Umgangssprachliche Preise und technische Angaben:** Käufer tippen *"Schnellladegerät USB-C unter 40 Euro"* oder *"65W GaN Powerbank"*. Ungeprüfte Prompts verwechseln regelmäßig Währungen, Watt mit Akkukapazität oder eine Zehnerpotenz.
2. **Advertorials und gekaufte Bewertungen:** Derselbe bezahlte Werbetext auf fünfzehn Blogs oder zwanzig 5-Sterne-Bewertungen innerhalb einer Stunde wirken für normale Chatbots wie echtes Kundenfeedback.
3. **Fehlerhafte Händler-Feeds:** Eine einzige überzählige Null macht aus 30 € plötzlich 300 €, der Feed-Preis weicht vom Live-Checkout ab oder Pflichtangaben fehlen komplett.

Bazaar Radar löst diese drei Punkte **vollständig deterministisch** in Python 3.12+. Alle kritischen Pfade laufen unter 5 ms, es werden keinerlei Browser-Cookies ausgelesen, jede Weiterleitung durchläuft einen fail-closed `SSRFGuard`, und der kompakte Speicher bleibt standardmäßig unter **100 MB** (oder wächst per `StorageLimits.unlimited()` frei mit Ihren Daten mit).

> [!IMPORTANT]
> **Host-LLM-nativ — <mark>Keine internen LLM-API-Keys nötig</mark>**
>
> Wenn Bazaar Radar als MCP-Server oder Agent Skill in Antigravity, Claude, Codex oder Cursor läuft, **übernimmt Ihr Host-Modell bereits das Reasoning**. Ein zweites LLM innerhalb von MCP-Tools aufzurufen, verdoppelt die Token-Kosten, kostet Sekunden Latenz und verhindert ein direktes `uvx`-Setup. Bazaar Radar bleibt lokal, deterministisch und sofort einsatzbereit – mit einem optionalen `ILlmRouter`-Port für eigenständige CLI-Zusammenfassungen.

---

## Einsatzbereiche

### Shop-Betreiber & WooCommerce-Händler

> [!TIP]
> **Zwei Wege ohne Programmierung, Ihren Shop für KI-Kaufassistenten lesbar zu machen:**
> 1. **1-Klick-WooCommerce-Plugin (`8 KB` Zip):** Laden Sie `bazaar-radar-woocommerce.zip` aus den [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) herunter und aktivieren Sie es im WordPress-Admin. Ihr Shop stellt sofort `/.well-known/ucp`, einen Read-Only-MCP-Endpunkt, `ETag/304`-Caching, `ProductGroup`-JSON-LD und eine 10x-Preisfehler-Prüfung bereit.
> 2. **Kostenloser lokaler Web-Linter:** JSON-Feed einfügen oder hochladen und in Sekunden 10x-Tippfehler, fehlende Pflichtangaben und Preisabweichungen zur Produktseite erkennen.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Im Browser http://127.0.0.1:8088/linter öffnen
```

### Käufer & Shopping-Assistenten
- **Fakten statt Werbesprüche:** Jede Produktangabe wird nach `W3C PROV-O` klar als **herstellerbestätigt**, **Händlerangabe**, **widersprüchlich** oder **unbekannt** markiert.
- **Schutz vor SEO-Müll & Bewertungsringen:** Nahezu identische Werbetexte werden via `SimHash` + `MinHashLSH` zusammengefasst, koordinierte Bewertungs-Spitzen per Graphanalyse (`NetworkX`) erkannt.
- **Jetzt kaufen oder warten + Scheinnachlässe:** Prüft die 30-Tage-Preislage, erkennt künstliche Preiserhöhungen 60–90 Tage vor Rabattaktionen (`detect_fake_discount`) und berechnet die echten Gesamtkosten inklusive Versand und Ratenaufschlag (`calculate_total_landed_cost`).
- **Signierte Entscheidungsbelege:** Optional mit `Ed25519`-Signatur samt exaktem Preis, Händler, Variante und Prüfzeitpunkt.

---

## Installation & MCP-Einrichtung

```bash
# Als Agent Skill installieren (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Oder CLI & MCP-Server global per uv installieren
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) & Claude Desktop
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

### Alle 7 Standard-MCP-Tools (`MIOU-Safe-v1`)

| Tool | `readOnlyHint` | `openWorldHint` | Aufgabe |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi-Normalisierung, `O(n)`-Synonyme, exaktes Währungsparsing |
| `bazaar_research_market` | `true` | `true` | 30-Tage-Marktrecherche, Anti-Slop-Deduplizierung, `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | 10x-Ausreißer, fehlende Pflichtspecs, vage Claims, Preisaktualität |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O`-Abgleich + `Ed25519`-signierter Beleg |
| `bazaar_assess_regret` | `true` | `false` | 30-Tage-Bewertung: jetzt kaufen oder auf Preisrückgang warten |
| `bazaar_catalog_search` | `true` | `false` | Katalogsuche über registrierte `ICatalogProvider`-Plugins |
| `bazaar_create_checkout_link` | `false` | `false` | Idempotenter Checkout-Link ohne automatische Abbuchung |

---

## Benchmarks und Speicherbudget

Offline gemessen unter Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Pfad / Budget | Gemessen (p95) | Limit | Status |
| :--- | :---: | :---: | :---: |
| Query-Normalisierung + Währungsparsing | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-Slop `SimHash` + `MinHashLSH` (20 Dokumente) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Bayessches Händler-Trust-Update (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519`-Beleg signieren + verifizieren | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Deterministischer Lint für 100-Artikel-Feed | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Kompakter Speicher (10 Mio. simulierte Events/Jahr) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Deutsches Sprachpaket (`locales/de/`) hinzufügen

Im Kernpaket sind `en` und `fa` enthalten. Ein vollständiges deutsches Paket (`locales/de/`) lässt sich in unter 30 Minuten **ohne Änderungen am Python-Code** nach [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md) ergänzen.

### Dokumentation & Schemas
- **Architektur:** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **MCP- & UCP-Handbuch:** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Schemas & Sicherheit:** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
