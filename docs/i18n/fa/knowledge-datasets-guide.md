<div dir="rtl">

# راهنمای افزودن دسته‌بندی، مترادف و تکامل دیتاست‌های دانش در بازار رادار

دقت «بازار رادار» در فهم جستجوی محاوره‌ای، معاینه‌فنی فید فروشندگان، ادغام کالاها بین سایت‌ها و حذف رپورتاژ، داخل کدهای سخت‌کد پایتون قفل نشده است؛ بلکه از **۸ فایل متنی و استاندارد** زیر پوشهٔ <code dir="ltr">locales/&lt;lang&gt;/</code> خوانده می‌شود. هر کاربر، فروشگاه ووکامرسی یا تیم محصول می‌تواند این دیتاست‌ها را متناسب با حوزهٔ کاری خودش به‌روزرسانی و غنی کند تا بدون تغییر یک خط کد پایتون، خروجی بسیار دقیق‌تری بگیرد.

</div>

> [!TIP]
> **دو روش برای سفارشی‌سازی و ارتقای دیتاست‌ها:**
> 1. **ویرایش مستقیم فایل‌های <code dir="ltr">locales/&lt;lang&gt;/</code>:** مناسب نصب‌های شخصی یا مشارکت در مخزن متن‌باز.
> 2. **تزریق در زمان اجرا با <code dir="ltr">register_locale_overlay()</code>:** مناسب فروشگاه‌ها و مارکت‌پلیس‌هایی که می‌خواهند درخت دسته‌بندی یا برندهای اختصاصی خود را جدا و خصوصی نگه دارند تا هنگام آپدیت <code dir="ltr">bazaar-radar</code> هیچ تداخلی پیش نیاید.

<div dir="rtl">

---

## ۱. کدام فایل دانش روی کدام خروجی اثر می‌گذارد؟

| فایل دیتاست | وضعیت | به‌روزرسانی آن چه چیزی را بهتر می‌کند؟ |
| ---: | :---: | ---: |
| <code dir="ltr">synonyms.json</code> | الزامی | تبدیل اصطلاحات محاوره‌ای و غلط‌های رایج خریداران به کلیدهای یکتا (دقت جستجو و نرخ هیت کش). |
| <code dir="ltr">category_specs.yaml</code> | الزامی | مشخصات فنی الزامی، شعارهای مبهم و بازهٔ قیمت هر دسته‌بندی (دقت معاینه‌فنی فید فروشنده). |
| <code dir="ltr">slop_patterns.yaml</code> | الزامی | الگوهای رپورتاژ، نظرات بی‌محتوای ارسال/بسته‌بندی و سیگنال‌های عیب و تقلبی بودن کالا. |
| <code dir="ltr">currency_rules.yaml</code> | الزامی | واحدهای پول، مخفف‌های عامیانه مثل «میل» و «تومن» و جداکننده‌های اعشار و هزارگان. |
| <code dir="ltr">messages.yaml</code> | الزامی | متن خطاها، گزارش‌های <span dir="ltr">CLI</span> و رابط وب معاینه‌فنی به زبان همان کشور. |
| <code dir="ltr">brand_aliases.json</code> | اختیاری | نگاشت نام فارسی، انگلیسی و غلط‌های املایی برندها به یک کلید یکتا در <code dir="ltr">CanonicalEntityMatcher</code>. |
| <code dir="ltr">category_taxonomy.json</code> | اختیاری | نگاشت صدها یا هزاران زیرشاخهٔ دسته‌بندی به الگوهای پایهٔ <code dir="ltr">category_specs.yaml</code> در زمان <code dir="ltr">O(1)</code>. |
| <code dir="ltr">compatibility_rules.yaml</code> | اختیاری | قواعد سازگاری و تداخل تخصصی الکترونیک (<code dir="ltr">PD/PPS/E-Marker</code>، نبود آداپتور) و پوستی (رتینول + <code dir="ltr">AHA/BHA</code>) که زیر <code dir="ltr">0.05 ms</code> توسط <code dir="ltr">bazaar_check_compatibility</code> اجرا می‌شوند. |

---

## ۲. افزودن یا اصلاح دسته‌بندی‌ها (<code dir="ltr">category_specs.yaml</code> و <code dir="ltr">category_taxonomy.json</code>)

اگر فروشگاه شما در یک صنف خاص فعالیت می‌کند (مثلاً قهوهٔ تخصصی، تجهیزات پزشکی یا قطعات خودرو)، کافی است یک بلوک جدید به <code dir="ltr">locales/fa/category_specs.yaml</code> اضافه کنید تا فید لینتر بلافاصله مشخصات جاافتاده و خطاهای ۱۰ برابری قیمت را در آن صنف بشناسد:

