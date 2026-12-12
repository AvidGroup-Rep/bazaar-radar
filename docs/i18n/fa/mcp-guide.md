<div dir="rtl">

# راهنمای اتصال MCP، UCP و AP2 (`v0.7.0`)

بازار رادار **۹ ابزار استاندارد MCP** با برچسب‌های امنیتی <code dir="ltr">MIOU-Safe-v1</code> روی <code dir="ltr">stdio</code> یا <code dir="ltr">Streamable HTTP</code> (<code dir="ltr">POST /mcp/</code>) به‌همراه <code dir="ltr">GET /.well-known/ucp</code> ارائه می‌دهد و به هیچ کلید API خارجی نیاز ندارد.

## راه‌اندازی سریع (مستقیم از PyPI)

### Antigravity و Claude Desktop (`mcp_config.json`)
</div>

<div dir="ltr">

```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": ["bazaar-radar", "mcp", "--transport", "stdio"]
    }
  }
}
```

</div>

<div dir="rtl">

### OpenAI Codex (`~/.codex/config.toml`)
</div>

<div dir="ltr">

```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["bazaar-radar", "mcp", "--transport", "stdio"]
```

</div>

<div dir="rtl">

### اجرای HTTP + کشف خودکار `/.well-known/ucp`
</div>

<div dir="ltr">

```bash
uvx bazaar-radar serve --host 127.0.0.1 --port 8088
curl -s http://127.0.0.1:8088/.well-known/ucp
```

</div>

<div dir="rtl">

## جدول هر ۹ ابزار MCP

| ابزار | فقط‌خواندنی | دسترسی وب | ورودی‌ها و خروجی اصلی |
| ---: | :---: | :---: | ---: |
| <code dir="ltr">bazaar_normalize_query</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | <code dir="ltr">query</code>، <code dir="ltr">locale</code> ← متن تمیز، مترادف‌ها و مبلغ دقیق <code dir="ltr">Decimal</code> |
| <code dir="ltr">bazaar_research_market</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | <code dir="ltr">query</code>، <code dir="ltr">rss_urls</code>، <code dir="ltr">web_urls</code>، <code dir="ltr">enable_web_search</code>، <code dir="ltr">window_days</code> ← نتایج ۳۰ روزه (جستجوی بدون API <code dir="ltr">SearXNG/ddgs</code> + هرس <code dir="ltr">BM25</code>) + <code dir="ltr">Alert Lane</code> |
| <code dir="ltr">bazaar_lint_feed</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | <code dir="ltr">items</code>، <code dir="ltr">locale</code>، **<code dir="ltr">spec</code> (<code dir="ltr">ucp\|acp\|both</code>)** ← گزارش <code dir="ltr">LintReport</code> |
| <code dir="ltr">bazaar_verify_offer_evidence</code> | <code dir="ltr">true</code> | <code dir="ltr">true</code> | <code dir="ltr">claims</code>، <code dir="ltr">seller_key</code>، <code dir="ltr">variant_id</code> ← رسید <code dir="ltr">SignedDecisionReceipt</code> امضاشده با <code dir="ltr">Ed25519</code> |
| <code dir="ltr">bazaar_assess_regret</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | <code dir="ltr">current_price_minor</code>، <code dir="ltr">price_history</code> ← تحلیل «الان بخرم یا صبر کنم؟» |
| <code dir="ltr">bazaar_check_compatibility</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | <code dir="ltr">texts</code>، <code dir="ltr">locale</code>، <code dir="ltr">user_constraints</code> ← هشدارهای سازگاری و تداخل الکترونیک و پوستی |
| <code dir="ltr">bazaar_audit_seo_geo</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | <code dir="ltr">robots_txt</code>، <code dir="ltr">urls</code>، <code dir="ltr">page_html</code>، <code dir="ltr">llms_txt</code>، <code dir="ltr">catalog_pages</code> ← ممیزی ربات‌های AI، فیلترها، هم‌نوع‌خواری، OOS و امتیاز GEO |
| <code dir="ltr">bazaar_catalog_search</code> | <code dir="ltr">true</code> | <code dir="ltr">false</code> | <code dir="ltr">query</code>، <code dir="ltr">locale</code>، <code dir="ltr">limit</code> ← جستجو در پلاگین‌های <code dir="ltr">ICatalogProvider</code> |
| <code dir="ltr">bazaar_create_checkout_link</code> | <code dir="ltr">false</code> | <code dir="ltr">false</code> | <code dir="ltr">seller_key</code>، <code dir="ltr">variant_id</code>، **<code dir="ltr">include_ap2_mandate_draft</code>** ← لینک خرید + پیش‌نویس اختیاری حکم <code dir="ltr">AP2</code> (صفر برداشت وجه) |

## تأیید امضای `Ed25519` روی رسید و حکم `AP2`
هر دو شیء <code dir="ltr">SignedDecisionReceipt</code> و <code dir="ltr">PurchaseMandateDraft</code> پیش از امضا با <code dir="ltr">RFC 8785</code> کانونیکال می‌شوند. سرویس‌های مقصد با <code dir="ltr">verify_decision_receipt()</code> و <code dir="ltr">verify_purchase_mandate_draft()</code> امضا، انقضا (<code dir="ltr">expires_at</code>) و هش کالا (<code dir="ltr">sku_sha256</code>) را به‌صورت Fail-Closed بررسی می‌کنند.

## پل MCP فروشگاه‌های ووکامرس (`v0.6.0`)
فروشگاه‌هایی که پلاگین یک‌کلیکه (<code dir="ltr">packages/woocommerce-plugin/bazaar-radar-woocommerce.zip</code>) را نصب کنند، مسیر فقط‌خواندنی <code dir="ltr">POST /wp-json/bazaar-radar/v1/mcp</code> را با ۳ ابزار برچسب‌گذاری‌شده (<code dir="ltr">woocommerce/list-products</code>، <code dir="ltr">woocommerce/get-product</code> و <code dir="ltr">woocommerce/store-info</code>) در کنار <code dir="ltr">/.well-known/ucp</code>، <code dir="ltr">/acp-feed</code> و <code dir="ltr">/llms.txt</code> در اختیار ایجنت‌ها می‌گذارند.

</div>
