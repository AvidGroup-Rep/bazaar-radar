<div dir="rtl">

# راهنمای معاینه‌فنی فید فروشندگان (`Google UCP + OpenAI/Stripe ACP 2026`)

معاینه‌فنی بازار رادار خطاهای فید محصولات را پیش از انتشار یا رد شدن توسط **Google Merchant Center (UCP)** و **ChatGPT Shopping (OpenAI/Stripe ACP)** شکار می‌کند.

## اجرای سریع در خط فرمان (CLI)

</div>

<div dir="ltr">

```bash
# بررسی استاندارد Google UCP و قواعد بومی
uvx bazaar-radar lint feed.json --lang fa --spec ucp

# بررسی اختصاصی استاندارد OpenAI/Stripe ACP 2026
uvx bazaar-radar lint feed.json --lang fa --spec acp

# بررسی هم‌زمان هر دو استاندارد با کد خروجی 2 برای CI/CD
uvx bazaar-radar lint feed.json --lang fa --spec both --fail-on-error

# بررسی زنده صفحات مقصد (JSON-LD / Microdata / OpenGraph) و تطبیق بارکد با OpenFacts
uvx bazaar-radar lint feed.json --lang fa --spec both --check-destination --check-open-facts
```

</div>

<div dir="rtl">

## خطاهایی که شناسایی می‌شوند

### ۱. قواعد هسته و Google UCP (`spec="ucp"` یا `"both"`)
- **<code dir="ltr">CURRENCY_SCALE_MISMATCH_10X</code> و <code dir="ltr">100X</code>:** کشف قیمت‌های ۱۰ برابر اشتباه (ریال/تومان) یا ۱۰۰ برابر اشتباه (دلار/سنت) نسبت به میانه دسته.
- **<code dir="ltr">MISSING_REQUIRED_SPEC</code> و <code dir="ltr">VAGUE_CLAIM_WITHOUT_SPEC</code>:** شناسایی کمبود مشخصات الزامی (مثلاً ادعای «فست شارژ» بدون ثبت وات).
- **<code dir="ltr">STALE_PRICE_OBSERVATION</code> و <code dir="ltr">EXPIRED_PRICE_VALID_UNTIL</code>:** کنترل تازگی قیمت و انقضای <code dir="ltr">priceValidUntil</code> گوگل ۲۰۲۶.
- **تطبیق زنده مقصد و بارکد (<code dir="ltr">--check-destination</code> و <code dir="ltr">--check-open-facts</code>):** با اتصال پایدار <code dir="ltr">HTTP/2</code>، ادغام درخواست واریانت‌های هم‌آدرس (<code dir="ltr">Singleflight</code>) و مدارقطع‌کن دامنه (<code dir="ltr">0.00 ms</code> روی <code dir="ltr">429</code>/CAPTCHA)، داده‌های ساختاریافته را از هر سه فرمت <code dir="ltr">JSON-LD</code>، <code dir="ltr">Microdata</code> و <code dir="ltr">OpenGraph</code> استخراج می‌کند و اختلاف قیمت، موجودی، برند، <code dir="ltr">product_highlight</code>، مغایرت عددی مشخصات فنی (<code dir="ltr">DESTINATION_SPEC_MISMATCH</code>)، لینک‌های مرده <code dir="ltr">404</code> (<code dir="ltr">DESTINATION_HTTP_ERROR</code>) و مغایرت برند بارکد در دیتاست‌های OpenFacts (<code dir="ltr">OPEN_FACTS_BRAND_MISMATCH</code>) را گزارش می‌دهد.

### ۲. قواعد OpenAI / Stripe ACP 2026 (`spec="acp"` یا `"both"`)
- **<code dir="ltr">ACP_TITLE_TOO_LONG</code>:** رد عنوان‌های طولانی‌تر از ۱۵۰ کاراکتر.
- **<code dir="ltr">ACP_PLACEHOLDER_VALUE</code>:** رد مقادیر ساختگی مثل <code dir="ltr">N/A</code>، <code dir="ltr">Unknown</code>، <code dir="ltr">Null</code> یا «نامشخص» در برند و نام فروشنده.
- **<code dir="ltr">ACP_INVALID_GTIN</code>:** راستی‌آزمایی ریاضی چک‌دیجیت **GS1 Modulo-10** برای بارکد <code dir="ltr">gtin</code>.
- **<code dir="ltr">ACP_INVALID_VARIANT_STRUCTURE</code>:** در صورت وجود واریانت، الزام وجود <code dir="ltr">group_id</code> مجزا و <code dir="ltr">variant_dict</code> معتبر.
- **خروجی استاندارد ACP:** تابع <code dir="ltr">export_acp_feed_record(item)</code> در پایتون رکورد آماده JSONL بدون فیلدهای <code dir="ltr">null</code> می‌سازد.

### ۳. گاردهای خزش کم‌هزینه و پلاگین ووکامرس `v0.7.0`
- **<code dir="ltr">lint_single_offer()</code> (<code dir="ltr">< 0.05 ms</code>):** گیت قرنطینه لحظه‌ای برای خزشگران با حجم میلیونی.
- **<code dir="ltr">DomainLayoutDriftGuard</code> و <code dir="ltr">compute_adaptive_recrawl_hours()</code> (<code dir="ltr">AIMD</code>):** توقف خودکار خزش سایتِ تغییرساختاریافته و کاهش ۶۰–۷۵٪ درخواست‌های تکراری.
- **پلاگین ووکامرس <code dir="ltr">v0.6.0</code> (<code dir="ltr">~15 KB</code>):** مسیر <code dir="ltr">/wp-json/bazaar-radar/v1/acp-feed</code> با **کش ۵ دقیقه‌ای <code dir="ltr">Transient + ETag/304</code>**، مسیر <code dir="ltr">/llms.txt</code> با **کش ۶ ساعته**، حاکمیت اختیاری <code dir="ltr">robots.txt</code> و گزارش یک‌کلیکه سلامت + امتیاز **GEO (۰ تا ۱۰۰)**، هم‌نوع‌خواری عنوان و لینک مستقیم ویرایش محصولات در پیشخوان ادمین.

</div>
