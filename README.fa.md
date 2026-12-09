<div align="center" dir="ltr">

![بنر بازار رادار](docs/assets/banner-fa.jpg)

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#بازار-رادار-چه-مشکلی-را-حل-میکند)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#بنچمارک-کارایی-و-حافظه)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#بنچمارک-کارایی-و-حافظه)
[![Google Schema Sync](https://img.shields.io/badge/Google_Schema-Auto_Synced_Weekly-ea580c?style=flat-square)](#به‌روزرسانی-خودکار-اسکیماها-بر-اساس-مستندات-روز-گوگل)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](packages/woocommerce-plugin/)

</div>

<div dir="rtl">

# بازار رادار

هسته متن‌باز و چندزبانه برای هوش خرید، فیلتر ضد رپورتاژ و نظرات فیک، معاینه‌فنی فید فروشندگان، حافظه یادگیرنده زیر صد مگابایت و سرور استاندارد <code dir="ltr">UCP-over-MCP</code> با لایسنس <span dir="ltr">Apache-2.0</span>.

زبان‌ها: [English](README.md) · **فارسی** · [العربية](docs/i18n/ar/README.md) · [Türkçe](docs/i18n/tr/README.md) · [Русский](docs/i18n/ru/README.md) · [हिन्दी](docs/i18n/hi/README.md) · [Español](docs/i18n/es/README.md) · [Português (BR)](docs/i18n/pt-BR/README.md) · [Indonesia](docs/i18n/id/README.md) · [简体中文](docs/i18n/zh-CN/README.md) · [Deutsch](docs/i18n/de/README.md) · [Français](docs/i18n/fr/README.md)

---

## بازار رادار چه مشکلی را حل می‌کند؟

> **جدید در نسخه <code dir="ltr">v0.5.0</code> (صفر وابستگی سنگین جدید، مسیرهای داغ زیر <code dir="ltr">0.5 ms</code>):**
> - **پشتیبانی دوگانه <code dir="ltr">Google UCP + OpenAI/Stripe ACP 2026</code>:** معاینه‌فنی فید برای هر دو اکوسیستم جمنای و <span dir="ltr">ChatGPT Shopping</span> (<code dir="ltr">--spec both</code>) + مسیر کش‌شده <code dir="ltr">/acp-feed</code> با <code dir="ltr">Transient + ETag/304</code> در پلاگین ووکامرس <code dir="ltr">v0.5.0</code> (صفر افت سرعت روی سایت فروشگاه).
> - **تطبیق‌دهنده کالا با وتوی سخت مشخصات (<code dir="ltr">Spec-Veto ER</code>):** جلوگیری قطعی از ادغام اشتباه واریانت‌ها (<code dir="ltr">30ml ≠ 50ml</code>، کد رنگ آرایشی، تعداد پک) + بلاکینگ دقیق <code dir="ltr">GTIN/MPN</code>.
> - **اعتبارسنجی <code dir="ltr">GS1 / GTIN</code> + پل دیتاست باز <code dir="ltr">Open Beauty & Food Facts</code>:** راستی‌آزمایی ریاضی بارکد و دریافت اختیاری ترکیبات و آلرژن‌ها بدون <span dir="ltr">API Key</span>.
> - **نرمال‌ساز قیمت واحد و شکارچی کم‌فروشی (<code dir="ltr">Shrinkflation</code>):** محاسبه قیمت به ازای هر ۱۰۰ گرم / ۱۰۰ میل / عدد و کشف کوچک‌شدن پنهان بسته‌بندی.
> - **رادار کالای فیک، ریپک و تناقض فیزیکی:** کشف تضاد عنوان «اصلی» با توضیحات «های‌کپی/ریپک»، کف قیمت غیرعادی و مشخصات غیرممکن فیزیکی (مثل پاوربانک ۲۰ هزار با وزن ۱۱۰ گرم).
> - **قواعد سازگاری الکترونیک و پوستی (<code dir="ltr">bazaar_check_compatibility</code>):** بررسی تداخل‌های تخصصی (مثل <span dir="ltr">PD/PPS/E-Marker</span> یا تداخل رتینول و <span dir="ltr">AHA/BHA</span>) در زیر ۰.۰۵ میلی‌ثانیه.
> - **پیش‌نویس حکم خرید رمزنگاری‌شده سازگار با <code dir="ltr">Google AP2</code>:** صدور <code dir="ltr">PurchaseMandateDraft</code> امضاشده با <code dir="ltr">Ed25519</code> برای سیستم‌های خرید خودکار با تأیید انسانی.

وقتی یک مدل زبانی معمولی را مستقیم به جستجوی خرید یا کاتالوگ فروشگاه‌ها وصل می‌کنید، سه خطای تکراری خیلی سریع خودش را نشان می‌دهد:

1. **خطا در قیمت‌های محاوره‌ای و ریال و تومان:** کاربر می‌پرسد *«شارژر فست شارژ زیر ۱.۵ تومن»* یا *«ایرفرایر تا ۵ میلیون»*؛ اما مدل‌های خام بارها یک صفر ریال و تومان را جابه‌جا می‌کنند یا توان شارژر را با ظرفیت پاوربانک قاطی می‌کنند.
2. **فریب خوردن از رپورتاژها و نظرات ساختگی:** وقتی یک متن تبلیغاتی در پانزده سایت تکرار شده باشد یا بیست نظر ۵ ستاره ظرف یک ساعت ثبت شده باشد، چت‌بات معمولی آن را به‌عنوان تجربه واقعی خریدار تحویل می‌دهد.
3. **فیدهای معیوب و قیمت‌های پرت:** یک صفر اضافه در فایل فید، کالای ۳۰۰ هزار تومانی را ۳ میلیون ثبت می‌کند یا قیمت فید با صفحه خرید فرق دارد و مشخصات فنی ضروری وارد نشده است.

بازار رادار این سه بخش را به‌صورت **۱۰۰٪ قطعی** در پایتون <span dir="ltr">3.12+</span> مدیریت می‌کند. تمام مسیرهای اصلی زیر ۵ میلی‌ثانیه اجرا می‌شوند، هیچ کوکی مرورگری خوانده نمی‌شود، جلوی حملات <span dir="ltr">SSRF</span> در تک‌تک ریدایرکت‌ها گرفته می‌شود و دیتابیس یادگیرنده با ساختار فشرده (<code dir="ltr">WITHOUT ROWID</code>، فیلتر دو بایتی <code dir="ltr">CompactSlotFilter</code> و <code dir="ltr">LogQuantileSketch</code>) به‌صورت پیش‌فرض زیر **۱۰۰ مگابایت** می‌ماند و با <code dir="ltr">StorageLimits.unlimited()</code> بدون سقف با رشد داده‌های شما بزرگ می‌شود.

</div>

> [!IMPORTANT]
> **معماری بومیِ مدل میزبان — <mark>بدون نیاز به هیچ کلید API یا LLM داخلی</mark>**
>
> وقتی بازار رادار را به‌عنوان سرور <code dir="ltr">MCP</code> یا <code dir="ltr">Agent Skill</code> به <span dir="ltr">Antigravity</span>، <span dir="ltr">Claude</span>، <span dir="ltr">Codex</span> یا <span dir="ltr">Cursor</span> وصل می‌کنید، خود مدل میزبان کار استدلال را انجام می‌دهد. صدا زدن یک مدل هوش مصنوعی دیگر داخل ابزار <code dir="ltr">MCP</code> فقط هزینه توکن را دو برابر می‌کند، چند ثانیه تأخیر می‌سازد و اجرای بدون تنظیم با <code dir="ltr">uvx</code> را خراب می‌کند. بازار رادار بدون نیاز به هیچ کلید <span dir="ltr">API</span> و با سرعت زیر ۵ میلی‌ثانیه کار می‌کند و در عین حال پورت اختیاری <code dir="ltr">ILlmRouter</code> را برای توسعه‌دهندگانی که در <span dir="ltr">CLI</span> نیاز به خلاصه‌سازی دارند باز گذاشته است.

<div dir="rtl">

---

## چه کسانی و چطور از آن استفاده می‌کنند؟

### صاحبان فروشگاه‌ها و مدیران ووکامرس

</div>

> [!TIP]
> **دو راه بدون کدنویسی برای اینکه فروشگاه شما در دستیارهای خرید هوشمند دیده شود:**
>
> 1. **افزونه ۱-کلیکی ووکامرس (فایل فشرده زیر ۹ کیلوبایت):** فایل <code dir="ltr">bazaar-radar-woocommerce.zip</code> را از بخش [انتشارهای گیت‌هاب](https://github.com/AvidGroup-Rep/bazaar-radar/releases) دانلود و در پیشخوان وردپرس نصب کنید. فروشگاه شما بلافاصله مسیر <code dir="ltr">/.well-known/ucp</code>، درگاه فقط‌خواندنی <code dir="ltr">MCP</code>، کش سبک <code dir="ltr">ETag/304</code>، ساختار <code dir="ltr">ProductGroup JSON-LD</code> و معاینه‌فنی خطای ۱۰ برابری ریال و تومان را فعال می‌کند.
> 2. **معاینه‌فنی رایگان فید در مرورگر:** فایل فید فروشگاه را در رابط وب فارسی و راست‌به‌چپ قرار دهید تا ظرف چند ثانیه خطای ۱۰ برابری قیمت، ویژگی‌های جاافتاده و اختلاف قیمت با صفحه محصول مشخص شود.

<div dir="rtl">

برای اجرای رابط وب معاینه‌فنی روی سیستم خودتان، دستور زیر را بزنید و آدرس <code dir="ltr">http://127.0.0.1:8088/linter</code> را در مرورگر باز کنید:

</div>

<div dir="ltr">

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
```

</div>

<div dir="rtl">

### خریداران و دستیارهای خرید هوشمند

- **تفکیک واقعیت از شعار تبلیغاتی:** کنار هر مشخصه کالا بر اساس استاندارد <code dir="ltr">W3C PROV-O</code> شفاف ثبت می‌شود که آیا با سند سازنده تأیید شده، فقط ادعای فروشنده است، متناقض است یا نامشخص.
- **حذف رپورتاژهای کپی‌شده و حلقه‌های نظر فیک:** متن‌های تکراری با <code dir="ltr">SimHash</code> و <code dir="ltr">MinHashLSH</code> در یک خوشه ادغام و کم‌وزن می‌شوند و هجوم‌های مشکوک نظرات ۵ ستاره با تحلیل گراف <code dir="ltr">NetworkX</code> شناسایی می‌شوند.
- **سپر ضدپشیمانی و کشف تخفیف صوری:** موقعیت قیمت در بازه ۳۰ روزه را می‌سنجد، گران‌کردن قیمت پیش از حراج در بازه ۶۰ تا ۹۰ روزه (<code dir="ltr">detect_fake_discount</code>) را شکار می‌کند، قیمت تمام‌شده واقعی شامل هزینه ارسال و کارمزد اقساط (<code dir="ltr">calculate_total_landed_cost</code>) را حساب می‌کند و در صورت افت قیمت در مهلت لغو هشدار می‌دهد.
- **رسید تصمیم امضاشده:** برای هر پیشنهاد می‌توان یک رسید غیرقابل دستکاری با امضای <code dir="ltr">Ed25519</code> شامل قیمت، فروشنده، واریانت و زمان بررسی صادر کرد.

### تیم‌های محصول، سئو و مدیریت کاتالوگ

- **گیت خودکار کیفیت فید در <span dir="ltr">CI/CD</span>:** با سوییچ <code dir="ltr">--fail-on-error</code> جلوی انتشار فیدهایی که خطای ۱۰ برابری قیمت یا مشخصات فنی ناقص دارند پیش از آسیب به سئو گرفته می‌شود.
- **رصد ۳۰ روزه بازار بدون شلوغی سئو:** خوراک‌های خبری (<span dir="ltr">RSS</span>)، صفحات وب و زیرنویس یوتیوب را می‌خواند، رپورتاژهای تکراری را کنار می‌زند و خبرهای مهم با تعامل پایین مثل تغییر تعرفه یا اختلال درگاه را از مسیر جداگانه <code dir="ltr">Alert Lane</code> بالا می‌آورد.

</div>

<div dir="ltr">

```bash
# گیت بررسی کیفیت فید فارسی در CI/CD (در صورت وجود خطا با کد ۲ خارج می‌شود)
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar lint feed.json --lang fa --fail-on-error

# پژوهش ۳۰ روزه ضد رپورتاژ روی خوراک‌های خبری
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar research "شارژر ۶۵ وات تایپ سی" --rss https://example.com/rss --lang fa
```

</div>

<div dir="rtl">

---

## معماری سیستم

</div>

<div dir="ltr">

```mermaid
flowchart LR
  IN["Query / Merchant Feed / URLs"] --> NORM["1. Normalizer\nUnicode & BiDi · O(n) Aho-Corasick · Decimal Currency"]
  NORM --> EV["2. Evidence & Research\nFail-Closed SSRF · robots.txt · SimHash/MinHashLSH · Review Rings"]
  EV --> REC["3. Verifier & Linter\nW3C PROV-O · Ed25519 Receipts · 10x Outlier · Live JSON-LD"]
  REC --> MEM["4. Bounded Brain (<= 100 MB)\n48h TTL · O(1) Bayesian Trust · Partitioned Slop Filter · Quorum>=5"]
  REC --> REG["5. Regret & Landed Cost\nBuy-Now vs Wait · 60-90d Fake Discount · Total Landed Cost"]
  MEM --> IFACE["6. Interfaces\nCLI · /linter UI · /.well-known/ucp · 7 MIOU-Safe MCP Tools"]
  REG --> IFACE
```

</div>

<div dir="rtl">

### مقایسه فنی با روش‌های رایج

| قابلیت | بازار رادار | اسکرپرهای کوکی‌خوان | فراخوانی خام مدل زبانی |
| ---: | :---: | :---: | :---: |
| امنیت <code dir="ltr">MIOU-Safe-v1</code> و عدم دسترسی به کوکی مرورگر | بله (تست خودکار در CI) | اغلب کوکی می‌خوانند | ندارد |
| محافظت <code dir="ltr">SSRFGuard</code> در تمام ریدایرکت‌ها | بله (بسته در خطا) | به‌ندرت | خیر |
| محاسبه دقیق ریال، تومان، دلار و یورو با <code dir="ltr">Decimal</code> | بله (اثبات‌شده با تست) | عبارات شکننده | مستعد خطا |
| تشخیص خطای ۱۰ و ۱۰۰ برابری قیمت (ریال/تومان و دلار/سنت) | بله (میانه دسته‌بندی) | خیر | غیرقابل اتکا |
| ضد رپورتاژ <code dir="ltr">SimHash</code> و <code dir="ltr">MinHashLSH</code> و حلقه نظرات | <code dir="ltr">2.75 ms</code> برای ۲۰ سند | خیر | هزینه توکن بالا |
| رسید امضاشده <code dir="ltr">W3C PROV-O</code> با <code dir="ltr">Ed25519</code> | <code dir="ltr">0.19 ms</code> امضا و تأیید | خیر | خیر |
| حافظه خودآموز با سقف سخت <code dir="ltr">100 MB</code> | بله (<code dir="ltr">TTL 48h</code> و حدنصاب) | رشد نامحدود | بدون حافظه |
| رتبه‌بندی بی‌طرف و مقاوم در برابر برچسب تبلیغاتی | بله (گیت ۵۰ حالته) | خیر | آسیب‌پذیر |

---

## نصب به عنوان اسکیل یا ابزار خط فرمان

بسته‌های زبانی فارسی و انگلیسی درون خود پکیج پایتون قرار دارند؛ بنابراین بدون کلون کردن مخزن از هر مسیری روی سیستم اجرا می‌شود.

</div>

<div dir="ltr">

```bash
# روش اول: نصب به عنوان Agent Skill برای Antigravity، Claude Code، Codex، Cursor و Gemini CLI
npx skills add AvidGroup-Rep/bazaar-radar

# روش دوم: نصب سراسری CLI و سرور MCP با uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa
```

</div>

<div dir="rtl">

اگر ترجیح می‌دهید اسکیل را دستی اضافه کنید، پوشه <code dir="ltr">skills/bazaar-radar/</code> را در یکی از این مسیرها کپی کنید:

- **در سطح پروژه برای محیط‌های <span dir="ltr">Antigravity</span>، <span dir="ltr">Codex</span> و <span dir="ltr">Cursor</span>:** مسیر <code dir="ltr">&lt;project&gt;/.agents/skills/bazaar-radar/</code>
- **به‌صورت سراسری برای <span dir="ltr">Antigravity</span> و <span dir="ltr">Codex</span>:** مسیر <code dir="ltr">~/.agents/skills/bazaar-radar/</code>
- **به‌صورت سراسری برای <span dir="ltr">Claude Code</span>:** مسیر <code dir="ltr">~/.claude/skills/bazaar-radar/</code>

---

## اتصال سریع به کلاینت‌های <span dir="ltr">MCP</span>

بازار رادار **۷ ابزار استاندارد** با برچسب‌های دقیق امنیتی (<code dir="ltr">readOnlyHint</code>، <code dir="ltr">destructiveHint</code>، <code dir="ltr">idempotentHint</code> و <code dir="ltr">openWorldHint</code>) و همچنین مسیر کشف <code dir="ltr">GET /.well-known/ucp</code> ارائه می‌دهد.

### تنظیمات برای <span dir="ltr">Google Antigravity</span> و <span dir="ltr">Claude Desktop</span>

در فایل <code dir="ltr">mcp_config.json</code> یا <code dir="ltr">claude_desktop_config.json</code> قرار دهید:

</div>

<div dir="ltr">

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

</div>

<div dir="rtl">

### تنظیمات برای <span dir="ltr">OpenAI Codex</span>

در فایل <code dir="ltr">~/.codex/config.toml</code> اضافه کنید:

</div>

<div dir="ltr">

```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["--from", "git+https://github.com/AvidGroup-Rep/bazaar-radar.git", "bazaar-radar", "mcp", "--transport", "stdio"]
```

</div>

<div dir="rtl">

### تنظیمات برای <span dir="ltr">Cursor</span>

در فایل <code dir="ltr">.cursor/mcp.json</code> از مسیر <span dir="ltr">Streamable HTTP</span> یا پل تایپ‌اسکریپت استفاده کنید:

</div>

<div dir="ltr">

```json
{
  "mcpServers": {
    "bazaar-radar-http": {
      "url": "http://127.0.0.1:8088/mcp/"
    },
    "bazaar-radar-ts-bridge": {
      "command": "node",
      "args": ["/path/to/bazaar-radar/packages/mcp-ts-bridge/dist/index.js"],
      "env": {
        "BAZAAR_RADAR_MCP_URL": "http://127.0.0.1:8088/mcp/"
      }
    }
  }
}
```

</div>

<div dir="rtl">

### فهرست ۷ ابزار استاندارد <span dir="ltr">MCP</span>

| کاربرد ابزار | نام ابزار | فقط‌خواندنی | دسترسی وب |
| ---: | :---: | :---: | :---: |
| نرمال‌سازی فارسی و انگلیسی، مترادف <code dir="ltr">O(n)</code> و استخراج دقیق ارز | <code dir="ltr">bazaar_normalize_query</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| پژوهش ۳۰ روزه چندمنبعی، حذف رپورتاژ و مسیر <code dir="ltr">Alert Lane</code> | <code dir="ltr">bazaar_research_market</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| کشف خطای ۱۰ برابری قیمت، ویژگی‌های جاافتاده و تازگی فید | <code dir="ltr">bazaar_lint_feed</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| تطبیق شواهد <code dir="ltr">W3C PROV-O</code> و صدور رسید امضاشده <code dir="ltr">Ed25519</code> | <code dir="ltr">bazaar_verify_offer_evidence</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| تحلیل ۳۰ روزه برای تصمیم خرید فوری یا صبر کردن | <code dir="ltr">bazaar_assess_regret</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| جستجو در کاتالوگ پلاگین‌های متصل‌شده به <code dir="ltr">ICatalogProvider</code> | <code dir="ltr">bazaar_catalog_search</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| ساخت لینک خرید تکرارپذیر بدون انجام پرداخت خودکار | <code dir="ltr">bazaar_create_checkout_link</code> | <code dir="ltr">false</code> | <code dir="ltr">false</code> |

### نمونه واقعی خروجی نرمال‌ساز فارسی

</div>

<div dir="ltr">

```bash
uv run bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa
```

```json
{
  "original_query": "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان",
  "locale": "fa",
  "normalized_text": "شارژر فست شارژ تایپ سی تا 2.5 میلیون تومان",
  "canonical_terms": ["charger", "fast_charging", "usb_c"],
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

## بنچمارک کارایی و حافظه

تمامی اعداد زیر به‌صورت آفلاین روی پایتون <span dir="ltr">3.12</span> در مجموعه تست <code dir="ltr">tests/benchmarks/test_storage_ceiling.py</code> اندازه‌گیری و قفل شده‌اند:

| مسیر اجرایی یا سقف حافظه | نتیجه واقعی (<span dir="ltr">p95</span>) | سقف مجاز | وضعیت |
| ---: | :---: | :---: | :---: |
| نرمال‌سازی فارسی و انگلیسی به همراه تبدیل دقیق ارز | $\color{#0284c7}{\textsf{0.28 ms}}$ | <code dir="ltr">&lt; 2.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| فیلتر ضد رپورتاژ <code dir="ltr">SimHash</code> و <code dir="ltr">MinHashLSH</code> برای ۲۰ سند | $\color{#0284c7}{\textsf{2.75 ms}}$ | <code dir="ltr">&lt; 5.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| به‌روزرسانی امتیاز اعتماد بیزین فروشنده با پیچیدگی <code dir="ltr">O(1)</code> | $\color{#0284c7}{\textsf{0.003 ms}}$ | <code dir="ltr">&lt; 1.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| امضا و اعتبارسنجی رسید دیجیتال <code dir="ltr">Ed25519</code> | $\color{#0284c7}{\textsf{0.19 ms}}$ | <code dir="ltr">&lt; 1.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| معاینه‌فنی کامل یک فید ۱۰۰ کالایی | $\color{#0284c7}{\textsf{1.05 ms}}$ | <code dir="ltr">&lt; 120.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| استخراج امضای یکتای کالا بین سایت‌ها بدون مدل زبانی | $\color{#0284c7}{\textsf{0.018 ms}}$ | <code dir="ltr">&lt; 0.5 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| گیت قرنطینه تک‌کالا در لحظه خزش (<code dir="ltr">lint_single_offer</code>) | $\color{#0284c7}{\textsf{0.0027 ms}}$ | <code dir="ltr">&lt; 0.05 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| پیش‌تصفیه ۲۰ نظر پارتیشن‌شده پیش از ارسال به مدل زبانی | $\color{#0284c7}{\textsf{0.55 ms}}$ | <code dir="ltr">&lt; 2.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| امتیاز چگالی تجربه نظر، شکار تخفیف صوری و قیمت تمام‌شده | $\color{#0284c7}{\textsf{< 0.05 ms}}$ | <code dir="ltr">&lt; 0.5 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| کل حجم حافظه یادگیرنده پس از شبیه‌سازی ۱۰ میلیون رویداد سالانه | $\color{#7c3aed}{\textsf{< 50 MB}}$ | <code dir="ltr">&lt; 100 MB</code> | $\color{#16a34a}{\textsf{PASS}}$ |

</div>

> [!NOTE]
> **اجرای سبک روی سرور مشترک بدون زیرساخت اضافه:** اگر همین الان سرویس <span dir="ltr">FastAPI</span> یا کارگرهای <span dir="ltr">Taskiq</span> دارید، کتابخانه <code dir="ltr">bazaar_radar</code> را مستقیم درون برنامه ایمپورت کنید (صفر تأخیر شبکه و مصرف پیش‌فرض زیر ۱۰ مگابایت رم در هر کارگر برای <code dir="ltr">CategoryPartitionedSlopFilter</code>). فقط وقتی به رابط وب <code dir="ltr">/linter</code> یا سرور <span dir="ltr">MCP</span> بیرونی نیاز دارید دستور <code dir="ltr">bazaar-radar serve</code> را بالا بیاورید. ابزارهای کاهش هزینه مثل <code dir="ltr">score_review_experience_density</code>، <code dir="ltr">build_canonical_cache_key</code>، <code dir="ltr">DomainLayoutDriftGuard</code> و زمان‌بند تطبیقی <code dir="ltr">compute_adaptive_recrawl_hours</code> جلوی خزش اضافه و هدررفت توکن را پیش از شروع کار می‌گیرند.

<div dir="rtl">

---

## تکامل و بهینه‌سازی دیتاست‌ها برای فروشگاه و بازار شما (بدون کدنویسی)

هر فروشنده، مدیر کاتالوگ یا توسعه‌دهنده می‌تواند برای بالا بردن دقت خروجی در صنف کاری خودش، دیتاست‌های متنی و استاندارد زیر پوشهٔ <code dir="ltr">locales/&lt;lang&gt;/</code> را به‌روزرسانی کند یا دیتاست اختصاصی فروشگاهش را در زمان اجرا با <code dir="ltr">register_locale_overlay()</code> تزریق کند:

| فایل دیتاست (<code dir="ltr">locales/&lt;lang&gt;/</code>) | چه چیزی می‌توانید اضافه یا اصلاح کنید؟ | اثر مستقیم روی کیفیت خروجی |
| ---: | ---: | ---: |
| <code dir="ltr">category_specs.yaml</code> | دسته‌بندی‌های جدید، مشخصات فنی الزامی، شعارهای مبهم و بازهٔ قیمت | شکار دقیق مشخصات جاافتاده و خطای ۱۰ برابری قیمت در صنف شما |
| <code dir="ltr">category_taxonomy.json</code> (اختیاری) | نگاشت صدها یا هزاران زیرشاخه به الگوهای پایه در <code dir="ltr">O(1)</code> | پوشش کل کاتالوگ بدون تکرار قوانین |
| <code dir="ltr">synonyms.json</code> | اصطلاحات محاوره‌ای و عبارات واقعی جستجوی مشتریان | فهم بهتر کوئری‌ها و افزایش نرخ اصابت کش |
| <code dir="ltr">brand_aliases.json</code> (اختیاری) | املاهای فارسی/انگلیسی و غلط‌های رایج نام برندها | ادغام دقیق کالاهای همسان بین فروشگاه‌ها بدون نیاز به مدل زبانی |
| <code dir="ltr">slop_patterns.yaml</code> | کلیشه‌های رپورتاژ، نظرات صرفاً ارسال و کلیدواژه‌های تقلبی/عیب | فیلتر دقیق‌تر نظرات فیک و حفظ نقاط ضعف واقعی کالا |
| <code dir="ltr">currency_rules.yaml</code> | مخفف‌های قیمت و واحدهای رایج بازار | استخراج قطعی قیمت بدون خطای ریال و تومان |

</div>

> [!TIP]
> **راهنمای گام‌به‌گام با مثال‌های آماده (ویرایش مستقیم فایل‌ها، تزریق دیتاست خصوصی با <code dir="ltr">register_locale_overlay()</code> و تکامل خودکار با <code dir="ltr">Quorum &gt;= 5</code> و <code dir="ltr">LogQuantileSketch</code>):** [راهنمای افزودن دسته‌بندی، مترادف و تکامل دیتاست‌ها](docs/i18n/fa/knowledge-datasets-guide.md) را ببینید.

<div dir="rtl">

---

## به‌روزرسانی خودکار اسکیماها بر اساس مستندات روز گوگل

</div>

> [!IMPORTANT]
> **همگام‌سازی خودکار هفتگی با آخرین استانداردهای <span dir="ltr">Google Merchant</span> و <span dir="ltr">Schema.org</span> — <mark>پایش خودکار تغییرات اسکیما</mark>**
>
> استانداردهای دادهٔ ساختاریافتهٔ گوگل دائماً به‌روز می‌شوند (از جمله فیلد جدید <code dir="ltr">Product.category</code> و <code dir="ltr">CategoryCode</code>، سخت‌گیری روی منقضی نبودن <code dir="ltr">Offer.priceValidUntil</code>، واریانت‌های <code dir="ltr">ProductGroup</code>، و سیاست‌های <code dir="ltr">MerchantReturnPolicy</code> و <code dir="ltr">OfferShippingDetails</code>). بازار رادار دارای یک ورک‌فلو خودکار هفتگی در [<code dir="ltr">.github/workflows/google-schema-sync.yml</code>](.github/workflows/google-schema-sync.yml) و اسکریپت [<code dir="ltr">scripts/sync_google_schemas.py</code>](scripts/sync_google_schemas.py) است که هر هفته **Google Product Taxonomy** و آخرین نسخهٔ رسمی **Schema.org** را با خط پایهٔ [<code dir="ltr">docs/schemas/google_schema_baseline.json</code>](docs/schemas/google_schema_baseline.json) مقایسه می‌کند و در صورت هرگونه تغییر، یک <span dir="ltr">Issue</span> دقیق با گزارش اختلاف فیلدها باز می‌کند تا فید لینتر (از جمله هشدار <code dir="ltr">EXPIRED_PRICE_VALID_UNTIL</code>) و افزونهٔ ۱-کلیکی ووکامرس همیشه با آخرین قوانین گوگل همگام بمانند.

<div dir="rtl">

---

## توسعه و اتصال بدون نیاز به فورک

1. **افزودن زبان جدید در کمتر از ۳۰ دقیقه:** پنج فایل استاندارد را زیر پوشه <code dir="ltr">locales/&lt;lang&gt;/</code> قرار دهید (<code dir="ltr">messages.yaml</code>، <code dir="ltr">synonyms.json</code>، <code dir="ltr">currency_rules.yaml</code>، <code dir="ltr">slop_patterns.yaml</code> و <code dir="ltr">category_specs.yaml</code>) و تست <code dir="ltr">tests/unit/test_locale_packs.py</code> را اجرا کنید. راهنمای کامل در [ADD_NEW_LOCALE.md](docs/i18n/ADD_NEW_LOCALE.md) قرار دارد.
2. **کانکتورهای رسمی و افزونه وردپرس در ماژول <code dir="ltr">bazaar_radar.connectors</code>:**
   - **افزونه ۱-کلیکی ووکامرس در <code dir="ltr">packages/woocommerce-plugin/</code>:** بدون وابستگی به <span dir="ltr">Composer</span>، سازگار با <span dir="ltr">HPOS</span> و <span dir="ltr">PHP 7.4–8.4</span>؛ شامل کشف خودکار <code dir="ltr">/.well-known/ucp</code>، درگاه <code dir="ltr">/wp-json/bazaar-radar/v1/mcp</code>، کش <code dir="ltr">ETag/304</code>، معاینه‌فنی خطای ۱۰ برابری ریال و تومان، <code dir="ltr">ProductGroup JSON-LD</code> و وب‌هوک اختیاری <code dir="ltr">HMAC-SHA256</code>.
   - **آداپتورهای فروشگاهی <code dir="ltr">WooCommerceMcpCatalogAdapter</code> و <code dir="ltr">ShopifyUcpCatalogAdapter</code>:** فروشگاه‌های مستقل را مستقیم از طریق <span dir="ltr">MCP</span> و <span dir="ltr">UCP</span> متصل می‌کنند تا نیازی به اسکرپرهای شکننده نباشد.
   - **پل اختیاری <code dir="ltr">ExternalMcpBridge</code> (غیرفعال به‌صورت پیش‌فرض):** امکان اتصال سرورهای <span dir="ltr">MCP</span> بیرونی معتبر مثل <span dir="ltr">Exa</span>، <span dir="ltr">Tavily</span>، <span dir="ltr">Firecrawl</span> و <span dir="ltr">Meilisearch</span> را پشت ۴ گیت امنیتی فراهم می‌کند: فهرست مجاز صریح، بررسی <code dir="ltr">SSRFGuard</code> در همه ریدایرکت‌ها، اجبار حالت فقط‌خواندنی و پاک‌سازی متن؛ بدون اینکه تعداد ابزارهای مدل زبانی زیاد شود.
3. **پلاگین‌های اختصاصی با الگوی <span dir="ltr">Open-Core</span>:** کدهای اختصاصی فروشگاه یا منطق تجاری خود را در یک پکیج جداگانه بنویسید و زیر <code dir="ltr">[project.entry-points."bazaar_radar.plugins"]</code> ثبت کنید تا هسته به‌صورت خودکار و بدون تغییر کد آن‌ها را بارگذاری کند.

---

## راه‌اندازی محلی و اجرای تست‌ها

</div>

<div dir="ltr">

```bash
git clone https://github.com/AvidGroup-Rep/bazaar-radar.git
cd bazaar-radar
uv sync --dev

uv run ruff check .
uv run mypy --strict src tests
uv run bandit -r src -q
uv run pytest -v
```

</div>

<div dir="rtl">

### مستندات فنی و اسکیماها

- **تکامل و بهینه‌سازی دیتاست‌ها:** [نسخه فارسی](docs/i18n/fa/knowledge-datasets-guide.md) · [English](docs/i18n/en/knowledge-datasets-guide.md)
- **معماری سیستم:** [نسخه فارسی](docs/i18n/fa/architecture.md) · [English](docs/i18n/en/architecture.md)
- **راهنمای <span dir="ltr">MCP</span> و <span dir="ltr">UCP</span>:** [نسخه فارسی](docs/i18n/fa/mcp-guide.md) · [English](docs/i18n/en/mcp-guide.md)
- **راهنمای فید لینتر:** [نسخه فارسی](docs/i18n/fa/linter-guide.md) · [English](docs/i18n/en/linter-guide.md)
- **مغز یادگیرنده زیر ۱۰۰ مگابایت:** [نسخه فارسی](docs/i18n/fa/learning-brain.md) · [English](docs/i18n/en/learning-brain.md)
- **سایر منابع:** [اسکیماهای رسمی JSON](docs/schemas/) · [سیاست امنیتی](SECURITY.md) · [راهنمای مشارکت](CONTRIBUTING.md) · [لایسنس Apache-2.0](LICENSE)

</div>
