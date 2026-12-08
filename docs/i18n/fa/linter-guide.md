<div dir="rtl">

# راهنمای فید لینتر فروشندگان (`fa`)

فید لینتر بازار رادار خطاهای رایج کاتالوگ فروشندگان را به‌صورت کاملاً قطعی تشخیص می‌دهد:

1. **خطای ۱۰ برابری ریال/تومان (`CURRENCY_SCALE_MISMATCH_10X`):** مقایسه قیمت با میانه دسته‌بندی (برای دسته‌های دارای حداقل ۵ کالا).
2. **کمبود مشخصه فنی الزامی (`MISSING_REQUIRED_SPEC`):** بررسی مشخصات تعریف‌شده در `locales/fa/category_specs.yaml`.
3. **عبارت مبهم بدون عدد دقیق (`VAGUE_CLAIM_WITHOUT_SPEC`):** مانند «فست شارژ» بدون وارد کردن `wattage_w`.
4. **تازگی قیمت (`STALE_PRICE_OBSERVATION`):** هشدار برای قیمت‌های قدیمی‌تر از ۲۴ ساعت.
5. **راستی‌آزمایی زنده صفحه مقصد (`--check-destination` یا `check_destination: true`):** خواندن امن `JSON-LD` (`schema.org/Offer`) با `SafeFetcher` و تشخیص اختلاف قیمت (`DESTINATION_PRICE_DRIFT`) یا ناموجود بودن (`OUT_OF_STOCK_MISMATCH`).

```bash
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa --check-destination --json
```

</div>
