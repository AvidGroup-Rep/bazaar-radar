<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Intelligence e-commerce déterministe pour agents d'achat IA et boutiques en ligne — zéro clé API LLM, sous 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#pourquoi-bazaar-radar-existe)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · **Français**

</div>

---

## Pourquoi Bazaar Radar existe

Connectez un LLM directement à des flux produits bruts ou des pages marchandes, et les mêmes erreurs apparaissent dès la première heure :

- **Un zéro manquant fausse tout le catalogue :** un chargeur à `30 €` passe à `300 €`, ou un pot de `500 g` passe discrètement à `420 g` au même prix — et le modèle continue de le recommander.
- **Les faux avis et publirédactionnels trompent le prompt :** vingt avis 5 étoiles publiés en une heure ou le même article sponsorisé recopié sur quinze blogs ressemblent à un vrai consensus.
- **Fusions de variantes erronées et contrefaçons :** un sérum `30 ml` fusionne avec un `50 ml`, ou une batterie `20 000 mAh` de `110 g` passe sans aucune alerte.

**Bazaar Radar règle tout cela de manière déterministe en Python 3.12+.** Les chemins critiques tournent en **moins de 5 ms**, ne lisent aucun cookie navigateur, appliquent un contrôle `SSRF` sur chaque redirection et **ne demandent aucune clé API LLM**.

## Fonctionnalités clés (`v0.7.0`)
- **Validateur double `Google UCP + OpenAI/Stripe ACP 2026` & plugin WooCommerce en 1 clic :** rend votre boutique lisible par Google Gemini et ChatGPT Shopping via `/acp-feed` et `/llms.txt` en cache `Transient + ETag/304`, gouvernance `robots.txt` optionnelle, audit GEO intégré — **zéro ralentissement côté clients**.
- **Suite d'audit SEO & GEO e-commerce (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`) :** contrôle `robots.txt` (bots de recherche IA vs entraînement), inflation d'URLs à facettes, cannibalisation, pages en rupture (`OOS`), score GEO (`0–100`) et `/llms.txt`.
- **Rapprochement produit avec veto strict (`Spec-Veto ER`) :** blocage exact `GTIN/MPN` et veto sur les variantes incompatibles (`30ml != 50ml`, `lot de 2 != lot de 4`, `128GB != 256GB`).
- **Validateur `GS1 / GTIN` + passerelle `Open Beauty, Food & Products Facts` :** vérifie les codes-barres en `< 0.01 ms`, écarte les préfixes internes de pesée et récupère marque/ingrédients automatiquement sans clé API.
- **Prix à l'unité et détecteur de réduflation (`Shrinkflation`) :** normalise au `100 g / 100 ml / 1 unité` et signale les baisses de contenance cachées.
- **Garde anti-contrefaçon et cohérence physique :** repère les contradictions (« Original » dans le titre vs « Grade A / Sans boîte » dans la description) et les spécifications physiquement impossibles.
- **Règles de compatibilité (`bazaar_check_compatibility`) :** alertes `< 0.05 ms` en électronique (`E-Marker`, `PPS`, chargeur absent) et cosmétique (`Rétinol + AHA/BHA`).
- **9 outils MCP + reçus signés `Ed25519` et mandats `Google AP2` :** preuve cryptographique de plafond de prix sans prélèvement automatique.
- **Recherche sans API (`SearXNG / ddgs`), élagage `BM25` (`0.43 ms`) & contrôle `HTTP/2` multiformat :** extrait `JSON-LD`, `Microdata` et `OpenGraph` en `0.15 ms`, retire ~78 % du bruit HTML, collecte RSS et sous-titres YouTube, et détecte les fausses promos (60–90 jours).
- **Mode bibliothèque in-process, connecteurs et suivi hebdo Google Schema :** s'intègre dans FastAPI/Taskiq (`< 10 Mo` RAM, classement `Zero-Bias`, `AIMD Recrawl`) avec adaptateurs Shopify et WooCommerce.

## Démarrage rapide
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Consultez le [README complet en anglais](../../../README.md) pour la configuration MCP, les benchmarks et les schémas.
