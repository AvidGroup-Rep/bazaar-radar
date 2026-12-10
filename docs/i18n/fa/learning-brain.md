<div dir="rtl">

# مغز یادگیرنده فشرده و مقیاس‌پذیر (`v0.6.0`)

بیشتر دستیارهای خرید یا هرگز از تجربه دیروز یاد نمی‌گیرند یا با ذخیره لاگ‌های خام، دیتابیس را منفجر می‌کنند. بازار رادار هر شب رویدادهای ۴۸ ساعته را در ساختارهای آماری فوق‌فشرده تقطیر می‌کند که به‌طور پیش‌فرض **زیر ۱۰۰ مگابایت** می‌ماند — و با <code dir="ltr">StorageLimits.unlimited()</code> می‌تواند بدون سقف رشد کند.

## چگونه حجم حافظه کنترل می‌شود؟
1. **دیتابیس <code dir="ltr">SQLite</code> فشرده (<code dir="ltr">WITHOUT ROWID</code>):** فقط <code dir="ltr">simhash_i64</code> و <code dir="ltr">epoch_s</code> را نگه می‌دارد و به محض تأیید یک الگوی جدید، بایت‌های <code dir="ltr">actor_hashes_blob</code> را صفر می‌کند.
2. **فیلتر دو بایتی <code dir="ltr">CompactSlotFilter</code>:** اثرانگشت محتوای دیده‌شده را برای هر دسته با کمترین RAM نگه می‌دارد. در سرورهای تک‌سروره چند-Worker، مقدار <code dir="ltr">max_total_fingerprints=100_000</code> مصرف رم هر Worker را **زیر ۱۰ مگابایت** نگه می‌دارد.
3. **ساختار جریانی <code dir="ltr">LogQuantileSketch</code> (~۲ کیلوبایت):** چارک‌های قیمتی هر دسته (<code dir="ltr">p10</code>، <code dir="ltr">p50</code>، <code dir="ltr">p90</code>) را روی میلیون‌ها پیشنهاد در ~۲ کیلوبایت نگه می‌دارد و هم برای لینتر ۱۰/۱۰۰ برابری و هم برای رادار کف قیمت کالای فیک (<code dir="ltr">assess_offer_authenticity</code>) استفاده می‌شود.
4. **امتیاز اعتماد بیزین فروشنده (<code dir="ltr">O(1)</code>):** هر <code dir="ltr">seller_key</code> فقط با ۳ عدد و **نیمه‌عمر ۴۵ روزه** ردیابی می‌شود.
5. **ضدتسمیم <code dir="ltr">Quorum >= 5</code>:** هیچ مترادف یا الگوی جدیدی بدون تأیید حداقل ۵ کاربر مجزا (<code dir="ltr">actor_hash</code>) وارد حافظه نمی‌شود.

## فعال‌سازی رشد نامحدود
</div>

<div dir="ltr">

```python
from bazaar_radar.memory.sqlite_store import SqliteMemoryStore, StorageLimits

store = SqliteMemoryStore("brain.db", limits=StorageLimits.unlimited())
```

</div>
