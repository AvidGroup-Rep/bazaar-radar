<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Inteligência comercial determinística para agentes de compras e lojas virtuais — zero chaves de API de LLM, abaixo de 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#por-que-o-bazaar-radar-existe)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · **Português (BR)** · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Por que o Bazaar Radar existe

Ligue um LLM direto em feeds de produtos ou páginas de lojas e os mesmos problemas aparecem na primeira hora:

- **Um zero a mais estraga o catálogo:** um carregador de `$30` vai ao ar por `$300`, ou uma embalagem de `500 g` cai para `420 g` pelo mesmo preço — e o modelo continua chamando de boa oferta.
- **Avaliações falsas e publieditoriais enganam o prompt:** vinte notas 5 estrelas na mesma hora ou o mesmo texto patrocinado em quinze blogs parecem consenso real.
- **Variantes misturadas e falsificações:** um sérum de `30 ml` é fundido com `50 ml`, ou um powerbank de `20.000 mAh` pesando `110 g` passa sem alerta.

**O Bazaar Radar resolve tudo isso de forma determinística em Python 3.12+.** Cada caminho crítico roda em **menos de 5 ms**, não lê cookies do navegador, aplica proteção `SSRF` em todo redirecionamento e **não exige chaves de API de LLM**.

## Principais recursos (`v0.7.0`)
- **Validador duplo `Google UCP + OpenAI/Stripe ACP 2026` e plugin WooCommerce em 1 clique:** prepara sua loja para Google Gemini e ChatGPT Shopping com `/acp-feed` e `/llms.txt` em cache (`Transient + ETag/304`), governança opcional de `robots.txt` e auditoria GEO no painel — **zero lentidão nas páginas dos clientes**.
- **Auditoria SEO & GEO para e-commerce (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`):** audita `robots.txt` (bots de busca IA vs. bots de treinamento), excesso de URLs de filtros (`Facet Bloat`), canibalização, páginas sem estoque (`OOS`), nota GEO (`0–100`) e `/llms.txt`.
- **Unificação de produtos com veto rígido (`Spec-Veto ER`):** bloqueio exato por `GTIN/MPN` e veto automático de variantes incompatíveis (`30ml != 50ml`, `2-pack != 4-pack`, `128GB != 256GB`).
- **Validador `GS1 / GTIN` + ponte `Open Beauty, Food & Products Facts`:** valida códigos de barras em `< 0.01 ms`, filtra prefixos internos de balança e busca marca/ingredientes automaticamente sem chave de API.
- **Preço unitário e detector de reduflação (`Shrinkflation`):** normaliza para `100 g / 100 ml / 1 un.` e flagra redução oculta de embalagem.
- **Detector de falsificados e sanidade física:** identifica contradições ("Original" no título vs "Réplica / Sem caixa" na descrição) e especificações fisicamente impossíveis.
- **Regras de compatibilidade (`bazaar_check_compatibility`):** alertas em `< 0.05 ms` para eletrônicos (`E-Marker`, `PPS`) e skincare (`Retinol + AHA/BHA`).
- **9 ferramentas MCP + recibos `Ed25519` e rascunhos `Google AP2`:** comprovação criptográfica sem cobrança automática.
- **Busca sem API (`SearXNG / ddgs`), poda `BM25` (`0.43 ms`) e checagem `HTTP/2` multiformato:** extrai `JSON-LD`, `Microdata` e `OpenGraph` em `0.15 ms`, corta ~78% do ruído HTML, coleta RSS e legendas do YouTube, filtra avaliações falsas e identifica descontos maquiados (60–90 dias).
- **Modo biblioteca em servidor único, conectores e sync semanal do Google Schema:** roda in-process em FastAPI/Taskiq (`< 10 MB` RAM, ranking `Zero-Bias`, `AIMD Recrawl`) com adaptadores para Shopify e WooCommerce.

## Instalação rápida
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Veja o [README completo em inglês](../../../README.md) para configurações MCP, benchmarks e schemas.
