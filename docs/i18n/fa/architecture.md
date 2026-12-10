<div dir="rtl">

# معماری بازار رادار (`v0.6.0`)

معماری بازار رادار روی یک قاعده ساده بنا شده است: **تمام محاسبات عددی، تطبیق‌ها و بررسی‌های امنیتی به‌صورت قطعی و زیر ۵ میلی‌ثانیه (بدون هیچ کلید API مدل زبانی) اجرا می‌شوند و مدل میزبان فقط کار استدلال را انجام می‌دهد.**

## جریان اصلی پردازش

</div>

<div dir="ltr">

```mermaid
flowchart LR
  IN["Query · Feed · Barcode · URLs"] --> NORM["1. Normalizer & Identity\nBiDi · Synonyms · Decimal Money · GS1/GTIN · Spec-Veto ER"]
  NORM --> EV["2. Evidence & Safety\nSSRFGuard · Anti-Slop · Review Rings · Authenticity · Compatibility"]
  EV --> VER["3. Verifier, Dual Linter & SEO/GEO\nGoogle UCP + OpenAI ACP · SEO/GEO · PROV-O + Ed25519 · AP2 Mandate"]
  VER --> MEM["4. Learning Brain\nWITHOUT ROWID SQLite · O(1) Bayesian Trust · 2KB LogQuantileSketch"]
  VER --> REG["5. Regret & Value\nBuy-Now vs Wait · 60-90d Fake Discount · Unit-Price · Shadow Guard"]
  MEM --> OUT["6. Interfaces\nPython Library · CLI · /linter UI · 9 MCP Tools · WooCommerce v0.6"]
  REG --> OUT
```

</div>

<div dir="rtl">

## نقشه ماژول‌ها (`src/bazaar_radar/`)

| لایه | ماژول‌های کلیدی | وظیفه اصلی | سقف زمان |
| ---: | :--- | ---: | :---: |
| **نرمال‌سازی و هویت کالا** | <code dir="ltr">engine.py</code>، <code dir="ltr">currency.py</code>، <code dir="ltr">entity_matcher.py</code>، <code dir="ltr">gs1.py</code>، <code dir="ltr">compatibility.py</code> | اصلاح یونیکد/BiDi، مترادف <code dir="ltr">Aho-Corasick</code>، تبدیل دقیق ارز، **تطبیق با وتوی سخت (`Spec-Veto ER`)**، اعتبارسنجی <code dir="ltr">GS1/GTIN</code> و **قواعد سازگاری الکترونیک و پوستی** | <code dir="ltr">< 0.5 ms</code> |
| **شواهد و امنیت** | <code dir="ltr">ssrf_guard.py</code>، <code dir="ltr">anti_slop.py</code>، <code dir="ltr">review_ring.py</code>، <code dir="ltr">authenticity.py</code>، <code dir="ltr">prov_receipt.py</code> | گارد <code dir="ltr">SSRF</code>، ضد رپورتاژ، کشف حلقه نظر جعلی، **رادار کالای فیک و تناقض فیزیکی**، رتبه‌بندی <code dir="ltr">Zero-Bias</code> و امضای <code dir="ltr">Ed25519</code> برای رسید و حکم <code dir="ltr">AP2</code> | <code dir="ltr">< 3.0 ms</code> |
| **معاینه‌فنی دوگانه فید** | <code dir="ltr">rules.py</code>، <code dir="ltr">acp_rules.py</code>، <code dir="ltr">destination_check.py</code> | بررسی **Google UCP + OpenAI ACP 2026**، خطای ۱۰/۱۰۰ برابری قیمت، تطبیق زنده JSON-LD (قیمت، موجودی، برند و <code dir="ltr">product_highlight</code>)، <code dir="ltr">DomainLayoutDriftGuard</code> و <code dir="ltr">AIMD Recrawl</code> | <code dir="ltr">< 1.1 ms</code> |
| **سئو و GEO (`v0.6.0`)** | <code dir="ltr">crawler_governance.py</code>، <code dir="ltr">url_and_oos.py</code>، <code dir="ltr">geo_and_llms.py</code> | حاکمیت <code dir="ltr">robots.txt</code> برای ربات‌های AI، گارد انفجار فیلترها، حفظ ارزش <code dir="ltr">OOS</code>، شکارچی هم‌نوع‌خواری، امتیازدهی <code dir="ltr">GEO (0–100)</code> و ساخت/تست <code dir="ltr">/llms.txt</code> | <code dir="ltr">< 0.5 ms</code> |
| **پشیمانی و ارزش واقعی** | <code dir="ltr">analyzer.py</code>، <code dir="ltr">unit_price.py</code>، <code dir="ltr">shadow_guard.py</code> | تحلیل خرید یا صبر ۳۰ روزه، کشف تخفیف صوری ۶۰–۹۰ روزه، **قیمت واحد و شکارچی کم‌فروشی (`Shrinkflation`)** و <code dir="ltr">ShadowGuard</code> | <code dir="ltr">< 0.1 ms</code> |
| **کانکتورها و پلاگین‌ها** | <code dir="ltr">woocommerce_mcp.py</code>، <code dir="ltr">shopify_ucp.py</code>، <code dir="ltr">open_facts.py</code>، <code dir="ltr">external_mcp_bridge.py</code> | آداپتورهای رسمی فروشگاه، پل اختیاری **Open Beauty & Food Facts** (با کش LRU 512 تایی) و پلاگین‌های خصوصی <code dir="ltr">Open-Core</code> | ناهمگام / اختیاری |
| **مغز یادگیرنده** | <code dir="ltr">sqlite_store.py</code>، <code dir="ltr">bayesian_trust.py</code>، <code dir="ltr">price_sketch.py</code>، <code dir="ltr">rolling_bloom.py</code> | SQLite فشرده (<code dir="ltr">WITHOUT ROWID</code>، زیر ۱۰۰ مگابایت یا بدون سقف)، اعتماد بیزین <code dir="ltr">O(1)</code> و ضدتسمیم <code dir="ltr">Quorum >= 5</code> | <code dir="ltr">< 10 MB</code> RAM |

## دو حالت استقرار
1. **کتابخانه درون‌فرآیندی تک‌سروره (پیشنهادی برای FastAPI و Taskiq):** با <code dir="ltr">pip install bazaar-radar</code> مستقیم <code dir="ltr">import</code> کنید (صفر تأخیر شبکه، بدون کانتینر اضافه).
2. **سرور مستقل MCP / وب:** <code dir="ltr">uvx bazaar-radar mcp --transport stdio</code> برای ایجنت‌های دسکتاپ/IDE، یا <code dir="ltr">uvx bazaar-radar serve --port 8088</code> برای HTTP و رابط <code dir="ltr">/linter</code>.

</div>
