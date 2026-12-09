<div align="center">

# Bazaar Radar

**Детерминированный движок для e-commerce-аналитики: фильтр заказных отзывов и SEO-шума, валидатор товарных фидов, обучаемая память до `100 МБ` и сервер `UCP-over-MCP`.**

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#зачем-нужен-bazaar-radar)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#бенчмарки-и-бюджет-памяти)
[![Memory](https://img.shields.io/badge/storage_cap-%3C%3D_100_MB-7c3aed?style=flat-square)](#бенчмарки-и-бюджет-памяти)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · **Русский** · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Зачем нужен Bazaar Radar

Если подключить обычную языковую модель напрямую к товарным запросам или сырым фидам магазинов, три проблемы всплывают в первый же день:

1. **Ошибки с разговорными ценами и характеристиками.** Покупатель пишет *«быстрая зарядка Type-C до 4000 руб»* или *«пауэрбанк с быстрой зарядкой до $49»*. Сырой промпт регулярно путает валюты, ватты с ёмкостью батареи и теряет разряды при пересчёте.
2. **Заказные обзоры и накрученные отзывы.** Один и тот же рекламный текст на пятнадцати сайтах или двадцать пятёрок, оставленных за один час, для обычного чат-бота выглядят как реальный опыт покупателей.
3. **Битые товарные фиды.** Лишний ноль превращает зарядку за 3 000 в 30 000, цена в фиде расходится с карточкой на сайте, а обязательные параметры вроде мощности или гарантии просто не заполнены.

Bazaar Radar закрывает эти задачи **детерминированным кодом** на Python 3.12+. Критические пути укладываются в 5 мс, куки браузера не читаются, защита `SSRFGuard` срабатывает на каждом редиректе, а база обучаемой памяти жёстко ограничена **100 МБ**.

> [!IMPORTANT]
> **Нативная работа с моделью хоста — <mark>ни одного внешнего API-ключа LLM</mark>**
>
> Когда Bazaar Radar работает как MCP-сервер или Agent Skill внутри Antigravity, Claude, Codex или Cursor, **рассуждениями уже занимается ваша основная модель**. Вызов ещё одной LLM внутри MCP-инструмента удваивает расход токенов, добавляет секунды задержки и ломает запуск одной командой через `uvx`. Поэтому ядро остаётся локальным, предсказуемым и мгновенным; опциональный порт `ILlmRouter` открыт только для тех, кому нужна суммаризация из CLI.

---

## Кому и как это полезно

### Владельцам магазинов и WooCommerce

> [!TIP]
> **Два способа без кода сделать каталог понятным для AI-ассистентов покупок:**
> 1. **Плагин для WooCommerce в один клик (архив `8 КБ`):** скачайте `bazaar-radar-woocommerce.zip` со страницы [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) и загрузите в админке WordPress. Магазин сразу получает `/.well-known/ucp`, read-only точку MCP, кэширование каталога `ETag/304`, разметку `ProductGroup` JSON-LD и встроенную проверку 10-кратных ошибок в ценах.
> 2. **Бесплатный локальный веб-линтер:** загрузите JSON-фид и за пару секунд найдите ценовые выбросы, пропущенные характеристики и расхождения с живой страницей товара.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Откройте http://127.0.0.1:8088/linter в браузере
```

### Покупателям и шопинг-агентам
- **Отделение фактов от маркетинга:** каждое утверждение о товаре маркируется по стандарту `W3C PROV-O` — подтверждено производителем, заявлено продавцом, противоречиво или неизвестно.
- **Очистка от рекламного шума и ферм отзывов:** дублирующиеся промо-тексты схлопываются через `SimHash` и `MinHashLSH`, а синхронные всплески накрученных отзывов выявляются графовым анализом (`NetworkX`).
- **Проверка «брать сейчас или подождать» и фиктивных скидок:** анализирует 30-дневную историю цены, ловит искусственную наценку за 60–90 дней до распродажи (`detect_fake_discount`) и считает реальную итоговую стоимость с доставкой и комиссией рассрочки (`calculate_total_landed_cost`).
- **Криптографическая квитанция решения:** подпись `Ed25519` фиксирует точную цену, продавца, вариант и время проверки.

---

## Установка и подключение к MCP

```bash
# Установка как Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Или глобальная установка CLI и MCP-сервера через uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Конфигурация для Google Antigravity (`mcp_config.json`) и Claude Desktop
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

### 7 стандартных MCP-инструментов (`MIOU-Safe-v1`)

| Инструмент | `readOnlyHint` | `openWorldHint` | Назначение |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Нормализация Unicode/BiDi, синонимы за `O(n)` и точный разбор валют |
| `bazaar_research_market` | `true` | `true` | 30-дневный сбор сигналов, анти-спам дедупликация и `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Поиск 10x ценовых ошибок, пропущенных характеристик и устаревших цен |
| `bazaar_verify_offer_evidence` | `true` | `true` | Сверка `W3C PROV-O` и подпись квитанции `Ed25519` |
| `bazaar_assess_regret` | `true` | `false` | Оценка «покупать сейчас или ждать снижения» по 30-дневному окну |
| `bazaar_catalog_search` | `true` | `false` | Поиск по каталогу через подключённые плагины `ICatalogProvider` |
| `bazaar_create_checkout_link` | `false` | `false` | Идемпотентная ссылка на оформление без автосписания |

---

## Бенчмарки и бюджет памяти

Измерено локально на Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Операция / Лимит | Факт (p95) | Порог | Статус |
| :--- | :---: | :---: | :---: |
| Нормализация запроса + разбор валюты | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Анти-спам `SimHash` + `MinHashLSH` (20 документов) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Байесовское обновление доверия продавцу (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Подпись + проверка квитанции `Ed25519` | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Проверка фида из 100 товаров | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Межсайтовая сигнатура товара (`extract_entity_signature`) | $\color{#0284c7}{\textsf{0.018 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Объём компактной памяти (симуляция 10 млн событий в год) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Добавление русского языкового пакета (`locales/ru/`)

В дистрибутив встроены пакеты `en` и `fa`. Добавить полноценный русский пакет (`locales/ru/`) можно меньше чем за 30 минут **без правок в Python-коде**: достаточно положить 5 валидируемых файлов по инструкции [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md) и прогнать тесты локалей.

### Документация и схемы
- **Архитектура:** [English](../en/architecture.md) · [فارسی](../fa/architecture.md)
- **Руководство по MCP и UCP:** [English](../en/mcp-guide.md) · [فارسی](../fa/mcp-guide.md)
- **Схемы и безопасность:** [JSON-схемы](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
