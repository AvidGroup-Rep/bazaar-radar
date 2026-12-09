<div align="center">

# Bazaar Radar

**确定性电商智能工具箱：刷单与软文过滤、商家 Feed 质检、可扩展紧凑学习记忆（默认 `<= 100 MB`），以及 `UCP-over-MCP` 服务。**

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#bazaar-radar-解决什么问题)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#性能与内存基准)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#性能与内存基准)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · **简体中文** · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Bazaar Radar 解决什么问题

把通用大语言模型直接接到电商搜索或原始商品目录上，第一天就会碰到三个老问题：

1. **口语化价格和规格解析出错：** 用户通常会搜 *"300块以内 Type-C 快充充电宝"* 或 *"under $49 65W charger"*。纯 Prompt 经常搞混币种、把功率（W）和容量（mAh）混为一谈，甚至漏掉一个数量级。
2. **铺天盖地的软文和刷单好评：** 同一篇推广稿发在十几个博客上，或者一小时内集中刷出二十条五星好评，普通聊天机器人会误以为是真实口碑。
3. **残缺或错价的商家 Feed：** 多打一个零就会把 200 元标成 2000 元，Feed 价格和结算页不一致，或者缺了功率、容量、保修等关键参数。

Bazaar Radar 用 Python 3.12+ 提供了**完全确定性的处理层**：核心热路径全部控制在 5 ms 以内，绝不读取浏览器 Cookie，每次重定向都经过 fail-closed 的 `SSRFGuard` 校验；默认存储体积控制在 **100 MB 以内**，需要随数据持续增长时也支持通过 `StorageLimits.unlimited()` 放开上限。

> [!IMPORTANT]
> **宿主模型原生架构 — <mark>无需任何内置 LLM API Key</mark>**
>
> 当你在 Antigravity、Claude、Codex 或 Cursor 中把 Bazaar Radar 作为 MCP 服务或 Agent Skill 使用时，**推理本来就由宿主模型完成**。在 MCP 工具内部再套一层大模型，只会让 Token 费用翻倍、延迟拉长好几秒，还会破坏 `uvx` 零配置启动。Bazaar Radar 保持纯本地、确定性、毫秒级响应；如果你在独立 CLI 中需要摘要能力，也预留了可选的 `ILlmRouter` 接口。

---

## 适用人群与用法

### 独立站与 WooCommerce 商家

> [!TIP]
> **无需写代码，两种方式让 AI 购物助手准确读取你的店铺：**
> 1. **一键安装 WooCommerce 插件（`8 KB` 压缩包）：** 从 [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) 下载 `bazaar-radar-woocommerce.zip`，在 WordPress 后台上传启用即可自动暴露 `/.well-known/ucp`、只读 MCP 端点、`ETag/304` 缓存、`ProductGroup` JSON-LD，以及后台 10 倍错价自检。
> 2. **免费本地 Web 质检工具：** 粘贴或上传 JSON 商品 Feed，几秒内找出 10 倍错价、缺失参数和线上落地页价差。

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# 在浏览器打开 http://127.0.0.1:8088/linter
```

### 消费者与导购 Agent
- **区分事实与宣传话术：** 按 `W3C PROV-O` 标准把每项参数明确标注为**厂商已核验**、**卖家单方宣称**、**存在冲突**或**未知**。
- **过滤重复软文与刷单团伙：** 用 `SimHash` + `MinHashLSH` 折叠同源推广文，并用 `NetworkX` 图分析识别集中刷评。
- **比价防坑与真实到手价：** 分析 30 天价格位置，识别大促前 60–90 天先涨后降的假折扣（`detect_fake_discount`），并计算含运费与分期手续费的真实到手总价（`calculate_total_landed_cost`）。
- **可验证决策回执：** 可选生成 `Ed25519` 数字签名回执，固化推荐时的价格、规格、商家与核验时间。

---

## 安装与 MCP 配置

```bash
# 作为 Agent Skill 安装（支持 Antigravity、Claude Code、Codex、Cursor、Gemini CLI）
npx skills add AvidGroup-Rep/bazaar-radar

# 或使用 uv 全局安装 CLI 与 MCP 服务
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity（`mcp_config.json`）与 Claude Desktop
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

### 全部 7 个标准 MCP 工具（`MIOU-Safe-v1`）

| 工具名 | `readOnlyHint` | `openWorldHint` | 作用 |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi 规范化、`O(n)` 同义词展开与精确货币解析 |
| `bazaar_research_market` | `true` | `true` | 30 天多源市场调研、去软文与高优先级 `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | 10 倍错价、缺失必填参数、模糊宣传与价格时效检查 |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` 证据核对 + `Ed25519` 签名回执 |
| `bazaar_assess_regret` | `true` | `false` | 基于 30 天价格分布的“现在买还是等等”判断 |
| `bazaar_catalog_search` | `true` | `false` | 通过已注册的 `ICatalogProvider` 插件检索商品目录 |
| `bazaar_create_checkout_link` | `false` | `false` | 生成幂等下单链接（绝不自动扣款） |

---

## 性能与内存基准

Python 3.12 离线实测（`uv run pytest tests/benchmarks/test_storage_ceiling.py`）：

| 路径 / 存储约束 | 实测 (p95) | 硬性上限 | 结果 |
| :--- | :---: | :---: | :---: |
| 查询规范化 + 货币解析 | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 反软文 `SimHash` + `MinHashLSH`（20 篇文档） | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 商家贝叶斯信誉更新（`O(1)`） | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519` 回执签名 + 验签 | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 100 条商品 Feed 质检 | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 紧凑存储占用（模拟年均 1000 万条事件） | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## 添加中文语言包（`locales/zh-CN/`）

核心包内置 `en` 与 `fa`。无需修改任何 Python 核心代码，按 [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md) 添加 5 个标准配置文件，30 分钟内即可完成中文语言包（含人民币 `CNY/¥`、千/万换算、同义词与刷评规则）。

### 文档与 Schema
- **系统架构：** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **MCP 与 UCP 指南：** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Schema 与安全：** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
