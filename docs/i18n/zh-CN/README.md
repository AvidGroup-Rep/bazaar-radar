<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**面向 AI 购物代理与电商网站的确定性商业智能引擎 —— 无需 LLM API 密钥，核心路径低于 5 毫秒。**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#为什么要做-bazaar-radar)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · **简体中文** · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## 为什么要做 Bazaar Radar

把通用大模型直接接到商品 Feed 或电商页面上，第一小时就会撞上三类硬伤：

- **少打或多打一个零就会毁掉价格体系：** 30 美元的充电头被标成 300 美元，或 500g 包装悄悄缩水成 420g 但售价不变，模型依然会把它当成“超值好价”。
- **水军刷评和软文通稿很容易骗过提示词：** 一小时内涌入二十条五星好评，或同一篇赞助稿被复制到十五个博客，在模型眼里看起来就是真实口碑。
- **SKU 错配与假货参数无人拦截：** 30ml 精华和 50ml 被合并成同款，或者标称 20,000mAh 却只有 110g 的充电宝毫无预警地通过审核。

**Bazaar Radar 用 Python 3.12+ 以 100% 确定性逻辑解决这些问题。** 核心路径耗时 **< 5 ms**，不读取浏览器 Cookie，每次跳转强制执行 `SSRF` 防护，且**不需要任何额外 LLM API 密钥**（推理直接交给你的宿主模型）。

## 核心特性（`v0.7.0`）
- **双协议商品 Feed 校验（`Google UCP + OpenAI/Stripe ACP 2026`）与一键 WooCommerce 插件：** 同时适配 Google Gemini 与 ChatGPT Shopping，插件内置 `Transient + ETag/304` 缓存的 `/acp-feed` 与 `/llms.txt`、可选 `robots.txt` 爬虫治理和后台 GEO 体检，**对前台顾客访问零性能损耗**。
- **电商 SEO 与 GEO 审计套件（`bazaar_audit_seo_geo` + `seo-audit`，`< 0.5 ms`）：** 区分 AI 搜索与模型训练爬虫、识别筛选参数 URL 膨胀（`Facet Bloat`）、同质化内耗（`Cannibalization`）、缺货页权重（`OOS`）、GEO 引用就绪度评分（`0–100`）并校验 `/llms.txt`。
- **带规格硬否决的商品对齐（`Spec-Veto ER`）：** 支持 `GTIN/MPN` 精确分桶与硬规格否决（`30ml != 50ml`、`2件装 != 4件装`、`128GB != 256GB`），仅把 2–5% 真正模糊的样本交给 LLM 复核。
- **`GS1 / GTIN` 校验 + `Open Beauty, Food & Products Facts` 自动路由：** `< 0.01 ms` 数学校验条码并过滤店内称重码，按类目免密钥自动拉取品牌与成分数据。
- **单位价格换算与缩水通胀检测（`Shrinkflation`）：** 统一换算每 `100g / 100ml / 1件` 价格，识别隐性减量涨价。
- **假货、翻新与物理常识护栏：** 识别标题写“原装”正文藏“高仿/无盒”的矛盾，以及违背物理常识的参数。
- **声明式兼容性规则（`bazaar_check_compatibility`）：** `< 0.05 ms` 检测数码配件（`E-Marker`、`PPS`、不含充电头）与护肤成分冲突（视黄醇 + `AHA/BHA`）。
- **9 个 MCP 工具 + `Ed25519` 签名回执与 `Google AP2` 授权草案：** 密码学锁定价格上限与有效期，绝不自动扣款。
- **免 API 搜索（`SearXNG / ddgs`）、`BM25` 降噪（`0.43 ms`）与 `HTTP/2` 多格式校验：** `0.15 ms` 统一提取 `JSON-LD`、`Microdata` 与 `OpenGraph`，裁剪约 78% 网页噪音，结合 RSS 与 YouTube 字幕过滤水军评论并识别 60–90 天假促销。
- **单机进程内库模式、官方连接器与 Google Schema 每周同步：** 直接在 FastAPI/Taskiq 进程内运行（`< 10 MB` 内存、`Zero-Bias` 零偏见排序、`AIMD` 抓取频率控制），内置 Shopify/WooCommerce 适配器。

## 快速开始
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

完整的 MCP 配置、基准测试与 Schema 说明请参阅 [英文主 README](../../../README.md)。
