<div align="center">

# Bazaar Radar

**Moteur e-commerce déterministe, filtre anti-faux avis et publireportages, validateur de flux marchand, mémoire compacte évolutive (`<= 100 Mo` par défaut) et serveur `UCP-over-MCP`.**

[![Version](https://img.shields.io/badge/release-v0.4.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#quel-problème-résout-bazaar-radar)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#performances-et-mémoire)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#performances-et-mémoire)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · **Français**

</div>

---

## Quel problème résout Bazaar Radar

Dès qu'on branche un LLM généraliste directement sur des recherches d'achat ou des catalogues marchands bruts, trois défauts apparaissent immédiatement :

1. **Prix familiers et caractéristiques mal lus :** Un acheteur tape *"chargeur rapide USB-C sous 40 euros"* ou *"batterie externe 65W"*. Un prompt brut confond régulièrement les devises, mélange watts et mAh, ou décale une décimale.
2. **Publireportages et faux avis :** Le même texte sponsorisé recopié sur quinze blogs, ou vingt avis 5 étoiles postés en une heure, passent pour un vrai consensus auprès d'un chatbot classique.
3. **Flux produits incohérents :** Un zéro en trop affiche un article de 30 € à 300 €, le prix du flux diverge de la page produit en direct, ou des caractéristiques obligatoires manquent.

Bazaar Radar règle ces trois points de manière **100 % déterministe** en Python 3.12+. Les chemins critiques tournent sous les 5 ms, aucun cookie navigateur n'est lu, chaque redirection est filtrée par `SSRFGuard` (fail-closed) et la mémoire reste compacte (`< 50 Mo` par défaut, ou illimitée via `StorageLimits.unlimited()` si votre volume grandit).

> [!IMPORTANT]
> **Natif pour le modèle hôte — <mark>Zéro clé API LLM requise</mark>**
>
> Utilisé comme serveur MCP ou Agent Skill dans Antigravity, Claude, Codex ou Cursor, **votre modèle hôte assure déjà le raisonnement**. Appeler un second LLM à l'intérieur d'un outil MCP double la facture de tokens, ajoute des secondes de latence et casse le lancement direct via `uvx`. Bazaar Radar reste local, déterministe et instantané ; le port optionnel `ILlmRouter` reste ouvert pour les synthèses CLI autonomes.

---

## Qui l'utilise et comment

### Marchands & boutiques WooCommerce

> [!TIP]
> **Deux façons sans code de rendre votre boutique lisible par les agents d'achat IA :**
> 1. **Plugin WooCommerce en 1 clic (archive `8 Ko`) :** Téléchargez `bazaar-radar-woocommerce.zip` sur [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) et activez-le dans WordPress. Votre site expose aussitôt `/.well-known/ucp`, un endpoint MCP lecture seule, un cache `ETag/304`, le balisage `ProductGroup` JSON-LD et un contrôle des erreurs de prix x10.
> 2. **Validateur web local gratuit :** Collez ou importez votre flux JSON pour repérer en quelques secondes les fautes de frappe x10, les specs manquantes et les écarts de prix avec la page produit.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Ouvrez http://127.0.0.1:8088/linter dans votre navigateur
```

### Acheteurs & assistants shopping
- **Faits distincts des promesses marketing :** Chaque attribut est qualifié selon `W3C PROV-O` : **vérifié par le fabricant**, **déclaré par le vendeur**, **contradictoire** ou **inconnu**.
- **Filtrage des contenus sponsorisés et réseaux d'avis :** Regroupe les articles promotionnels dupliqués (`SimHash` + `MinHashLSH`) et repère les vagues coordonnées de faux avis par analyse de graphe (`NetworkX`).
- **Acheter maintenant ou attendre + fausses promos :** Analyse la position du prix sur 30 jours, détecte les hausses artificielles 60–90 jours avant soldes (`detect_fake_discount`) et calcule le coût total réel avec livraison et frais de paiement en plusieurs fois (`calculate_total_landed_cost`).
- **Reçu de décision signé :** Signature cryptographique optionnelle `Ed25519` consignant prix exact, vendeur, variante et horodatage.

---

## Installation et configuration MCP

```bash
# Installer comme Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Ou installer la CLI et le serveur MCP globalement via uv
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

### Les 7 outils MCP standard (`MIOU-Safe-v1`)

| Outil | `readOnlyHint` | `openWorldHint` | Rôle |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Normalisation Unicode/BiDi, synonymes `O(n)` et lecture exacte des devises |
| `bazaar_research_market` | `true` | `true` | Veille marché 30 jours, déduplication anti-slop et canal `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Erreurs x10, specs manquantes, allégations vagues et fraîcheur des prix |
| `bazaar_verify_offer_evidence` | `true` | `true` | Rapprochement `W3C PROV-O` + reçu signé `Ed25519` |
| `bazaar_assess_regret` | `true` | `false` | Avis déterministe sur 30 jours : acheter maintenant ou attendre |
| `bazaar_catalog_search` | `true` | `false` | Recherche catalogue via les plugins `ICatalogProvider` enregistrés |
| `bazaar_create_checkout_link` | `false` | `false` | Lien de commande idempotent sans débit automatique |

---

## Performances et mémoire

Mesuré hors ligne sous Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`) :

| Chemin / Budget | Mesuré (p95) | Limite | Statut |
| :--- | :---: | :---: | :---: |
| Normalisation de requête + devise | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 docs) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Score bayésien vendeur (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Signature + vérification `Ed25519` | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Contrôle déterministe d'un flux de 100 articles | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Stockage compact (10 M d'événements/an simulés) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Ajouter le pack linguistique français (`locales/fr/`)

Le cœur embarque `en` et `fa`. Pour ajouter le pack français complet (`locales/fr/`) en moins de 30 minutes **sans modifier le code Python**, suivez [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md).

### Documentation & schémas
- **Architecture :** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **Guide MCP & UCP :** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Schémas & sécurité :** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
