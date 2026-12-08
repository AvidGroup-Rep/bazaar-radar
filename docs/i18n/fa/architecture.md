<div dir="rtl">

# معماری بازار رادار (`fa`)

بازار رادار بر پایه **معماری شش‌ضلعی (Hexagonal / Ports & Adapters)**، اصل **قطعی‌گرایی اول، LLM آخر** و **حافظه خودآموز با سقف سخت زیر ۱۰۰ مگابایت** طراحی شده است.

## نقشه جریان اجزای سیستم

```mermaid
flowchart TB
  subgraph INTERFACES["رابط‌های بیرونی"]
    CLI["رابط خط فرمان Typer (bazaar-radar)"]
    WEB["وب لینتر رایگان FastAPI (/linter و /api/v1/lint)"]
    MCP["سرور UCP-over-MCP (/mcp/، /.well-known/ucp و stdio)"]
  end

  subgraph CORE["هسته قطعی Open-Core (src/bazaar_radar/)"]
    NORM["normalizer/\nنرمال‌سازی فارسی/انگلیسی + Aho-Corasick + تبدیل دقیق ارز"]
    RES["research/\nتحقیق ۳۰ روزه چندمنبعی + مسیر هشدار بحران Alert Lane"]
    EV["evidence/\nSSRFGuard + SafeFetcher + SimHash/MinHashLSH + NetworkX + رسید Ed25519"]
    LINT["linter/\nخطای ۱۰ برابری ارز + چک‌لیست ویژگی + تطابق زنده مقصد JSON-LD"]
    MEM["memory/\nSQLite WAL (حذف ۴۸ ساعته + اعتماد بیزین O(1) + سقف ۵۰۰K LRU + DSPy)"]
    REG["regret/\nکاهش پشیمانی خلاف‌واقع + ایجنت سایه پس از خرید"]
  end

  subgraph PORTS["پورت‌های تزریق وابستگی (typing.Protocol) و Entry Points"]
    P1["ISourceProvider"]
    P2["ICatalogProvider"]
    P3["IGeoSlaProvider"]
    P4["ILlmRouter"]
    P5["ICompactMemoryStore"]
  end

  CLI --> CORE
  WEB --> CORE
  MCP --> CORE
  CORE --> PORTS
```

## اصول معماری غیرقابل نقض

1. **ایزوله‌سازی کامل Open-Core:** هسته عمومی هیچ وابستگی به کدهای خصوصی یا فروشگاه خاص ندارد. آداپتورهای تجاری صرفاً در پکیج‌های مجزا از طریق `[project.entry-points."bazaar_radar.plugins"]` ثبت شده و توسط `discover_plugins()` به شکل خودکار بارگذاری می‌شوند.
2. **قطعی‌گرایی اول، هوش مصنوعی آخر:** تبدیل ریال/تومان/دلار، تشخیص خطای ۱۰ برابری، به‌روزرسانی اعتماد بیزین (`H = 45` روز)، خوشه‌بندی `SimHash`/`MinHashLSH`، تحلیل حلقه نظرات جعلی، محاسبه پشیمانی و امضای `Ed25519` کاملاً دترمینیستیک و خارج از LLM اجرا می‌شوند.
3. **امنیت شبکه Fail-Closed:** `SSRFGuard` پیش از هر درخواست و در تک‌تک ریدایرکت‌ها (`max_redirects=3`) تمام IPهای غیرعمومی و محلی را مسدود می‌کند و `SafeFetcher` به `robots.txt` و نرخ درخواست هر دامنه پایبند است.
4. **چرخه عمر داده‌ها:** رویدادهای خام پس از ۴۸ ساعت پاک می‌شوند؛ قیمت/موجودی دارای TTL کوتاه و بررسی زنده مقصد است؛ و هر ادعا با استاندارد `W3C PROV-O` دارای زمان مشاهده و انقضاست.
5. **بسته‌های زبانی مستقل:** تمام قواعد بومی در `locales/<lang>/` قرار دارند و هنگام ساخت Wheel در `bazaar_radar/_locales/` بسته‌بندی می‌شوند تا اجرای `uvx` در هر پروژه‌ای بدون کلون کار کند.

</div>