</div>

<div dir="ltr">

```yaml
categories:
  specialty_coffee:
    required_specs:
      - key: weight_g
        type: number
        unit: g
      - key: roast_level
        type: enum
        allowed_values: ["light", "medium", "dark"]
    vague_terms:
      - phrase: "رست حرفه‌ای"
        requires_spec: roast_level
      - phrase: "بسته اقتصادی"
        requires_spec: weight_g
    expected_price_band:
      currency: IRT
      min: 200000
      max: 8000000
```

</div>

<div dir="rtl">

### پوشش صدها یا هزاران زیرشاخه بدون تکرار قوانین (وراثت الگو)

نیازی نیست مشخصات فنی را برای هزاران دستهٔ برگ تکرار کنید. کافی است چند ده الگوی پایه (<span dir="ltr">Archetype</span>) در <code dir="ltr">category_specs.yaml</code> داشته باشید و همهٔ زیرشاخه‌های فروشگاهتان را در <code dir="ltr">locales/fa/category_taxonomy.json</code> به آن‌ها وصل کنید:

</div>

<div dir="ltr">

```json
{
  "locale": "fa",
  "version": "1.0.0",
  "roots": ["food-grocery"],
  "categories": {
    "ethiopian-single-origin-coffee": {
      "name": "قهوه تک‌خاستگاه اتیوپی",
      "parent": "food-grocery",
      "archetype": "specialty_coffee"
    }
  }
}
```

</div>

<div dir="rtl">

تابع <code dir="ltr">resolve_category_spec()</code> هم اسلاگ انگلیسی و هم نام فارسی دسته را در <code dir="ltr">O(1)</code> می‌شناسد و قوانین <code dir="ltr">specialty_coffee</code> را به‌طور خودکار روی آن اجرا می‌کند.

---

## ۳. غنی‌سازی مترادف‌های محاوره‌ای (<code dir="ltr">synonyms.json</code>)

هر عبارتی که مشتریان فروشگاه شما در جستجو تایپ می‌کنند (مثل *«کله شارژر»*، *«سرخ‌کن بدون روغن»*، *«ضدآفتاب بی‌رنگ»* یا *«لنت جلو»*) را به <code dir="ltr">locales/fa/synonyms.json</code> اضافه کنید:

</div>

<div dir="ltr">

```json
{
  "locale": "fa",
  "version": "2.0.0",
  "synonyms": {
    "کله شارژر": "charger",
    "سرخ کن بدون روغن": "air_fryer",
    "ضد آفتاب بی رنگ": "untinted_sunscreen",
    "های کپی": "replica_high_copy"
  }
}
```

</div>

<div dir="rtl">

- تمام مترادف‌ها یک‌بار داخل یک ماشین <span dir="ltr">Aho-Corasick</span> با پیچیدگی <code dir="ltr">O(n)</code> کامپایل می‌شوند؛ بنابراین حتی با ۵۰۰+ عبارت، زمان اجرا زیر ۱ میلی‌ثانیه می‌ماند.
- تکامل این فایل هم‌زمان نرخ اصابت کش (<code dir="ltr">build_canonical_cache_key</code>) را هم بالا می‌برد و هزینه‌های هوش مصنوعی بعدی را کم می‌کند.

---

## ۴. افزودن املاهای مختلف برندها (<code dir="ltr">brand_aliases.json</code>)

فروشگاه‌های مختلف یک برند را به چند شکل می‌نویسند (مثلاً *«شیائومی»*، *«شیاومی»*، *«شیامی»* یا *«لاروش پوزای»* و *«لاروش پوزه»*). افزودن این املاها به <code dir="ltr">locales/fa/brand_aliases.json</code> باعث می‌شود <code dir="ltr">CanonicalEntityMatcher</code> بدون نیاز به مدل زبانی کالاهای یکسان را دقیق ادغام کند:

</div>

<div dir="ltr">

```json
{
  "locale": "fa",
  "version": "1.0.0",
  "aliases": {
    "شیائومی": "xiaomi",
    "شیاومی": "xiaomi",
    "شیامی": "xiaomi",
    "لاروش پوزای": "la_roche_posay",
    "لاروش پوزه": "la_roche_posay"
  }
}
```

</div>

<div dir="rtl">

---

## ۵. تکامل فیلتر ضد رپورتاژ، نظرات بی‌محتوا و سیگنال‌های عیب (<code dir="ltr">slop_patterns.yaml</code>)

در فایل <code dir="ltr">locales/fa/slop_patterns.yaml</code> سه فهرست کلیدی دارید که می‌توانید متناسب با بازار خودتان تقویت کنید:

