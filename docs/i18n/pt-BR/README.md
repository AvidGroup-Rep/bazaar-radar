<div align="center">

# Bazaar Radar

**Inteligência de e-commerce determinística, filtro de avaliações falsas e publieditoriais, validador de feeds, memória compacta escalável (`<= 100 MB` padrão) e servidor `UCP-over-MCP`.**

[![Version](https://img.shields.io/badge/release-v0.4.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#o-que-o-bazaar-radar-resolve)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#benchmarks-e-memória)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#benchmarks-e-memória)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · **Português (BR)** · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## O que o Bazaar Radar resolve

Quando você liga um LLM comum direto a buscas de compras ou catálogos de lojas, três problemas aparecem logo no primeiro dia:

1. **Preços coloquiais e especificações trocadas:** Quem compra digita *"carregador turbo tipo C até 200 reais"* ou *"powerbank rápido abaixo de $49"*. Prompts puros confundem moedas, misturam watts com mAh e erram casas decimais.
2. **Publieditoriais e avaliações compradas:** O mesmo texto patrocinado replicado em quinze sites, ou vinte notas 5 estrelas na mesma hora, parecem consenso legítimo para um chatbot comum.
3. **Feeds de loja quebrados:** Um zero a mais transforma um produto de R$ 150 em R$ 1.500, o preço do feed diverge do checkout real ou faltam especificações técnicas obrigatórias.

O Bazaar Radar trata tudo isso de forma **100% determinística** em Python 3.12+. As rotas críticas rodam em menos de 5 ms, sem ler cookies do navegador, com proteção `SSRFGuard` em cada redirecionamento e banco compacto (`< 50 MB` por padrão, ou crescimento ilimitado via `StorageLimits.unlimited()`).

> [!IMPORTANT]
> **Nativo para o modelo hospedeiro — <mark>Zero chaves de API de LLM</mark>**
>
> Rodando como servidor MCP ou Agent Skill no Antigravity, Claude, Codex ou Cursor, **o seu modelo principal já faz o raciocínio**. Chamar outro LLM dentro da ferramenta MCP dobra o gasto com tokens, adiciona segundos de atraso e quebra a execução direta com `uvx`. O núcleo fica local, determinístico e imediato; a porta opcional `ILlmRouter` continua aberta para resumos via CLI.

---

## Quem usa e como

### Lojistas e lojas WooCommerce

> [!TIP]
> **Duas formas sem código de preparar sua loja para agentes de compra:**
> 1. **Plugin WooCommerce em 1 clique (`8 KB` zip):** Baixe `bazaar-radar-woocommerce.zip` em [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) e ative no painel WordPress. Sua loja passa a expor `/.well-known/ucp`, endpoint MCP somente leitura, cache `ETag/304`, `ProductGroup` JSON-LD e checagem de erros de preço 10x.
> 2. **Validador web local gratuito:** Cole ou envie seu feed JSON para pegar erros de digitação de 10x, specs faltando e diferença entre o feed e a página de produto.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Abra http://127.0.0.1:8088/linter no navegador
```

### Compradores e assistentes de compra
- **Fatos separados de propaganda:** Cada especificação sai marcada via `W3C PROV-O` como **verificada pelo fabricante**, **declarada pela loja**, **conflitante** ou **desconhecida**.
- **Filtro contra spam e grupos de reviews:** Agrupa textos promocionais duplicados (`SimHash` + `MinHashLSH`) e sinaliza ondas coordenadas de avaliações falsas com grafos (`NetworkX`).
- **Metade do dobro e custo total parcelado:** Analisa 30 dias de histórico, detecta aumentos artificiais nos 60–90 dias anteriores a promoções (`detect_fake_discount`) e calcula o custo real final somando frete e juros de parcelamento (`calculate_total_landed_cost`).
- **Recibo assinado:** Assinatura opcional `Ed25519` gravando preço exato, loja, variação e horário da checagem.

---

## Instalação e conexão MCP

```bash
# Instalar como Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Ou instalar CLI e servidor MCP globalmente via uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) e Claude Desktop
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

### As 7 ferramentas MCP (`MIOU-Safe-v1`)

| Ferramenta | `readOnlyHint` | `openWorldHint` | O que faz |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Normalização Unicode/BiDi, sinônimos `O(n)` e leitura exata de moeda |
| `bazaar_research_market` | `true` | `true` | Pesquisa de 30 dias, deduplicação anti-slop e faixa `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Erros 10x, specs ausentes, promessas vagas e validade do preço |
| `bazaar_verify_offer_evidence` | `true` | `true` | Reconciliação `W3C PROV-O` + recibo assinado `Ed25519` |
| `bazaar_assess_regret` | `true` | `false` | Avaliação de 30 dias: comprar agora ou esperar cair |
| `bazaar_catalog_search` | `true` | `false` | Busca em catálogo via plugins `ICatalogProvider` |
| `bazaar_create_checkout_link` | `false` | `false` | Link idempotente de checkout sem cobrança automática |

---

## Benchmarks e memória

Medido offline em Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Caminho / Limite | Medido (p95) | Teto | Resultado |
| :--- | :---: | :---: | :---: |
| Normalização de consulta + moeda | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 docs) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Confiança bayesiana de lojista (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Assinatura e validação `Ed25519` | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Lint determinístico de feed com 100 itens | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Armazenamento compacto (10M eventos/ano simulados) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Adicionando o pacote Português (`locales/pt-BR/`)

O pacote base já traz `en` e `fa`. Para adicionar o pacote completo de português do Brasil (`locales/pt-BR/`, com regras de `BRL/R$`, sinônimos e padrões de spam) sem alterar código Python, siga [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md).

### Documentação e esquemas
- **Arquitetura:** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **Guia MCP e UCP:** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Esquemas e segurança:** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
