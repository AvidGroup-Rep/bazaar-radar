<div dir="rtl">

# راهنمای سئو فروشگاهی و آمادگی استناد هوش مصنوعی (`GEO` — نسخه `v0.6.0`)

فروشگاه‌های اینترنتی معمولاً به دلایل کاملاً فنی و تکراری ورودی گوگل و دستیارهای خرید هوشمند را از دست می‌دهند: یک خط اشتباه <code dir="ltr">Disallow: /</code> دسترسی <code dir="ltr">OAI-SearchBot</code> را می‌بندد، آدرس‌های فیلتردار (<code dir="ltr">?sort=price&color=red</code>) بخش بزرگی از بودجه خزش را هدر می‌دهند، دو صفحه محصول تقریباً یکسان رتبه هم را می‌خورند یا یک کالای پرفروش پس از اتمام موجودی خطای <code dir="ltr">404</code> می‌دهد و تمام بک‌لینک‌هایش می‌سوزد.

ماژول <code dir="ltr">seo</code> در بازار رادار (<code dir="ltr">src/bazaar_radar/seo/</code>) تمام این موارد را **به‌صورت کاملاً قطعی و زیر ۰.۵ میلی‌ثانیه** (بدون هیچ کلید API مدل زبانی) بررسی می‌کند.

---

## ۱. اجرای سریع از خط فرمان (`bazaar-radar seo-audit`)

</div>

<div dir="ltr">

```bash
# ممیزی هم‌زمان robots.txt، لیست URLهای فیلتردار، صفحه HTML محصول و فایل /llms.txt
uvx bazaar-radar seo-audit \
  --robots robots.txt \
  --urls urls.txt \
  --html product.html \
  --llms llms.txt

# بررسی زنده سالم بودن تمام لینک‌های داخل /llms.txt از طریق SSRFGuard (مناسب CI)
uvx bazaar-radar seo-audit --llms llms.txt --check-llms-links
```

</div>

<div dir="rtl">

تمام ممیزی‌ها به‌صورت کاملاً آفلاین اجرا می‌شوند؛ مگر زمانی که پرچم <code dir="ltr">--check-llms-links</code> را بدهید که با <code dir="ltr">SafeFetcher</code> و <code dir="ltr">SSRFGuard</code> وضعیت <code dir="ltr">HTTP 2xx</code> لینک‌ها را امن بررسی می‌کند.

---

## ۲. هر بخش دقیقاً چه چیزی را بررسی می‌کند؟

### الف) حاکمیت ربات‌های هوش مصنوعی در `robots.txt` (`audit_robots_txt`، `recommend_robots_policy`)
بسیاری از فروشگاه‌ها یا همه ربات‌های AI را یکجا می‌بندند (و از نتایج ChatGPT Shopping و Perplexity حذف می‌شوند) یا در را برای خزنده‌های آموزش مدل باز می‌گذارند.

- **ربات‌های جستجوی خرید:** <code dir="ltr">OAI-SearchBot</code>، <code dir="ltr">PerplexityBot</code>، <code dir="ltr">Googlebot</code>، <code dir="ltr">Bingbot</code>
- **خزنده‌های صرفاً آموزش مدل:** <code dir="ltr">GPTBot</code>، <code dir="ltr">CCBot</code>، <code dir="ltr">ClaudeBot</code>، <code dir="ltr">Google-Extended</code>
- تابع <code dir="ltr">audit_robots_txt</code> وضعیت دقیق هر ربات را مشخص می‌کند و در صورت مسدود شدن ناخواسته ربات‌های جستجوی خرید هشدار می‌دهد.
- تابع <code dir="ltr">recommend_robots_policy</code> متن آماده و استاندارد <code dir="ltr">robots.txt</code> می‌سازد.

### ب) گارد انفجار URLهای فیلتردار (`audit_faceted_urls`)
پارامترهای مرتب‌سازی و فیلتر، تعداد آدرس‌های تکراری فروشگاه را به‌شدت زیاد می‌کنند:
- شناسایی پارامترهای تله خزش (<code dir="ltr">sort</code>، <code dir="ltr">order</code>، <code dir="ltr">utm_*</code>، <code dir="ltr">fbclid</code>، <code dir="ltr">gclid</code>، <code dir="ltr">sessionid</code>).
- هشدار روی ترکیب‌های چندفیلتری (`>= 3` پارامتر هم‌زمان) که باید <code dir="ltr">noindex, follow</code> یا <code dir="ltr">canonical</code> به صفحه دسته‌بندی داشته باشند.

