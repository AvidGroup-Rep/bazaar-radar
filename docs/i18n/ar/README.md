<div align="center" dir="ltr">

[![Version](https://img.shields.io/badge/release-v0.4.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#لماذا-بنينا-بازار-رادار)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#أرقام-الأداء-والذاكرة)
[![Memory](https://img.shields.io/badge/storage_cap-%3C%3D_100_MB-7c3aed?style=flat-square)](#أرقام-الأداء-والذاكرة)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

</div>

<div dir="rtl">

# بازار رادار

أداة مفتوحة المصدر متعددة اللغات لتحليل بيانات التسوق، تنقية المراجعات من الإعلانات المنسوخة، فحص ملفات المنتجات للتجار، ذاكرة تعلم محدودة الحجم تحت مئة ميغابايت، وخادم <code dir="ltr">UCP-over-MCP</code> برخصة <span dir="ltr">Apache-2.0</span>.

اللغات: [English](../../../README.md) · [فارسی](../../../README.fa.md) · **العربية** · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

---

## لماذا بنينا بازار رادار؟

عندما تربط نموذجاً لغوياً عاماً بعمليات البحث عن المنتجات أو قوائم المتاجر المباشرة، تظهر ثلاث مشكلات واضحة منذ اليوم الأول:

1. **أخطاء العملات والأسعار باللهجة اليومية:** يكتب المتسوق مثلاً *«شاحن سريع تايب سي بأقل من 40 دولار»*، بينما تخطئ النماذج اللغوية الخام في تحويل العملات أو تخلط بين القدرة بالواط وسعة البطارية أو تسقط صفراً كاملاً من السعر.
2. **المقالات الترويجية والمراجعات المصطنعة:** نفس المراجعة المدفوعة المنشورة في خمسة عشر موقعاً، أو عشرون تقييماً بخمس نجوم في ساعة واحدة، تبدو للنموذج العادي كأنها إجماع حقيقي من المشترين.
3. **ملفات متاجر غير دقيقة:** خطأ مطبعي واحد يرفع السعر عشرة أضعاف، أو يختلف السعر في ملف الخلاصة عن صفحة الشراء الفعلية، أو تغيب المواصفات التقنية الأساسية.

يعالج بازار رادار هذه المشكلات الثلاث **بمنطق حتمي بالكامل** بلغة بايثون <span dir="ltr">3.12+</span>. جميع المسارات الحرجة تعمل في أقل من 5 مللي ثانية، دون قراءة أي ملفات تعريف ارتباط (<span dir="ltr">Cookies</span>) من المتصفح، مع حماية صارمة ضد هجمات <span dir="ltr">SSRF</span> عبر كل إعادة توجيه، وسقف تخزين ثابت تحت **100 ميغابايت**.

</div>

> [!IMPORTANT]
> **معمارية أصلية لنموذج المضيف — <mark>دون الحاجة لأي مفتاح API داخلي</mark>**
>
> عند تشغيل بازار رادار كخادم <code dir="ltr">MCP</code> أو <code dir="ltr">Agent Skill</code> داخل <span dir="ltr">Antigravity</span> أو <span dir="ltr">Claude</span> أو <span dir="ltr">Codex</span> أو <span dir="ltr">Cursor</span>، فإن **نموذجك المضيف هو الذي يتولى الاستنتاج فعلياً**. استدعاء نموذج لغوي ثانٍ داخل أداة <code dir="ltr">MCP</code> يضاعف فاتورة الرموز، ويضيف ثواني من التأخير، ويعطل التشغيل السريع عبر <code dir="ltr">uvx</code>. لذلك يبقى بازار رادار حتمياً ومحلياً وفورياً، مع ترك منفذ <code dir="ltr">ILlmRouter</code> الاختياري مفتوحاً لمن يحتاج التلخيص من سطر الأوامر.

<div dir="rtl">

---

## لمن هذه الأداة؟

### أصحاب المتاجر ومتاجر ووكومرس

</div>

> [!TIP]
> **طريقتان بلا كتابة كود لربط متجرك بوكلاء التسوق الذكيين:**
>
> 1. **إضافة ووكومرس بنقرة واحدة (حجمها أقل من 9 كيلوبايت):** نزّل ملف <code dir="ltr">bazaar-radar-woocommerce.zip</code> من [إصدارات غيت هاب](https://github.com/AvidGroup-Rep/bazaar-radar/releases) وارفعه من لوحة تحكم ووردبريس. يحصل متجرك فوراً على <code dir="ltr">/.well-known/ucp</code>، ونقطة <code dir="ltr">MCP</code> للقراءة فقط، وتخزين مؤقت <code dir="ltr">ETag/304</code>، وبيانات <code dir="ltr">ProductGroup JSON-LD</code>، وفاحص مدمج لأخطاء الأسعار.
> 2. **فاحص الويب المجاني لملفات المنتجات:** الصق ملف الخلاصة (<span dir="ltr">JSON</span>) لاكتشاف أخطاء العشرة أضعاف، والمواصفات المفقودة، واختلاف السعر عن صفحة المنتج المباشرة.

<div dir="rtl">

لتشغيل فاحص الويب محلياً ثم فتح الرابط <code dir="ltr">http://127.0.0.1:8088/linter</code> في المتصفح:

</div>

<div dir="ltr">

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
```

</div>

<div dir="rtl">

### المتسوقون ومساعدو الشراء

- **فصل الحقائق عن الدعاية:** يُصنَّف كل ادعاء حول المنتج وفق معيار <code dir="ltr">W3C PROV-O</code> إلى موثق من الشركة المصنعة، أو ادعاء من البائع، أو متعارض، أو غير معروف.
- **عزل المحتوى المكرر وحلقات التقييمات:** يدمج النصوص الترويجية المتشابهة عبر <code dir="ltr">SimHash</code> و <code dir="ltr">MinHashLSH</code>، ويكشف موجات المراجعات المنسقة بتحليل الرسوم البيانية عبر <code dir="ltr">NetworkX</code>.
- **حماية قرار الشراء وكشف الخصومات الوهمية:** يقارن السعر بحركة آخر 30 يوماً، ويكشف رفع السعر قبل التخفيضات خلال 60 إلى 90 يوماً (<code dir="ltr">detect_fake_discount</code>)، ويحسب التكلفة النهائية الحقيقية شاملة الشحن ورسوم التقسيط (<code dir="ltr">calculate_total_landed_cost</code>).
- **إيصالات قرار موقّعة رقمياً:** إمكانية إصدار إيصال بتوقيع <code dir="ltr">Ed25519</code> يحفظ السعر الدقيق والبائع والوقت الفعلي للفحص.

---

## التثبيت والربط عبر <span dir="ltr">MCP</span>

</div>

<div dir="ltr">

```bash
# التثبيت كمهارة Agent Skill لبيئات Antigravity و Claude Code و Codex و Cursor
npx skills add AvidGroup-Rep/bazaar-radar

# أو تثبيت أداة سطر الأوامر وخادم MCP عالمياً عبر uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

</div>

<div dir="rtl">

### إعداد خادم <span dir="ltr">MCP</span> لبيئات <span dir="ltr">Antigravity</span> و <span dir="ltr">Claude Desktop</span>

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

### أدوات <span dir="ltr">MCP</span> السبع (<code dir="ltr">MIOU-Safe-v1</code>)

| الوظيفة | اسم الأداة | للقراءة فقط | وصول للشبكة |
| ---: | :---: | :---: | :---: |
| تنظيف النص والمترادفات <code dir="ltr">O(n)</code> واستخراج العملة بدقة | <code dir="ltr">bazaar_normalize_query</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| بحث سوقي لآخر 30 يوماً مع تنقية الدعاية ومسار التنبيهات العاجلة | <code dir="ltr">bazaar_research_market</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| فحص أخطاء العشرة أضعاف والمواصفات الناقصة وحداثة السعر | <code dir="ltr">bazaar_lint_feed</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| مطابقة الأدلة <code dir="ltr">W3C PROV-O</code> وتوقيع إيصال <code dir="ltr">Ed25519</code> | <code dir="ltr">bazaar_verify_offer_evidence</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> |
| تقييم قرار الشراء الآن أو الانتظار بناءً على آخر 30 يوماً | <code dir="ltr">bazaar_assess_regret</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| البحث في الكتالوج عبر إضافات <code dir="ltr">ICatalogProvider</code> المسجلة | <code dir="ltr">bazaar_catalog_search</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> |
| إنشاء رابط إتمام شراء قابل للتكرار دون خصم مالي تلقائي | <code dir="ltr">bazaar_create_checkout_link</code> | <code dir="ltr">false</code> | <code dir="ltr">false</code> |

---

## أرقام الأداء والذاكرة

مقاسة محلياً على بايثون <span dir="ltr">3.12</span> داخل اختبارات الأداء:

| المسار أو حد الذاكرة | القياس الفعلي (<span dir="ltr">p95</span>) | الحد الأقصى | النتيجة |
| ---: | :---: | :---: | :---: |
| توحيد الاستعلام واستخراج العملة | $\color{#0284c7}{\textsf{0.28 ms}}$ | <code dir="ltr">&lt; 2.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| تنقية المحتوى المكرر (<code dir="ltr">SimHash</code> و <code dir="ltr">MinHashLSH</code> لـ 20 مستنداً) | $\color{#0284c7}{\textsf{2.75 ms}}$ | <code dir="ltr">&lt; 5.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| تحديث ثقة البائع (<code dir="ltr">O(1)</code>) | $\color{#0284c7}{\textsf{0.003 ms}}$ | <code dir="ltr">&lt; 1.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| توقيع والتحقق من إيصال <code dir="ltr">Ed25519</code> | $\color{#0284c7}{\textsf{0.19 ms}}$ | <code dir="ltr">&lt; 1.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| فحص ملف متجر يحتوي 100 منتج | $\color{#0284c7}{\textsf{1.05 ms}}$ | <code dir="ltr">&lt; 120.0 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| استخراج بصمة المنتج بين المتاجر دون نموذج لغوي | $\color{#0284c7}{\textsf{0.018 ms}}$ | <code dir="ltr">&lt; 0.5 ms</code> | $\color{#16a34a}{\textsf{PASS}}$ |
| إجمالي حجم الذاكرة بعد محاكاة 10 ملايين حدث سنوياً | $\color{#7c3aed}{\textsf{< 50 MB}}$ | <code dir="ltr">&lt; 100 MB</code> | $\color{#16a34a}{\textsf{PASS}}$ |

---

## إضافة حزمة اللغة العربية (<code dir="ltr">locales/ar/</code>)

يأتي بازار رادار بحزم مدمجة للغتين الإنجليزية والفارسية (<code dir="ltr">en</code> و <code dir="ltr">fa</code>)، ويمكنك إضافة حزمة اللغة العربية الكاملة في أقل من 30 دقيقة **دون تعديل سطر واحد من كود بايثون**. يكفي إنشاء خمسة ملفات قياسية داخل <code dir="ltr">locales/ar/</code> باتباع الدليل التفصيلي في [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md).

### روابط ومستندات إضافية

- **المعمارية التقنية:** [English](../en/architecture.md) · [فارسی](../fa/architecture.md)
- **دليل <span dir="ltr">MCP</span> و <span dir="ltr">UCP</span>:** [English](../en/mcp-guide.md) · [فارسی](../fa/mcp-guide.md)
- **المخططات والأمان:** [مخططات JSON](../../schemas/) · [سياسة الأمان](../../../SECURITY.md) · [دليل المساهمة](../../../CONTRIBUTING.md) · [رخصة Apache-2.0](../../../LICENSE)

</div>
