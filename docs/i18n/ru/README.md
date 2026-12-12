<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Быстрый детерминированный движок торговой аналитики для ИИ-агентов и интернет-магазинов — без ключей API к LLM, быстрее 5 мс.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#зачем-нужен-bazaar-radar)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · **Русский** · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Зачем нужен Bazaar Radar

Если подключить обычную LLM напрямую к товарным фидам или карточкам магазинов, в первый же час всплывают одни и те же проблемы:

- **Один лишний ноль ломает каталог:** зарядка за `$30` попадает в фид за `$300`, а пачка `500 г` незаметно худеет до `420 г` по прежней цене — но модель всё равно называет это «выгодной сделкой».
- **Накрученные отзывы и рекламные статьи вводят модель в заблуждение:** двадцать пятёрок за час или один заказной обзор на пятнадцати сайтах выглядят как реальный консенсус покупателей.
- **Ошибки склейки вариантов и подделки:** сыворотка `30 мл` склеивается с `50 мл`, а пауэрбанк `20 000 мАч` весом `110 г` проходит без единого предупреждения.

**Bazaar Radar решает эти задачи детерминированно на Python 3.12+.** Основные функции укладываются в **< 5 мс**, не читают куки браузера, проверяют `SSRF` на каждом редиректе и **не требуют сторонних LLM API-ключей** — рассуждения выполняет ваша основная модель-хост.

## Главные возможности (`v0.7.0`)
- **Двойная проверка фидов (`Google UCP + OpenAI/Stripe ACP 2026`) и плагин WooCommerce в 1 клик:** готовит магазин сразу для Google Gemini и ChatGPT Shopping — `/acp-feed` и `/llms.txt` с кешем `Transient + ETag/304`, опциональным управлением `robots.txt` и GEO-аудитом в админке (нулевая нагрузка на витрину для покупателей).
- **SEO и GEO аудит интернет-магазина (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 мс`):** проверяет `robots.txt` (поисковые ИИ-боты отдельно от обучающих), раздувание фасетных URL, каннибализацию, страницы без остатка (`OOS`), оценку GEO (`0–100`) и `/llms.txt`.
- **Склейка карточек с жёстким вето характеристик (`Spec-Veto ER`):** точный блокинг по `GTIN/MPN` и запрет склейки разных объёмов, оттенков и комплектов (`30ml != 50ml`, `2-pack != 4-pack`).
- **Проверка `GS1 / GTIN` и мост к `Open Beauty, Food & Products Facts`:** математическая проверка штрихкодов за `< 0.01 мс`, фильтрация внутренних весовых кодов и автообогащение бренда/состава без API-ключей.
- **Цена за единицу и детектор шринкфляции (`Shrinkflation`):** приводит цены к `100 г / 100 мл / 1 шт` и ловит скрытое уменьшение упаковки.
- **Защита от подделок и физически невозможных характеристик:** выявляет противоречия («Оригинал» в заголовке vs «Grade A / без коробки» в описании) и аномально низкую цену.
- **Правила совместимости (`bazaar_check_compatibility`):** проверки за `< 0.05 мс` для электроники (`E-Marker`, `PPS`, отсутствие адаптера) и косметики (`Retinol + AHA/BHA`).
- **9 MCP-инструментов + подписи `Ed25519` и черновики мандатов `Google AP2`:** криптографическая фиксация цены и срока действия без автосписания средств.
- **Поиск без API (`SearXNG / ddgs`), `BM25`-фильтр (`0.43 мс`) и `HTTP/2`-проверка страниц:** извлекает `JSON-LD`, `Microdata` и `OpenGraph` за `0.15 мс`, убирает ~78% шума страниц, собирает RSS и субтитры YouTube, отсекает заказные статьи и фальшивые скидки (60–90 дней).
- **Встроенный режим библиотеки, коннекторы и еженедельный контроль Schema.org:** работает in-process в FastAPI/Taskiq (`< 10 MB` RAM, `AIMD Recrawl`, `Zero-Bias` ранжирование) и поддерживает адаптеры Shopify/WooCommerce.

## Быстрый старт
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Полная документация, конфигурации MCP и бенчмарки доступны в [английской версии README](../../../README.md).
