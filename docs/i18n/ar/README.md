<div align="center" dir="ltr">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#لماذا-بنينا-بازار-رادار)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#سرعة-الأداء)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

</div>

<div dir="rtl">

# بازار رادار (`Bazaar Radar`)

**محرك حتمي وسريع لذكاء التسوق لوكلاء الذكاء الاصطناعي والمتاجر الإلكترونية — بدون أي مفتاح API، وفي أقل من 5 مللي ثانية.**

اللغات: [English](../../../README.md) · [فارسی](../../../README.fa.md) · **العربية** · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

---

## لماذا بنينا بازار رادار؟

عندما تربط نموذجاً لغوياً مباشرة بملفات المنتجات أو صفحات التسوق، تظهر نفس الأخطاء المكلفة من الساعة الأولى:

- **صفر واحد مفقود يفسد الكتالوج:** شاحن بسعر 30 دولاراً يُسعَّر خطأً بـ 300 دولار، أو عبوة 500 غرام تنكمش بصمت إلى 420 غرام بنفس السعر — ويظل النموذج يصفها بأنها صفقة ممتازة.
- **التقييمات الوهمية والمقالات الدعائية تخدع النموذج:** عشرون تقييم خمس نجوم في ساعة واحدة أو مراجعة مدفوعة منسوخة عبر خمس عشرة مدونة تبدو للنموذج وكأنها رأي حقيقي للمشترين.
- **دمج المتغيرات الخاطئ والسلع المقلدة:** يُدمج سيروم 30 مل مع 50 مل، أو يُعرض باوربانك 20,000 مللي أمبير بوزن مستحيل فيزيائياً (110 غرام) دون أي تحذير.

**يعالج بازار رادار كل ذلك بشكل حتمي في بايثون <code dir="ltr">3.12+</code>:** مسارات سريعة تحت **5 مللي ثانية**، دون قراءة ملفات تعريف الارتباط، مع حماية <code dir="ltr">SSRF</code> صارمة وذاكرة <code dir="ltr">SQLite</code> مضغوطة تحت 100 ميغابايت افتراضياً.

</div>

> [!IMPORTANT]
> **يعمل مع نموذجك المضيف مباشرة — <mark>صفر مفاتيح API مطلوبة</mark>**
>
> يعمل بازار رادار كخادم <code dir="ltr">MCP</code> (9 أدوات موثّقة) أو <code dir="ltr">Agent Skill</code> محلياً بالكامل داخل <span dir="ltr">Antigravity</span> و<span dir="ltr">Claude</span> و<span dir="ltr">Codex</span> و<span dir="ltr">Cursor</span> دون استدعاء نموذج ثانٍ يضاعف الفاتورة.

<div dir="rtl">

## أبرز المزايا (الإصدار `v0.7.0`)
- **فحص مزدوج لملفات المتاجر (<code dir="ltr">Google UCP + OpenAI/Stripe ACP 2026</code>) + إضافة <span dir="ltr">WooCommerce</span> بنقرة واحدة:** اجعل متجرك مقروءاً لـ <span dir="ltr">Gemini</span> و<span dir="ltr">ChatGPT Shopping</span> معاً عبر <code dir="ltr">/acp-feed</code> و<code dir="ltr">/llms.txt</code> المخزّنين مؤقتاً (<code dir="ltr">Transient + ETag/304</code>) وحوكمة <code dir="ltr">robots.txt</code> الاختيارية دون أي إبطاء لصفحات العملاء.
- **حزمة سئو التجارة الإلكترونية و<code dir="ltr">GEO</code> (<code dir="ltr">bazaar_audit_seo_geo</code> + <code dir="ltr">seo-audit</code>):** تدقيق <code dir="ltr">robots.txt</code> (فصل روبوتات البحث عن روبوتات التدريب)، كشف تضخم الفلاتر (<code dir="ltr">Facet Bloat</code>) وتكرار الصفحات (<code dir="ltr">Cannibalization</code>)، حماية الصفحات غير المتوفرة (<code dir="ltr">OOS</code>) وتقييم جاهزية الاستشهاد (<code dir="ltr">GEO 0–100</code>).
- **مطابقة المنتجات مع فيتو المواصفات (<code dir="ltr">Spec-Veto ER</code>):** يمنع دمج الأحجام أو الألوان أو العبوات المختلفة (<code dir="ltr">30ml ≠ 50ml</code>، <code dir="ltr">2-pack ≠ 4-pack</code>) ويدعم المطابقة الدقيقة عبر <code dir="ltr">GTIN/MPN</code>.
- **التحقق الرياضي من <code dir="ltr">GS1 / GTIN</code> + جسر <span dir="ltr">Open Beauty, Food & Products Facts</span>:** يرفض الباركودات غير الصالحة وأكواد الميزان الداخلية في <code dir="ltr">< 0.01 ms</code> ويجلب العلامة التجارية والمكونات تلقائياً دون مفتاح API.
- **سعر الوحدة وكاشف تقليص العبوة (<code dir="ltr">Shrinkflation</code>):** يحسب السعر لكل 100 غرام / 100 مل / قطعة ويكشف الزيادة المخفية في سعر الوحدة.
- **رادار المنتجات المقلدة والتناقض الفيزيائي:** يكشف التناقض بين العنوان «أصلي» والوصف «هاي كوبي / بدون علبة» والمواصفات المستحيلة فيزيائياً.
- **قواعد التوافق والتعارض (<code dir="ltr">bazaar_check_compatibility</code>):** تنبيهات فورية للإلكترونيات (<code dir="ltr">E-Marker</code>، <code dir="ltr">PPS</code>، شاحن غير مرفق) والعناية بالبشرة (تعارض الريتينول مع <code dir="ltr">AHA/BHA</code>).
- **إيصالات موقّعة <code dir="ltr">Ed25519</code> ومسودات تفويض شراء <span dir="ltr">Google AP2</span>:** إثبات مشفّر للسعر الأقصى وتاريخ الصلاحية دون أي سحب مالي تلقائي.
- **بحث سوق 30 يوماً بدون API (<code dir="ltr">SearXNG / ddgs</code>) + تشذيب <code dir="ltr">BM25</code> + فحص <code dir="ltr">HTTP/2</code> متعدد الصيغ:** يستخرج <code dir="ltr">JSON-LD</code> و<code dir="ltr">Microdata</code> و<code dir="ltr">OpenGraph</code> في <code dir="ltr">0.15 ms</code>، يزيل ~78% من ضجيج الصفحات عبر <code dir="ltr">BM25</code>، يكشف الخصومات الوهمية (60–90 يوماً) ويراقب انخفاض السعر بعد الشراء.
- **وضع المكتبة المدمجة + موصلات رسمية + مزامنة أسبوعية لمخططات Google:** يعمل مباشرة داخل FastAPI/Taskiq بأقل من 10 ميغابايت RAM، مع موصلات Shopify/WooCommerce ومراقبة أسبوعية لتحديثات Schema.org.

## التثبيت والتشغيل السريع
</div>

<div dir="ltr">

```bash
# Run immediately via uvx (PyPI)
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt

# Install as Python package or Agent Skill
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

</div>

<div dir="rtl">

## سرعة الأداء
تعمل المسارات الأساسية بين `0.01 ms` و`2.75 ms` (واختبار 60 طلباً متزامناً بمتوسط `3.33 ms` وصفر أخطاء). راجع [النسخة الإنجليزية الكاملة](../../../README.md) للوثائق التفصيلية وروابط المخططات.

</div>