### ج) حفظ اعتبار صفحات ناموجود (`audit_oos_lifecycle`)
حذف یا <code dir="ltr">404</code> کردن کالای موقتاً ناموجود، اعتبار بک‌لینک‌ها را نابود می‌کند؛ و در مقابل، باقی ماندن وضعیت <code dir="ltr">InStock</code> در اسکیما باعث تعلیق فید می‌شود:
- هشدار روی صفحات ناموجودِ دارای <code dir="ltr">404/410</code> (پیشنهاد حفظ <code dir="ltr">HTTP 200</code> با <code dir="ltr">OutOfStock</code> یا ریدایرکت <code dir="ltr">301</code> به مدل جایگزین در صورت توقف دائمی تولید).
- کشف تضاد میان <code dir="ltr">InStock</code> صفحه و <code dir="ltr">out_of_stock</code> فایل فید.

### د) شکارچی هم‌نوع‌خواری صفحات محصول (`detect_cannibalization`)
با ترکیب <code dir="ltr">Spec-Veto ER</code> و <code dir="ltr">MinHashLSH</code> صفحات رقیب یک کالا را شناسایی و آدرس <code dir="ltr">canonical</code> پیشنهاد می‌کند — بدون اینکه واریانت‌های واقعاً متفاوت (<code dir="ltr">128GB</code> در برابر <code dir="ltr">256GB</code> یا <code dir="ltr">30ml</code> در برابر <code dir="ltr">50ml</code>) را اشتباهی ادغام کند.

### هـ) امتیاز آمادگی استناد AI (`GEO 0–100`) و فایل `/llms.txt`
تابع <code dir="ltr">score_page_geo_readiness</code> به هر صفحه محصول بین **۰ تا ۱۰۰** امتیاز می‌دهد بر اساس:
- چگالی مشخصات عددی واقعی در ۱۰۰ کلمه اول صفحه
- وجود جدول مشخصات فنی یا نکات کلیدی (<code dir="ltr">product_highlight</code>)
- اسکیمای سالم <code dir="ltr">Product</code> / <code dir="ltr">ProductGroup</code> شامل <code dir="ltr">brand</code>، <code dir="ltr">gtin/sku</code> و <code dir="ltr">priceValidUntil</code>
- شفافیت سیاست ارسال و مرجوعی (<code dir="ltr">hasMerchantReturnPolicy</code> و <code dir="ltr">shippingDetails</code>)

همچنین توابع <code dir="ltr">generate_llms_txt</code>، <code dir="ltr">validate_llms_txt</code> و <code dir="ltr">check_llms_txt_links</code> ساخت، اعتبارسنجی ساختاری و تست زنده لینک‌های <code dir="ltr">/llms.txt</code> را پوشش می‌دهند.

---

## ۳. استفاده از طریق سرور MCP (`bazaar_audit_seo_geo`)
ایجنت‌های متصل (Antigravity، Claude، Codex، Cursor) می‌توانند ابزار فقط‌خواندنی <code dir="ltr">bazaar_audit_seo_geo</code> را با هر ترکیبی از ورودی‌های <code dir="ltr">robots_txt</code>، <code dir="ltr">urls</code>، <code dir="ltr">page_html</code>، <code dir="ltr">llms_txt</code> و <code dir="ltr">catalog_pages</code> صدا بزنند.

---

## ۴. استفاده مستقیم در وردپرس / ووکامرس (`v0.6.0`)
با نصب فایل <code dir="ltr">packages/woocommerce-plugin/bazaar-radar-woocommerce.zip</code> بدون نیاز به کدنویسی و بدون هیچ افت سرعتی روی صفحات مشتری، این امکانات مستقیم در پیشخوان وردپرس فعال می‌شوند:
- سرو <code dir="ltr">/llms.txt</code> با **کش ۶ ساعته <code dir="ltr">Transient + ETag/304</code>** (قابل تنظیم برای معرفی فروشگاه و لینک‌های ارسال/مرجوعی + دکمه پاک‌سازی کش).
- حاکمیت اختیاری <code dir="ltr">robots.txt</code> برای تفکیک ربات‌های جستجوی AI از ربات‌های آموزش مدل.
- گزارش یک‌کلیکه در **ووکامرس ← Bazaar Radar AI** شامل **میانگین امتیاز GEO (۰ تا ۱۰۰)**، تشخیص هم‌نوع‌خواری عنوان، آمار صفحات ناموجود (OOS)، کمبود برند/GTIN و لینک مستقیم ویرایش هر محصول خطادار.

</div>
