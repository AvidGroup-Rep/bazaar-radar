<div dir="rtl">

# بازار رادار (Bazaar Radar)

جعبه ابزار متن‌باز (**Apache-2.0 Open-Core**) برای هوش تجاری چندزبانه، مقابله با محتوای تبلیغاتی و جعلی (Anti-Slop)، بررسی کیفیت فید فروشندگان (Merchant Feed Linter)، حافظه خودبهبودگر محدود به زیر ۱۰۰ مگابایت، تحلیل پشیمانی خرید و سرور `UCP-over-MCP` با پروفایل امنیتی `MIOU-Safe-v1`.

> زبان‌ها: [English](README.md) | **فارسی** | [العربية](docs/i18n/ar/README.md) | [Türkçe](docs/i18n/tr/README.md)

---

## مقایسه صادقانه با ابزارهای مشابه

| ویژگی | بازار رادار (متن‌باز) | اسکرپرهای غیررسمی / کوکی‌خوان | فراخوانی خام LLM |
| :--- | :---: | :---: | :---: |
| **امنیت `MIOU-Safe` (بدون خواندن کوکی مرورگر)** | بله (تضمین‌شده در CI) | خیر | — |
| **محافظت `SSRFGuard` در تمام ریدایرکت‌ها** | بله (Fail-Closed) | به‌ندرت | خیر |
| **تبدیل قطعی ریال/تومان/دلار/یورو (`Decimal`)** | بله (اثبات‌شده با Hypothesis) | شکننده | مستعد خطا |
| **تشخیص خطای ۱۰ برابری ریال/تومان در فید** | بله (میانه دسته‌بندی) | خیر | غیرقابل اعتماد |
| **ضد اسلاپ `SimHash` + `MinHashLSH` + حلقه نظرات** | بله (زیر ۵ میلی‌ثانیه برای ۲۰ سند) | خیر | هزینه توکن بالا |
| **رسید امضاشده `W3C PROV-O` با `Ed25519`** | بله (زیر ۱ میلی‌ثانیه) | خیر | خیر |
| **حافظه خودبهبودگر محدود به زیر ۱۰۰ مگابایت** | بله (`TTL 48h` + `Quorum >= 5`) | رشد نامحدود | بدون حافظه |
| **رتبه‌بندی بدون سوگیری تبلیغاتی (`Zero-Bias`)** | بله (آزمون رگرسیون) | خیر | آسیب‌پذیر |

---

## شروع سریع

```bash
uv sync --dev

# ۱. بررسی کیفیت فید فروشنده فارسی (تشخیص خطای ۱۰ برابری، کمبود مشخصات و عبارات مبهم)
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa

# ۲. نرمالایز کوئری فارسی و تبدیل قطعی ارز
uv run bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa

# ۳. اجرای یکپارچه‌ساز آفلاین حافظه (پاک‌سازی ۴۸ ساعته و ترویج مترادف با Quorum >= 5)
uv run bazaar-radar consolidate

# ۴. اجرای رابط وب راست‌به‌چپ (/linter)، مانیفست (/.well-known/ucp) و سرور MCP (/mcp/)
uv run bazaar-radar serve --host 127.0.0.1 --port 8088
```

### نمونه خروجی واقعی CLI

```json
{
  "original_query": "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان",
  "locale": "fa",
  "normalized_text": "شارژر فست شارژ تایپ سی تا 2.5 میلیون تومان",
  "expanded_text": "charger fast_charging usb_c تا 2.5 میلیون تومان",
  "canonical_terms": ["charger", "fast_charging", "usb_c"],
  "extracted_money": {
    "amount_minor": 2500000,
    "currency": "IRT",
    "original_text": "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان",
    "was_converted_from_rial": false,
    "confidence": 0.98
  }
}
```

---

## نصب به عنوان اسکیل (Skill) روی ایجنت‌های هوش مصنوعی
**(Google Antigravity، OpenAI Codex، Claude Code، Cursor و Gemini CLI)**

پروژه «بازار رادار» به‌صورت بومی از استاندارد باز **Agent Skills** پشتیبانی می‌کند (`skills/bazaar-radar/SKILL.md` و `.agents/skills/bazaar-radar/SKILL.md`) و بسته‌های زبانی (`fa` و `en`) درون پکیج آن بسته‌بندی شده‌اند تا بدون نیاز به کلون کردن ریپو، از هر پوشه‌ای اجرا شود.

### ۱. نصب تک‌خطی اسکیل برای همه ایجنت‌ها
```bash
npx skills add AvidGroup-Rep/bazaar-radar
```

### ۲. نصب سراسری ابزار خط فرمان و سرور MCP (پیشنهادی)
```bash
# نصب مستقیم و سراسری بدون نیاز به کلون کردن مخزن
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git

# تست از هر مسیر دلخواه
bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa
```

### ۳. نصب دستی اسکیل (بدون `npx`)
پوشه `skills/bazaar-radar/` را در مسیر اسکیل‌های ایجنت خود کپی کنید:
- **Antigravity / Codex / Cursor (در سطح پروژه):** `<your-project>/.agents/skills/bazaar-radar/`
- **Antigravity / Codex (در سطح سیستم):** `~/.agents/skills/bazaar-radar/`
- **Claude Code (در سطح سیستم):** `~/.claude/skills/bazaar-radar/`

---

## اتصال سریع به کلاینت‌های MCP (Antigravity / Codex / Claude / Cursor)

### Google Antigravity و Claude Desktop (بدون نیاز به کلون با `uvx`)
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

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["--from", "git+https://github.com/AvidGroup-Rep/bazaar-radar.git", "bazaar-radar", "mcp", "--transport", "stdio"]
```

### Cursor (از طریق Streamable HTTP)
```json
{
  "mcpServers": {
    "bazaar-radar-http": {
      "url": "http://127.0.0.1:8088/mcp/"
    }
  }
}
```

---

## مستندات فارسی و اسکیماها

- [معماری سیستم](docs/i18n/fa/architecture.md)
- [راهنمای MCP و UCP](docs/i18n/fa/mcp-guide.md)
- [راهنمای فید لینتر](docs/i18n/fa/linter-guide.md)
- [مغز خودبهبودگر محدود به زیر ۱۰۰ مگابایت](docs/i18n/fa/learning-brain.md)
- [افزودن زبان جدید](docs/i18n/ADD_NEW_LOCALE.md)
- [سیاست امنیتی (`MIOU-Safe-v1`)](SECURITY.md)

</div>
