<div align="center" dir="ltr">

![بنر بازار رادار](docs/assets/banner-fa.jpg)

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#چرا-بازار-رادار-را-ساختیم)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#بنچمارک-سرعت-و-حافظه)
[![Protocols](https://img.shields.io/badge/protocols-UCP_%2B_ACP_%2B_AP2_%2B_MCP-7c3aed?style=flat-square)](#بازار-رادار-دقیقاً-چه-کارهایی-انجام-می‌دهد)
[![Google Schema Sync](https://img.shields.io/badge/Google_Schema-Auto_Synced_Weekly-ea580c?style=flat-square)](#به‌روزرسانی-خودکار-اسکیماهای-گوگل)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](packages/woocommerce-plugin/)
[![Glama MCP](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar/badges/score.svg)](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar)

</div>

<div dir="rtl">

# بازار رادار (`Bazaar Radar`)

**ابزار سریع و قطعی هوش خرید برای ایجنت‌های هوش مصنوعی و فروشگاه‌های آنلاین — بدون نیاز به کلید API مدل زبانی، با سرعت زیر ۵ میلی‌ثانیه.**

زبان‌ها: [English](README.md) · **فارسی** · [العربية](docs/i18n/ar/README.md) · [Türkçe](docs/i18n/tr/README.md) · [Русский](docs/i18n/ru/README.md) · [हिन्दी](docs/i18n/hi/README.md) · [Español](docs/i18n/es/README.md) · [Português (BR)](docs/i18n/pt-BR/README.md) · [Indonesia](docs/i18n/id/README.md) · [简体中文](docs/i18n/zh-CN/README.md) · [Deutsch](docs/i18n/de/README.md) · [Français](docs/i18n/fr/README.md)

---

## چرا بازار رادار را ساختیم؟

اگر یک مدل هوش مصنوعی معمولی را مستقیم به کاتالوگ فروشگاه‌ها یا جستجوی خرید وصل کنید، همان ساعت اول با چند مشکل واقعی و پرهزینه روبه‌رو می‌شوید:

- **یک صفرِ جابه‌جا کل قیمت‌ها را خراب می‌کند:** شارژر ۳۰۰ هزار تومانی به‌خاطر اشتباه ریال و تومان ۳ میلیون ثبت می‌شود، یا یک بسته ۵۰۰ گرمی بی‌سروصدا ۴۲۰ گرم شده ولی قیمتش ثابت مانده و چت‌بات هنوز آن را «خوش‌قیمت» معرفی می‌کند.
- **رپورتاژهای کپی‌شده و نظرات ساختگی مدل را فریب می‌دهند:** بیست نظر ۵ ستاره که ظرف یک ساعت ثبت شده یا یک متن تبلیغاتی که عیناً در پانزده سایت تکرار شده، از نگاه مدل زبانی شبیه تجربه واقعی خریداران است.
- **ادغام اشتباه واریانت‌ها و کالاهای فیک اعتماد کاربر را می‌شکند:** کرم ۳۰ میل با ۵۰ میل یا پک ۲ تایی با تکی مقایسه می‌شود، یا پاوربانک ۲۰ هزار میلی‌آمپر با وزن غیرممکن ۱۱۰ گرم بدون هیچ هشداری به کاربر پیشنهاد داده می‌شود.

**بازار رادار تمام این کارها را به‌صورت کاملاً قطعی در پایتون <code dir="ltr">3.12+</code> انجام می‌دهد.** مسیرهای اصلی زیر **۵ میلی‌ثانیه** اجرا می‌شوند، هیچ کوکی مرورگری خوانده نمی‌شود، روی تک‌تک ریدایرکت‌ها گارد <code dir="ltr">SSRF</code> فعال است و حافظه یادگیرنده <code dir="ltr">SQLite</code> آن به‌طور پیش‌فرض زیر **۱۰۰ مگابایت** می‌ماند (یا با <code dir="ltr">StorageLimits.unlimited()</code> همراه با رشد داده‌ها بزرگ می‌شود).

</div>

> [!IMPORTANT]
> **بدون نیاز به هیچ کلید API یا LLM داخلی (<mark>Zero LLM API Keys</mark>)**
>
> وقتی بازار رادار را به‌عنوان سرور <code dir="ltr">MCP</code> یا <code dir="ltr">Agent Skill</code> به <span dir="ltr">Antigravity</span>، <span dir="ltr">Claude</span>، <span dir="ltr">Codex</span> یا <span dir="ltr">Cursor</span> وصل می‌کنید، خود مدل میزبان کار استدلال را انجام می‌دهد. صدا زدن یک مدل هوش مصنوعی دوم داخل ابزار فقط هزینه توکن را دو برابر می‌کند، چند ثانیه تأخیر می‌سازد و اجرای فوری با <code dir="ltr">uvx</code> را از کار می‌اندازد. بازار رادار محلی، قطعی و آنی کار می‌کند و پورت اختیاری <code dir="ltr">ILlmRouter</code> را فقط برای زمانی که در <code dir="ltr">CLI</code> خلاصه‌سازی بخواهید باز گذاشته است.

<div dir="rtl">

---

## بازار رادار دقیقاً چه کارهایی انجام می‌دهد؟

### ۱. برای مدیران فروشگاه‌ها (بدون کوچک‌ترین افت سرعت روی سایت)

</div>

> [!TIP]
> **فروشگاه خود را در کمتر از یک دقیقه برای هر دو اکوسیستم <span dir="ltr">Google Gemini (UCP)</span> و <span dir="ltr">ChatGPT Shopping (ACP)</span> خوانا کنید:**
> 1. **پلاگین ۱-کلیکه ووکامرس (<code dir="ltr">9.8 KB</code>):** فایل <code dir="ltr">bazaar-radar-woocommerce.zip</code> را از [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) دانلود و در پیشخوان وردپرس نصب کنید. فروشگاه شما فوراً مسیر <code dir="ltr">/.well-known/ucp</code>، سرور <code dir="ltr">MCP</code> فقط‌خواندنی، **فید آماده <span dir="ltr">OpenAI ACP</span> (<code dir="ltr">/wp-json/bazaar-radar/v1/acp-feed</code>) با کش ۵ دقیقه‌ای <code dir="ltr">Transient</code> و <code dir="ltr">ETag/304</code>**، اسکیمای <code dir="ltr">ProductGroup</code> گوگل و معاینه‌فنی سلامت ادمین را فعال می‌کند. **هیچ کوئری اضافه‌ای روی صفحات مشتری اجرا نمی‌شود و درخواست‌های تکراری ایجنت‌ها صفر فشار روی دیتابیس می‌آورند.**
> 2. **معاینه‌فنی دوگانه فید (<code dir="ltr">UCP + ACP</code>):** خطای ۱۰ و ۱۰۰ برابری ارز، عنوان‌های بالای ۱۵۰ کاراکتر، برندهای نامعتبر (<code dir="ltr">N/A</code>)، بارکدهای غلط و اختلاف قیمت فید با صفحه خرید را قبل از انتشار شکار کنید.

<div dir="ltr">

```bash
# معاینه‌فنی فید بر اساس هر دو استاندارد Google UCP و OpenAI/Stripe ACP 2026
uvx bazaar-radar lint feed.json --lang fa --spec both --fail-on-error

# اجرای رابط وب معاینه‌فنی محلی در http://127.0.0.1:8088/linter
uvx bazaar-radar serve --host 127.0.0.1 --port 8088
```

</div>

<div dir="rtl">

### ۲. برای ایجنت‌های خرید، مارکت‌پلیس‌ها و تیم‌های کاتالوگ
- **<mark>تطبیق‌دهنده کالا با وتوی سخت مشخصات</mark> (<code dir="ltr">Spec-Veto ER</code> · زیر ۰.۲ میلی‌ثانیه):** محصولات یکسان در سایت‌های مختلف را با <code dir="ltr">GTIN/MPN</code> ادغام می‌کند و با وتوی سخت مانع ادغام اشتباه واریانت‌ها (<code dir="ltr">30ml ≠ 50ml</code>، کد رنگ آرایشی، پک ۲ تایی ≠ ۴ تایی، <code dir="ltr">128GB ≠ 256GB</code>) می‌شود — بدون اینکه شبکه <code dir="ltr">5G</code> گوشی را با ۵ گرم اشتباه بگیرد! فقط ۲ تا ۵ درصد موارد واقعاً مبهم برای بررسی به LLM ارجاع می‌شوند.
- **<mark>اعتبارسنجی <code dir="ltr">GS1 / GTIN</code> + پل <span dir="ltr">Open Beauty & Food Facts</span></mark>:** چک‌دیجیت بارکدهای <code dir="ltr">GTIN-8/12/13/14</code> را زیر ۰.۰۱ میلی‌ثانیه راستی‌آزمایی می‌کند، لینک‌های <code dir="ltr">GS1 Digital Link</code> را می‌خواند و در صورت نیاز ترکیبات و آلرژن‌های آرایشی/غذایی را با کش محلی از دیتاست‌های آزاد جهانی می‌گیرد.
- **<mark>نرمال‌ساز قیمت واحد و شکارچی کم‌فروشی (<code dir="ltr">Shrinkflation</code>)</mark>:** حجم و وزن فارسی/انگلیسی (<code dir="ltr">3 x 50ml</code>، <code dir="ltr">1.2 کیلوگرم</code>، <code dir="ltr">بسته ۴ عددی</code>) را به قیمت واحد استاندارد (هر ۱۰۰ گرم / ۱۰۰ میل / عدد / متر) تبدیل می‌کند و کوچک‌شدن پنهان بسته‌بندی را لو می‌دهد.
- **<mark>رادار کالای فیک، ریپک و تناقض فیزیکی</mark>:** تضاد عنوان «اصلی» با توضیحات «های‌کپی / گرید A / بدون جعبه»، کف قیمت غیرعادی برندها و مشخصات غیرممکن فیزیکی (مثل پاوربانک ۲۰ هزار با وزن ۱۱۰ گرم) را در `< 0.2 ms` مشخص می‌کند.
- **<mark>قواعد سازگاری الکترونیک و پوستی (<code dir="ltr">bazaar_check_compatibility</code>)</mark>:** در زیر ۰.۰۵ میلی‌ثانیه تداخل‌های تخصصی مثل نیاز شارژر بالای ۶۰ وات به کابل <code dir="ltr">E-Marker</code>، نیاز سامسونگ ۴۵ وات به <code dir="ltr">PPS</code>، نبود آداپتور در جعبه گوشی و تداخل رتینول با اسیدهای <code dir="ltr">AHA/BHA</code> را هشدار می‌دهد.
- **<mark>ضد رپورتاژ، حذف نظرات بی‌محتوا و تشخیص تخفیف صوری</mark>:** رپورتاژهای تکراری را با <code dir="ltr">SimHash + MinHashLSH</code> جمع می‌کند، حلقه‌های نظر جعلی را با <code dir="ltr">NetworkX</code> می‌گیرد، نظرات بی‌اطلاعات را پیش از ارسال به LLM حذف می‌کند، قیمت‌سازی ۶۰ تا ۹۰ روزه پیش از حراج را لو می‌دهد و **قیمت تمام‌شده واقعی (`Total Landed Cost`)** را حساب می‌کند.
- **<mark>رسید امضاشده <code dir="ltr">Ed25519</code> و پیش‌نویس حکم خرید <span dir="ltr">Google AP2</span></mark>:** برای هر پیشنهاد، رسید <code dir="ltr">SignedDecisionReceipt</code> (`W3C PROV-O`) و در صورت نیاز <code dir="ltr">PurchaseMandateDraft</code> (`AP2-Mandate-Draft-v1`) با سقف قیمت، هش SKU و تاریخ انقضا صادر و رمزنگاری می‌کند.

---

## نصب سریع (مستقیم از PyPI یا Agent Skill)

بازار رادار روی **PyPI** منتشر شده و پک‌های زبان (`en` و `fa`) داخل خود پکیج قرار دارند:

</div>

<div dir="ltr">

```bash
# اجرای فوری بدون نصب دائمی با uvx
uvx bazaar-radar normalize "شارژر ۶۵ وات زیر ۲.۵ میلیون تومان" --lang fa

# یا نصب به‌عنوان کتابخانه پایتون و CLI
pip install bazaar-radar

# یا نصب به‌عنوان Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar
```

</div>

<div dir="rtl">

---

## اتصال سرور MCP (`MIOU-Safe-v1`)

بازار رادار **۸ ابزار استاندارد و برچسب‌گذاری‌شده MCP** به‌همراه <code dir="ltr">GET /.well-known/ucp</code> ارائه می‌دهد.

### تنظیم در Antigravity (`mcp_config.json`) و Claude Desktop
</div>

<div dir="ltr">

```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": ["bazaar-radar", "mcp", "--transport", "stdio"]
    }
  }
}
```

</div>

<div dir="rtl">

### تنظیم در OpenAI Codex (`~/.codex/config.toml`)
</div>

<div dir="ltr">

```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["bazaar-radar", "mcp", "--transport", "stdio"]
```

</div>

<div dir="rtl">

### جدول ۸ ابزار MCP

| ابزار | فقط‌خواندنی | دسترسی وب | کاربرد |
| ---: | :---: | :---: | ---: |
| <code dir="ltr">bazaar_normalize_query</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | اصلاح یونیکد/جهت متن، مترادف‌های محاوره‌ای و تبدیل قطعی ارز |
| <code dir="ltr">bazaar_research_market</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | پژوهش ۳۰ روزه چندمنبعی، حذف رپورتاژ و حفظ هشدارهای فوری |
| <code dir="ltr">bazaar_lint_feed</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | معاینه‌فنی دوگانه <code dir="ltr">UCP + ACP</code>، خطای ۱۰/۱۰۰ برابری ارز، مشخصات و TTL |
| <code dir="ltr">bazaar_verify_offer_evidence</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | تطبیق شواهد <code dir="ltr">W3C PROV-O</code> و صدور رسید امضاشده <code dir="ltr">Ed25519</code> |
| <code dir="ltr">bazaar_assess_regret</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | تحلیل «الان بخرم یا صبر کنم؟» بر اساس موقعیت ۳۰ روزه قیمت |
| <code dir="ltr">bazaar_check_compatibility</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | بررسی سازگاری و تداخل تخصصی الکترونیک و آرایشی-پوستی |
| <code dir="ltr">bazaar_catalog_search</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | جستجو در پلاگین‌های کاتالوگ ثبت‌شده (<code dir="ltr">ICatalogProvider</code>) |
| <code dir="ltr">bazaar_create_checkout_link</code> | <code dir="ltr">false</code> | <code dir="ltr">false</code> | ساخت لینک خرید + پیش‌نویس اختیاری <code dir="ltr">AP2 Mandate</code> (بدون برداشت خودکار) |

---

## بنچمارک سرعت و حافظه

اندازه‌گیری‌شده روی پایتون <code dir="ltr">3.12+</code> (فایل <code dir="ltr">scripts/preflight.py --bench-only</code> و <code dir="ltr">test_storage_ceiling.py</code>):

| مسیر / شاخص | زمان اندازه‌گیری‌شده | سقف مجاز | نتیجه |
| ---: | :---: | :---: | :---: |
| نرمال‌سازی کوئری فارسی و تبدیل ریال/تومان | <code dir="ltr">0.28 ms</code> | <code dir="ltr">< 2.0 ms</code> | **PASS** |
| ضد رپورتاژ <code dir="ltr">SimHash + MinHashLSH</code> (۲۰ سند) | <code dir="ltr">2.75 ms</code> | <code dir="ltr">< 5.0 ms</code> | **PASS** |
| تطبیق کالا (<code dir="ltr">Spec-Veto ER</code>) + <code dir="ltr">GS1</code> + سازگاری | <code dir="ltr">< 0.20 ms</code> | <code dir="ltr">< 1.0 ms</code> | **PASS** |
| قیمت واحد / کم‌فروشی + رادار کالای فیک | <code dir="ltr">< 0.20 ms</code> | <code dir="ltr">< 0.5 ms</code> | **PASS** |
| امضا و تأیید <code dir="ltr">Ed25519</code> (رسید و حکم <code dir="ltr">AP2</code>) | <code dir="ltr">0.19 ms</code> | <code dir="ltr">< 1.0 ms</code> | **PASS** |
| تست فشار هم‌زمان ۶۰ درخواست API/MCP | <code dir="ltr">p50 3.33 ms · 0.47 MiB</code> | صفر خطا | **PASS** |
| حافظه یادگیرنده برای ۱۰ میلیون رویداد سالانه | <code dir="ltr">< 50 MB</code> | <code dir="ltr">< 100 MB</code> | **PASS** |

---

## شخصی‌سازی دیتاست‌ها و به‌روزرسانی خودکار اسکیماهای گوگل

- **تغییر دیتاست بدون کدنویسی:** هر فروشگاه یا تیم فنی می‌تواند فایل‌های متنی داخل <code dir="ltr">locales/fa/</code> (دسته‌بندی‌ها، مترادف‌ها، برندها، الگوهای رپورتاژ و قواعد سازگاری) را ویرایش کند یا دیتاست خصوصی خود را در زمان اجرا با <code dir="ltr">register_locale_overlay()</code> تزریق کند. راهنمای کامل: [آموزش کامل شخصی‌سازی و تکامل دیتاست‌ها](docs/i18n/fa/knowledge-datasets-guide.md).
- **به‌روزرسانی خودکار اسکیماهای گوگل:** یک ورک‌فلوی هفتگی (<code dir="ltr">.github/workflows/google-schema-sync.yml</code>) تغییرات رسمی **Google Product Taxonomy** و **Schema.org** را پایش می‌کند و هنگام تغییر استانداردها، Issue آماده بررسی باز می‌کند تا معاینه‌فنی فید و پلاگین ووکامرس همیشه به‌روز بمانند.

### مستندات بیشتر
- **آموزش شخصی‌سازی دیتاست‌ها:** [فارسی](docs/i18n/fa/knowledge-datasets-guide.md) · [English](docs/i18n/en/knowledge-datasets-guide.md)
- **معماری سیستم:** [فارسی](docs/i18n/fa/architecture.md) · [English](docs/i18n/en/architecture.md)
- **راهنمای MCP و UCP:** [فارسی](docs/i18n/fa/mcp-guide.md) · [English](docs/i18n/en/mcp-guide.md)
- **معاینه‌فنی فید فروشندگان:** [فارسی](docs/i18n/fa/linter-guide.md) · [English](docs/i18n/en/linter-guide.md)
- **مغز یادگیرنده فشرده:** [فارسی](docs/i18n/fa/learning-brain.md) · [English](docs/i18n/en/learning-brain.md)

</div>