- **بخش <code dir="ltr">promotional_phrases</code>:** عبارت‌های تبلیغاتی تکراری و نظرات صرفاً مربوط به ارسال (مثل *«به دستم رسید هنوز تست نکردم»* یا *«بسته‌بندی خوب بود»*).
- **بخش <code dir="ltr">boilerplate_regexes</code>:** الگوهای <span dir="ltr">Regex</span> برای شناسایی رپورتاژهای سئو و پست‌های تبلیغاتی تلگرام و اینستاگرام.
- **بخش <code dir="ltr">caveat_signals</code>:** کلیدواژه‌های واقعیِ عیب و تقلبی بودن کالا (مثل *«فیک بود»*، *«پلمپ باز بود»*، *«تاریخ انقضا گذشته»*، *«بوی الکل»*، *«آبرفت»*) تا در جمع‌بندی نهایی برای خریدار حفظ شوند.

---

## ۶. افزودن مخفف‌های قیمت و ارز (<code dir="ltr">currency_rules.yaml</code>)

مخفف‌های رایج بازار (مثل «میل»، «تومانی»، «ریالی»، «هزاری») در <code dir="ltr">locales/fa/currency_rules.yaml</code> تعریف می‌شوند و به‌صورت خودکار با اسکیمای <code dir="ltr">currency_rules.schema.json</code> اعتبارسنجی می‌شوند.

---

## ۷. تزریق دیتاست اختصاصی فروشگاه بدون دستکاری هسته (<code dir="ltr">register_locale_overlay</code>)

اگر نمی‌خواهید درخت دسته‌بندی یا فهرست برندهای اختصاصی فروشگاهتان را داخل فایل‌های هستهٔ عمومی بریزید، هنگام بالا آمدن برنامه آن‌ها را به‌صورت <span dir="ltr">Overlay</span> ثبت کنید:

</div>

<div dir="ltr">

```python
from bazaar_radar.normalizer import register_locale_overlay

register_locale_overlay(
    "fa",
    synonyms={"پک هدیه قهوه": "coffee_gift_set"},
    brand_aliases={"برند اختصاصی من": "my_private_brand"},
    category_taxonomy={
        "single-origin-beans": {
            "name": "دانه قهوه تک‌خاستگاه",
            "parent": "food-grocery",
            "archetype": "specialty_coffee",
        }
    },
)
```

</div>

<div dir="rtl">

بلافاصله پس از فراخوانی، تمام کش‌های نرمال‌ساز، تطبیق برند و فید لینتر به‌طور خودکار با دیتاست جدید به‌روز می‌شوند.

---

## ۸. تکامل خودکار دیتاست‌ها در طول زمان (حلقهٔ خودآموزش)

علاوه بر ویرایش دستی، خود بازار رادار هم می‌تواند دیتاست‌ها را از ترافیک واقعی تکامل دهد:

- **ارتقای امن مترادف‌های جدید (<code dir="ltr">Quorum >= 5</code>):** موتور <code dir="ltr">SleepTimeConsolidator</code> فقط اصطلاحاتی را ارتقا می‌دهد که دست‌کم ۵ نشست یکتا (هش‌شده و بدون اطلاعات هویتی) آن را تأیید کرده باشند تا یک کاربر مخرب نتواند دیتاست را مسموم کند.
- **میانهٔ زندهٔ قیمت هر دسته (<code dir="ltr">LogQuantileSketch</code>):** با ثبت رویدادهای <code dir="ltr">price_observed</code>، میانهٔ قیمت هر دسته‌بندی در فضایی حدود ۲ کیلوبایت به‌روز می‌شود تا تشخیص خطای ۱۰ برابری همگام با تورم و نوسان بازار دقیق بماند.
- **رشد بدون سقف در صورت نیاز:** اگر می‌خواهید حافظهٔ یادگیرنده با افزایش داده‌ها بدون هیچ محدودیتی رشد کند، کافی است <code dir="ltr">StorageLimits.unlimited()</code> را به <code dir="ltr">SqliteCompactMemoryStore</code> بدهید.

---

## ۹. اعتبارسنجی تغییرات در ۲ ثانیه

پس از هر ویرایش روی فایل‌های پوشهٔ <code dir="ltr">locales/</code>، با دستور زیر مطمئن شوید ساختار اسکیما و سرعت مسیر داغ (`< 2 ms`) همچنان سالم است:

</div>

<div dir="ltr">

```bash
uv run pytest tests/unit/test_locale_packs.py tests/unit/test_fa_knowledge_pack.py -v
```

</div>
