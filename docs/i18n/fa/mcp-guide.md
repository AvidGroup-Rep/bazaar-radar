<div dir="rtl">

# راهنمای سرور MCP و مانیفست UCP (`fa`)

## ۱. کشف سرویس (`GET /.well-known/ucp`)

با اجرای `uv run bazaar-radar serve --host 127.0.0.1 --port 8088` مسیر `GET /.well-known/ucp` نسخه پروتکل `2026-01`، زبان‌های پشتیبانی‌شده (`en`، `fa`)، نقطه اتصال `/mcp/` (با پروفایل `MIOU-Safe-v1`) و هر ۷ ابزار را معرفی می‌کند.

## ۲. روش‌های اتصال

- **حالت `stdio` (مناسب Antigravity و Claude Desktop):**
  ```bash
  uv run bazaar-radar mcp --transport stdio
  ```
- **حالت Streamable HTTP (`POST /mcp/`):**
  ```bash
  uv run bazaar-radar serve --host 127.0.0.1 --port 8088
  ```
- **پل تایپ‌اسکریپت (`packages/mcp-ts-bridge`):**
  ```bash
  cd packages/mcp-ts-bridge && npm install && npm run build
  BAZAAR_RADAR_MCP_URL=http://127.0.0.1:8088/mcp/ npm start
  ```

## ۳. رسید امضاشده `W3C PROV-O`

ابزار `bazaar_verify_offer_evidence` ادعاهای فروشنده و سازنده را تطبیق داده و یک رسید `SignedDecisionReceipt` با امضای `Ed25519` و کلید عمومی `public_key_b64` برای راستی‌آزمایی آفلاین برمی‌گرداند.

## ۴. کانکتورهای رسمی آماده و پل اختیاری MCP بیرونی (`bazaar_radar.connectors`)

برای جلوگیری از **تورم ابزار (`Tool Bloat`)** و **مسموم‌سازی ابزار (`Tool Poisoning`)**، هیچ MCP شخص ثالثی به‌صورت پیش‌فرض به LLM معرفی نمی‌شود:
- **`WooCommerceMcpCatalogAdapter` (`ICatalogProvider`):** اتصال به پلاگین رسمی وردپرس (`/wp-json/mcp`) با `Application Password` و محافظت `SSRFGuard`.
- **`ShopifyUcpCatalogAdapter` (`ICatalogProvider`):** کشف `GET /.well-known/ucp` و فراخوانی `POST /api/ucp/mcp` با هدر `UCP-Agent`.
- **`ExternalMcpBridge` (`ISourceProvider`، پیش‌فرض `enabled=False`):** اتصال سرورهای MCP بیرونی صرفاً با `Allowlist` صریح، بررسی `SSRFGuard` در هر ریدایرکت، اجبار `readOnlyHint=true` (`MIOU-Safe`) و پاک‌سازی ضد-مسموم‌سازی پیش از ورود به پایپ‌لاین ضد رپورتاژ و `PROV-O`.

</div>
