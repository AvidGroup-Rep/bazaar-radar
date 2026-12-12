<div align="center" dir="ltr">

![بنر بازار رادار](docs/assets/banner-fa.jpg)

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#چرا-بازار-رادار-را-ساختیم)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#بنچمارک-سرعت-و-حافظه)
[![Protocols](https://img.shields.io/badge/protocols-UCP_%2B_ACP_%2B_AP2_%2B_MCP-7c3aed?style=flat-square)](#بازار-رادار-دقیقاً-چه-کارهایی-انجام-می‌دهد)
[![Google Schema Sync](https://img.shields.io/badge/Google_Schema-Auto_Synced_Weekly-ea580c?style=flat-square)](#شخصی‌سازی-دیتاست‌ها-و-به‌روزرسانی-خودکار-اسکیماهای-گوگل)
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

اگر یک مدل هوش مصنوعی معمولی را مستقیم به کاتالوگ فروشگاه‌ها یا جستجوی خرید وصل کنید، همان ساعت اول با چند خطای واقعی و پرهزینه روبه‌رو می‌شوید:

- **یک صفرِ جابه‌جا کل قیمت‌ها را خراب می‌کند:** شارژر ۳۰۰ هزار تومانی به‌خاطر اشتباه ریال و تومان ۳ میلیون ثبت می‌شود، یا بسته ۵۰۰ گرمی بی‌سروصدا ۴۲۰ گرم شده ولی قیمتش ثابت مانده و چت‌بات هنوز آن را «خوش‌قیمت» معرفی می‌کند.
- **رپورتاژهای کپی‌شده و نظرات ساختگی مدل را فریب می‌دهند:** بیست نظر ۵ ستاره ظرف یک ساعت یا یک متن تبلیغاتی کپی‌شده در پانزده سایت، از نگاه مدل زبانی شبیه تجربه واقعی خریداران است.
- **ادغام اشتباه واریانت‌ها و کالاهای فیک اعتماد کاربر را می‌شکند:** کرم ۳۰ میل با ۵۰ میل یا پک ۲ تایی با تکی مقایسه می‌شود، یا پاوربانک ۲۰ هزار میلی‌آمپر با وزن غیرممکن ۱۱۰ گرم بدون هیچ هشداری به کاربر پیشنهاد داده می‌شود.

**بازار رادار تمام این کارها را به‌صورت کاملاً قطعی در پایتون <code dir="ltr">3.12+</code> انجام می‌دهد.** مسیرهای اصلی زیر **۵ میلی‌ثانیه** اجرا می‌شوند، هیچ کوکی مرورگری خوانده نمی‌شود، روی تک‌تک ریدایرکت‌ها گارد <code dir="ltr">SSRF</code> فعال است و حافظه یادگیرنده <code dir="ltr">SQLite</code> آن به‌طور پیش‌فرض زیر **۱۰۰ مگابایت** می‌ماند (یا با <code dir="ltr">StorageLimits.unlimited()</code> بدون سقف همراه با رشد داده‌ها بزرگ می‌شود).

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
> 1. **پلاگین ۱-کلیکه ووکامرس (<code dir="ltr">~15 KB</code>):** فایل <code dir="ltr">bazaar-radar-woocommerce.zip</code> را از [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) دانلود و در پیشخوان وردپرس نصب کنید. فروشگاه شما فوراً مسیر <code dir="ltr">/.well-known/ucp</code>، سرور <code dir="ltr">MCP</code> فقط‌خواندنی (۳ ابزار)، **فید آماده <span dir="ltr">OpenAI ACP</span> (<code dir="ltr">/wp-json/bazaar-radar/v1/acp-feed</code>) با کش ۵ دقیقه‌ای <code dir="ltr">Transient</code> و <code dir="ltr">ETag/304</code>**، مسیر **<code dir="ltr">/llms.txt</code> با کش ۶ ساعته**، حاکمیت اختیاری ربات‌های AI در <code dir="ltr">robots.txt</code>، اسکیمای <code dir="ltr">Product</code> و <code dir="ltr">ProductGroup</code> گوگل ۲۰۲۶، وب‌هوک <code dir="ltr">HMAC-SHA256</code> و معاینه‌فنی سلامت + امتیاز GEO ادمین را فعال می‌کند. **هیچ کوئری اضافه‌ای روی صفحات مشتری اجرا نمی‌شود و درخواست‌های تکراری ایجنت‌ها صفر فشار روی دیتابیس می‌آورند.**
> 2. **معاینه‌فنی دوگانه فید (<code dir="ltr">UCP + ACP</code>) و ممیزی SEO/GEO:** خطای ۱۰ و ۱۰۰ برابری ارز، عنوان‌های بالای ۱۵۰ کاراکتر، برندهای نامعتبر (<code dir="ltr">N/A</code>)، بارکدهای غلط، اختلاف قیمت/برند فید با صفحه خرید و خطاهای سئوی فروشگاهی (<code dir="ltr">robots.txt</code>، فیلترها و OOS) را پیش از انتشار شکار کنید.

<div dir="ltr">

```bash
# معاینه‌فنی فید + تطبیق زنده مقصد (JSON-LD / Microdata / OpenGraph) و راستی‌آزمایی بارکد در OpenFacts
uvx bazaar-radar lint feed.json --lang fa --spec both --check-destination --check-open-facts --fail-on-error

# ممیزی قطعی سئو فروشگاهی و آمادگی استناد AI (GEO)
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt

# اجرای رابط وب معاینه‌فنی محلی در http://127.0.0.1:8088/linter
uvx bazaar-radar serve --host 127.0.0.1 --port 8088
```

</div>

<div dir="rtl">

### ۲. برای ایجنت‌های خرید، مارکت‌پلیس‌ها و تیم‌های کاتالوگ
- **<mark>تطبیق‌دهنده کالا با وتوی سخت مشخصات</mark> (<code dir="ltr">Spec-Veto ER</code> · زیر ۰.۲ میلی‌ثانیه):** محصولات یکسان در سایت‌های مختلف را با <code dir="ltr">GTIN/MPN</code> ادغام می‌کند و با وتوی سخت مانع ادغام اشتباه واریانت‌ها (<code dir="ltr">30ml ≠ 50ml</code>، کد رنگ آرایشی، پک ۲ تایی ≠ ۴ تایی، <code dir="ltr">128GB ≠ 256GB</code>) می‌شود — بدون اینکه شبکه <code dir="ltr">5G</code> گوشی را با ۵ گرم اشتباه بگیرد! فقط ۲ تا ۵ درصد موارد واقعاً مبهم برای بررسی به LLM ارجاع می‌شوند.
- **<mark>اعتبارسنجی <code dir="ltr">GS1 / GTIN</code> + پل خودکار <span dir="ltr">Open Beauty, Food & Products Facts</span></mark>:** چک‌دیجیت بارکدهای <code dir="ltr">GTIN-8/12/13/14</code> را زیر ۰.۰۱ میلی‌ثانیه راستی‌آزمایی می‌کند، بارکدهای داخلی ترازویی فروشگاه‌ها (<code dir="ltr">02/04/20–29</code>) را پیش از تماس شبکه رد می‌کند و بر اساس دسته کالا، برند و ترکیبات را به‌صورت خودکار (<code dir="ltr">lookup_gtin_auto</code> و <code dir="ltr">--check-open-facts</code>) از هر سه دیتاست آزاد جهانی می‌گیرد.
- **<mark>فچر امن <code dir="ltr">HTTP/2</code>، استخراج چندفرمته (<code dir="ltr">0.15 ms</code>) و تطبیق <code dir="ltr">Zero-LLM</code> مشخصات</mark>:** با استخر اتصال پایدار <code dir="ltr">HTTP/2</code>، ادغام درخواست‌های هم‌زمان واریانت‌ها (<code dir="ltr">Singleflight</code>)، سقف استریم <code dir="ltr">400 KB</code> و مدارقطع‌کن دامنه (<code dir="ltr">0.00 ms</code> روی <code dir="ltr">429</code> یا صفحات CAPTCHA بدون تلاش برای دور زدن چالش) صفحات را می‌خواند و هم‌زمان از <code dir="ltr">JSON-LD</code>، <code dir="ltr">Microdata</code> و <code dir="ltr">OpenGraph</code> قیمت، موجودی و تناقض مشخصات فنی (<code dir="ltr">DESTINATION_SPEC_MISMATCH</code>) را استخراج می‌کند.
- **<mark>نرمال‌ساز قیمت واحد و شکارچی کم‌فروشی (<code dir="ltr">Shrinkflation</code>)</mark>:** حجم و وزن فارسی/انگلیسی (<code dir="ltr">3 x 50ml</code>، <code dir="ltr">1.2 کیلوگرم</code>، <code dir="ltr">بسته ۴ عددی</code>) را به قیمت واحد استاندارد (هر ۱۰۰ گرم / ۱۰۰ میل / عدد / متر) تبدیل می‌کند و کوچک‌شدن پنهان بسته‌بندی را لو می‌دهد.
- **<mark>رادار کالای فیک، ریپک و تناقض فیزیکی</mark>:** تضاد عنوان «اصلی» با توضیحات «های‌کپی / گرید A / بدون جعبه»، کف قیمت غیرعادی برندها و مشخصات غیرممکن فیزیکی (مثل پاوربانک ۲۰ هزار با وزن ۱۱۰ گرم) را در <code dir="ltr">< 0.2 ms</code> مشخص می‌کند.
- **<mark>قواعد سازگاری الکترونیک و پوستی (<code dir="ltr">bazaar_check_compatibility</code>)</mark>:** در زیر ۰.۰۵ میلی‌ثانیه تداخل‌های تخصصی مثل نیاز شارژر بالای ۶۰ وات به کابل <code dir="ltr">E-Marker</code>، نیاز سامسونگ ۴۵ وات به <code dir="ltr">PPS</code>، نبود آداپتور در جعبه گوشی و تداخل رتینول با اسیدهای <code dir="ltr">AHA/BHA</code> را هشدار می‌دهد.
- **<mark>جستجوی بدون API (<code dir="ltr">SearXNG / ddgs</code>)، هرس <code dir="ltr">BM25</code> (<code dir="ltr">0.43 ms</code>) و پژوهش ۳۰ روزه ضد رپورتاژ</mark>:** با سایدکار محلی <code dir="ltr">SearXNG</code> (<code dir="ltr">ops/searxng/</code>) یا پشتیبان اختیاری <code dir="ltr">ddgs</code> در کنار RSS و زیرنویس یوتیوب منابع را پیدا می‌کند، جداول فنی را به Markdown تمیز تبدیل و حدود ۷۸٪ متن‌های اضافی صفحه را با <code dir="ltr">BM25</code> خالص پایتون هرس می‌کند، رپورتاژهای تکراری (<code dir="ltr">SimHash + MinHashLSH</code>) و حلقه‌های نظر فیک (<code dir="ltr">NetworkX</code>) را می‌گیرد و هشدارهای فوری را در <code dir="ltr">Alert Lane</code> نگه می‌دارد.
- **<mark>تحلیل پشیمانی، تخفیف صوری و <code dir="ltr">Shadow Guard</code> پس از خرید</mark>:** قیمت‌سازی ۶۰ تا ۹۰ روزه پیش از حراج را لو می‌دهد (<code dir="ltr">detect_fake_discount</code>)، **قیمت تمام‌شده واقعی (`Total Landed Cost`)** را محاسبه می‌کند و پس از خرید، در بازه لغو/مرجوعی افت قیمت ناگهانی را رصد می‌کند (<code dir="ltr">ShadowGuard</code>).
- **<mark>رتبه‌بندی بدون سوگیری (`Zero-Bias`) و گارد کاهش هزینه خزش</mark>:** پرچم تبلیغاتی یا وابستگی فروشنده دقیقاً <code dir="ltr">0.0</code> اثر روی رتبه دارد (تست‌شده با ۵۰ سناریو). ابزارهای <code dir="ltr">DomainLayoutDriftGuard</code>، <code dir="ltr">AIMD Recrawl</code> و <code dir="ltr">build_canonical_cache_key</code> هزینه خزش تکراری و تماس‌های LLM را ۶۰ تا ۸۰ درصد کم می‌کنند.
- **<mark>بسته کامل سئو فروشگاهی و GEO (<code dir="ltr">bazaar_audit_seo_geo</code> + دستور <code dir="ltr">seo-audit</code>)</mark> (<code dir="ltr">< 0.5 ms</code>):**
  - **ممیز ربات‌های AI در <code dir="ltr">robots.txt</code>:** تفکیک ربات‌های جستجوی خرید (<code dir="ltr">OAI-SearchBot</code>، <code dir="ltr">PerplexityBot</code>، <code dir="ltr">Googlebot</code>) از ربات‌های آموزش مدل (<code dir="ltr">GPTBot</code>، <code dir="ltr">Google-Extended</code>).
  - **گارد انفجار فیلترها و کالاهای ناموجود (`OOS`):** شناسایی تله‌های بودجه خزش (<code dir="ltr">?sort=</code>، ترکیب چندفیلتری)، هشدار حذف صفحات پربک‌لینک (<code dir="ltr">404</code>) و تضاد <code dir="ltr">InStock</code> صفحه با <code dir="ltr">out_of_stock</code> فید.
  - **شکارچی هم‌نوع‌خواری (`Cannibalization`):** استفاده از <code dir="ltr">Spec-Veto ER</code> + <code dir="ltr">MinHashLSH</code> برای شناسایی صفحات محصول رقیب و پیشنهاد دقیق <code dir="ltr">canonical</code>.
  - **امتیازدهی آمادگی استناد AI (`GEO 0–100`) و سرو کش‌شده <code dir="ltr">/llms.txt</code>:** ارزیابی چگالی مشخصات در ۱۰۰ کلمه اول، جدول فنی، سیاست مرجوعی/ارسال و <code dir="ltr">product_highlight</code>؛ پلاگین ووکامرس <code dir="ltr">v0.7.0</code> مسیر <code dir="ltr">/llms.txt</code> را با **کش ۶ ساعته <code dir="ltr">Transient + ETag/304</code>** بدون کوچک‌ترین افت سرعت سرو می‌کند.
- **<mark>رسید امضاشده <code dir="ltr">Ed25519</code> و پیش‌نویس حکم خرید <span dir="ltr">Google AP2</span></mark>:** برای هر پیشنهاد، رسید <code dir="ltr">SignedDecisionReceipt</code> (`W3C PROV-O`) و در صورت نیاز <code dir="ltr">PurchaseMandateDraft</code> (`AP2-Mandate-Draft-v1`) با سقف قیمت، هش SKU و تاریخ انقضا صادر و رمزنگاری می‌کند.

---

## معماری سیستم

</div>

<div dir="ltr">

```mermaid
flowchart LR
  IN["Queries · Feeds · Barcodes · URLs"] --> NORM["1. Normalizer & Identity\nBiDi · Synonyms · Decimal Money · GS1/GTIN · Spec-Veto ER"]
  NORM --> EV["2. Evidence & Safety\nFail-Closed SSRF · Anti-Slop · Review Rings · Authenticity · Compatibility"]
  EV --> REC["3. Verifier, Dual Linter & SEO/GEO\nGoogle UCP + OpenAI ACP · SEO/GEO · PROV-O + Ed25519 · AP2 Mandate"]
  REC --> MEM["4. Compact / Unlimited Brain\nWITHOUT ROWID SQLite · O(1) Bayesian Trust · 2KB LogQuantileSketch"]
  REC --> REG["5. Regret & Value Math\nBuy-Now vs Wait · 60-90d Fake Discount · Unit-Price & Shadow Guard"]
  MEM --> IFACE["6. Interfaces\nPyPI Lib · CLI · /linter UI · /.well-known/ucp · 9 MCP Tools · WooCommerce v0.7"]
  REG --> IFACE
```

</div>

<div dir="rtl">

### جدول مقایسه

| قابلیت | بازار رادار (`Apache-2.0`) | اسکرپرهای کوکی‌خوان | لایه‌های خام روی LLM |
| ---: | :---: | :---: | :---: |
| **امنیت (`MIOU-Safe-v1`، صفر کوکی مرورگر)** | **بله (تست CI)** | می‌خوانند | نامشخص |
| **لینتر دوگانه `Google UCP + OpenAI ACP 2026`** | **بله (CLI + MCP + Woo)** | خیر | خیر |
| **خطای ۱۰/۱۰۰ برابری ارز و کم‌فروشی (`Shrinkflation`)** | **بله (`< 0.1 ms`)** | خیر | مستعد توهم |
| **تطبیق `Spec-Veto ER` + `GS1/GTIN` + رادار فیک** | **بله (`< 0.2 ms`)** | خیر | هزینه توکن بالا |
| **ضد رپورتاژ و حلقه‌های نظر فیک** | **`2.75 ms / 20 docs`** | خیر | هزینه توکن بالا |
| **رسید `Ed25519` و حکم `Google AP2`** | **`0.19 ms`** | خیر | خیر |
| **رتبه‌بندی بی‌طرف (`Zero-Bias`)** | **بله (گیت ۵۰ سناریو)** | خیر | آسیب‌پذیر به پرامپت |

---

## نصب سریع (مستقیم از PyPI یا Agent Skill)

بازار رادار روی **PyPI** منتشر شده و پک‌های زبان (`en` و `fa`) داخل خود پکیج قرار دارند:

</div>

<div dir="ltr">

```bash
# اجرای فوری بدون نصب دائمی با uvx
uvx bazaar-radar normalize "شارژر ۶۵ وات زیر ۲.۵ میلیون تومان" --lang fa

# یا نصب به‌عنوان کتابخانه پایتون (حالت درون‌فرآیندی تک‌سروره) و CLI
pip install bazaar-radar

# یا نصب به‌عنوان Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar
```

</div>

<div dir="rtl">

---

## اتصال سرور MCP (`MIOU-Safe-v1`)

بازار رادار **۹ ابزار استاندارد و برچسب‌گذاری‌شده MCP** به‌همراه <code dir="ltr">GET /.well-known/ucp</code> ارائه می‌دهد.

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

### جدول ۹ ابزار MCP

| ابزار | فقط‌خواندنی | دسترسی وب | کاربرد |
| ---: | :---: | :---: | ---: |
| <code dir="ltr">bazaar_normalize_query</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | اصلاح یونیکد/جهت متن، مترادف‌های محاوره‌ای و تبدیل قطعی ارز |
| <code dir="ltr">bazaar_research_market</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | پژوهش ۳۰ روزه (RSS، وب، جستجوی بدون API <code dir="ltr">SearXNG/ddgs</code>)، هرس <code dir="ltr">BM25</code> و <code dir="ltr">Alert Lane</code> |
| <code dir="ltr">bazaar_lint_feed</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | معاینه‌فنی دوگانه <code dir="ltr">UCP + ACP</code>، خطای ۱۰/۱۰۰ برابری ارز، مشخصات و TTL |
| <code dir="ltr">bazaar_verify_offer_evidence</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | تطبیق شواهد <code dir="ltr">W3C PROV-O</code> و صدور رسید امضاشده <code dir="ltr">Ed25519</code> |
| <code dir="ltr">bazaar_assess_regret</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | تحلیل «الان بخرم یا صبر کنم؟» بر اساس موقعیت ۳۰ روزه قیمت |
| <code dir="ltr">bazaar_check_compatibility</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | بررسی سازگاری و تداخل تخصصی الکترونیک و آرایشی-پوستی |
| <code dir="ltr">bazaar_audit_seo_geo</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | ممیزی <code dir="ltr">robots.txt</code> ربات‌های AI، انفجار فیلترها، امتیاز GEO و <code dir="ltr">/llms.txt</code> |
| <code dir="ltr">bazaar_catalog_search</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | جستجو در پلاگین‌های کاتالوگ ثبت‌شده (<code dir="ltr">ICatalogProvider</code>) |
| <code dir="ltr">bazaar_create_checkout_link</code> | <code dir="ltr">false</code> | <code dir="ltr">false</code> | ساخت لینک خرید + پیش‌نویس اختیاری <code dir="ltr">AP2 Mandate</code> (بدون برداشت خودکار) |

---

## نمونه خروجی واقعی

</div>

<div dir="ltr">

```bash
uvx bazaar-radar normalize "شارژر فست شارژ تایپ سی زیر ۲.۵ میلیون تومان" --lang fa
```
```json
{
  "original_query": "شارژر فست شارژ تایپ سی زیر ۲.۵ میلیون تومان",
  "locale": "fa",
  "canonical_terms": ["fast_charging", "usb_c", "charger"],
  "extracted_money": {
    "amount_minor": 2500000,
    "currency": "IRT",
    "was_converted_from_rial": false,
    "confidence": 0.98
  }
}
```

</div>

<div dir="rtl">

---

## بنچمارک سرعت و حافظه

اندازه‌گیری‌شده روی پایتون <code dir="ltr">3.12+</code> (<code dir="ltr">scripts/preflight.py --bench-only</code> و <code dir="ltr">test_storage_ceiling.py</code>):

| مسیر / شاخص | زمان اندازه‌گیری‌شده | سقف مجاز | نتیجه |
| ---: | :---: | :---: | :---: |
| نرمال‌سازی کوئری فارسی و تبدیل ریال/تومان | <code dir="ltr">0.28 ms</code> | <code dir="ltr">< 2.0 ms</code> | **PASS** |
| ضد رپورتاژ <code dir="ltr">SimHash + MinHashLSH</code> (۲۰ سند) | <code dir="ltr">2.75 ms</code> | <code dir="ltr">< 5.0 ms</code> | **PASS** |
| تطبیق کالا (<code dir="ltr">Spec-Veto ER</code>) + <code dir="ltr">GS1</code> + سازگاری | <code dir="ltr">< 0.20 ms</code> | <code dir="ltr">< 1.0 ms</code> | **PASS** |
| قیمت واحد / کم‌فروشی + رادار کالای فیک | <code dir="ltr">< 0.20 ms</code> | <code dir="ltr">< 0.5 ms</code> | **PASS** |
| استخراج چندفرمته صفحه (<code dir="ltr">JSON-LD + Microdata + OG</code>) | <code dir="ltr">0.15 ms</code> | <code dir="ltr">< 2.0 ms</code> | **PASS** |
| هرس متن <code dir="ltr">BM25</code> خالص پایتون (~۷۸٪ حذف نویز) | <code dir="ltr">0.43 ms</code> | <code dir="ltr">< 2.0 ms</code> | **PASS** |
| امضا و تأیید <code dir="ltr">Ed25519</code> (رسید و حکم <code dir="ltr">AP2</code>) | <code dir="ltr">0.19 ms</code> | <code dir="ltr">< 1.0 ms</code> | **PASS** |
| تست فشار هم‌زمان ۶۰ درخواست API/MCP | <code dir="ltr">p50 3.33 ms · 0.47 MiB</code> | صفر خطا | **PASS** |
| حافظه یادگیرنده برای ۱۰ میلیون رویداد سالانه | <code dir="ltr">< 50 MB</code> | <code dir="ltr">< 100 MB</code> | **PASS** |

</div>

> [!NOTE]
> **حالت تک‌سروره درون‌فرآیندی (بدون نیاز به سرویس اضافه):** اگر پروژه شما با <span dir="ltr">FastAPI</span>، <span dir="ltr">Django</span> یا <span dir="ltr">Taskiq</span> نوشته شده، کافیست <code dir="ltr">bazaar_radar</code> را مستقیم به‌عنوان کتابخانه پایتون <code dir="ltr">import</code> کنید (صفر تأخیر شبکه، زیر ۱۰ مگابایت RAM به ازای هر Worker). دستور <code dir="ltr">bazaar-radar serve</code> فقط زمانی لازم است که رابط وب <code dir="ltr">/linter</code> یا سرور MCP بیرونی بخواهید.

<div dir="rtl">

---

## شخصی‌سازی دیتاست‌ها، کانکتورها و به‌روزرسانی خودکار اسکیماهای گوگل

- **شخصی‌سازی دیتاست بدون کدنویسی:** فایل‌های <code dir="ltr">locales/fa/</code> (دسته‌بندی‌ها، مترادف‌ها، برندها، الگوهای رپورتاژ و قواعد سازگاری) را ویرایش کنید یا دیتاست خصوصی خود را در زمان اجرا با <code dir="ltr">register_locale_overlay()</code> تزریق کنید. راهنمای کامل: [آموزش شخصی‌سازی دیتاست‌ها](docs/i18n/fa/knowledge-datasets-guide.md).
- **کانکتورهای رسمی و پلاگین‌های خصوصی (`Open-Core`):**
  - <code dir="ltr">WooCommerceMcpCatalogAdapter</code>، <code dir="ltr">ShopifyUcpCatalogAdapter</code> و <code dir="ltr">OpenFactsClient</code> برای اتصال مستقیم بدون اسکرپ HTML.
  - <code dir="ltr">ExternalMcpBridge</code> (غیرفعال به‌صورت پیش‌فرض) برای اتصال امن به سرورهای MCP بیرونی با Allowlist، گارد SSRF و ضدتسمیم متن.
  - ثبت پلاگین‌های اختصاصی بدون تغییر هسته از طریق <code dir="ltr">[project.entry-points."bazaar_radar.plugins"]</code>.
- **به‌روزرسانی خودکار اسکیماهای گوگل:** ورک‌فلوی هفتگی <code dir="ltr">.github/workflows/google-schema-sync.yml</code> تغییرات رسمی **Google Product Taxonomy** و **Schema.org** را پایش می‌کند و هنگام تغییر استانداردها Issue آماده بررسی می‌سازد.

### راهنماهای تخصصی
- **راهنمای سئو فروشگاهی و GEO (`v0.6.0`):** [فارسی](docs/i18n/fa/seo-geo-guide.md) · [English](docs/i18n/en/seo-geo-guide.md)
- **آموزش شخصی‌سازی دیتاست‌ها:** [فارسی](docs/i18n/fa/knowledge-datasets-guide.md) · [English](docs/i18n/en/knowledge-datasets-guide.md)
- **معماری سیستم:** [فارسی](docs/i18n/fa/architecture.md) · [English](docs/i18n/en/architecture.md)
- **راهنمای MCP و UCP:** [فارسی](docs/i18n/fa/mcp-guide.md) · [English](docs/i18n/en/mcp-guide.md)
- **معاینه‌فنی فید فروشندگان:** [فارسی](docs/i18n/fa/linter-guide.md) · [English](docs/i18n/en/linter-guide.md)
- **مغز یادگیرنده فشرده:** [فارسی](docs/i18n/fa/learning-brain.md) · [English](docs/i18n/en/learning-brain.md)

</div>
