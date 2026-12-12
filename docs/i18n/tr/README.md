<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Yapay zekâ alışveriş ajanları ve e-ticaret siteleri için hızlı, deterministik ticaret zekâsı — sıfır LLM API anahtarı, 5 ms altı yanıt.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#neden-bazaar-radar)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · **Türkçe** · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Neden Bazaar Radar?

Bir dil modelini doğrudan ürün beslemelerine veya alışveriş sayfalarına bağladığınızda ilk saat içinde aynı can sıkıcı hatalar çıkar:

- **Tek bir eksik sıfır kataloğu bozar:** `30$` şarj cihazı yanlışlıkla `300$` olarak listelenir veya `500 g` ürün aynı fiyata sessizce `420 g` olur; model yine de "harika fırsat" der.
- **Sahte yorumlar ve kopyala-yapıştır advertorial'lar modeli kandırır:** Aynı saatte yazılmış yirmi 5 yıldızlı yorum gerçek müşteri deneyimi gibi algılanır.
- **Yanlış varyant eşleştirmesi ve sahte ürünler:** `30 ml` serum `50 ml` ile birleşir ya da `110 g` ağırlığında `20.000 mAh` powerbank uyarısız geçer.

**Bazaar Radar bunların tamamını Python 3.12+ içinde deterministik olarak çözer.** Sıcak yollar **5 ms altında** çalışır, tarayıcı çerezlerini okumaz, her yönlendirmede `SSRF` kontrolü yapar ve harici **LLM API anahtarı gerektirmez**.

## Öne Çıkan Özellikler (`v0.7.0`)
- **Çift Protokol Feed Denetleyicisi (`Google UCP + OpenAI/Stripe ACP 2026`) & Tek Tıkla WooCommerce Eklentisi:** Mağazanızı hem Google Gemini hem ChatGPT Shopping için okunabilir yapın — `Transient + ETag/304` önbellekli `/acp-feed` ve `/llms.txt`, isteğe bağlı `robots.txt` yönetimi ve yönetim panelinde GEO puanı denetimi (müşteri sayfalarında sıfır yavaşlama).
- **E-Ticaret SEO ve GEO Denetimi (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`):** `robots.txt` içinde yapay zekâ arama ve eğitim botlarını ayırır; filtre URL şişmesini, anahtar kelime yamyamlığını (`Cannibalization`), stok dışı (`OOS`) sayfa değerini, GEO puanını (`0–100`) ve `/llms.txt` dosyasını denetler.
- **Spec-Veto Ürün Eşleştirme (`< 0.2 ms`):** `GTIN/MPN` bloklama ve sert özellik vetosu (`30ml != 50ml`, `2-pack != 4-pack`, `128GB != 256GB`).
- **GS1 / GTIN Doğrulama + Open Beauty, Food & Products Facts Köprüsü:** Hatalı ve mağaza içi tartı barkodlarını eler; kategoriye göre açık veri setlerinden otomatik marka ve içerik bilgisi çeker.
- **Birim Fiyat & Shrinkflation Koruması:** `100g / 100ml / 1 adet` birim fiyatlarını hesaplar ve gizli gramaj düşüşlerini yakalar.
- **Sahte Ürün, Repack & Fiziksel Tutarlılık Radarı:** Başlıkta "Orijinal" yazıp açıklamada "Grade A / Kutusuz" gizleyen ilanları ve fiziksel olarak imkânsız değerleri işaretler.
- **Uyumluluk ve Çakışma Kuralları (`bazaar_check_compatibility`):** Elektronik (`E-Marker`, `PPS`, kutuda adaptör yok) ve cilt bakımı (`Retinol + AHA/BHA`) uyarıları.
- **9 MCP Aracı + `Ed25519` İmzalı Makbuz ve `Google AP2` Satın Alma Taslağı:** Otomatik ödeme yapmadan kriptografik fiyat tavanı ve geçerlilik kanıtı üretir.
- **API'siz Arama (`SearXNG / ddgs`), `BM25` Budama (`0.43 ms`) & Çoklu Format `HTTP/2` Kontrolü:** `JSON-LD`, `Microdata` ve `OpenGraph` verilerini `0.15 ms` içinde çıkarır; RSS, web ve YouTube transkriptlerindeki gürültüyü ~%78 azaltır; sahte yorumları ve 60–90 günlük yapay indirimleri yakalar.
- **Tek Sunucu Kütüphane Modu, Resmi Bağlayıcılar ve Haftalık Google Şema Takibi:** FastAPI/Taskiq içinde `< 10 MB` RAM ile çalışır (`AIMD Recrawl` + `Layout Drift Guard`); Shopify/WooCommerce bağlayıcıları ve haftalık Schema.org güncelleme takibi içerir.

## Hızlı Kurulum
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Ayrıntılı MCP yapılandırması, kıyaslamalar ve şemalar için [İngilizce ana belgelendirmeye](../../../README.md) göz atın.
