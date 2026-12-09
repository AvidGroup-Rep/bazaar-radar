<div align="center">

# Bazaar Radar

**Deterministik e-ticaret zekâsı, sahte yorum ve advertorial filtresi, mağaza feed denetleyici, 100 MB tavanlı öğrenen bellek ve `UCP-over-MCP` sunucusu.**

[![Version](https://img.shields.io/badge/release-v0.4.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#bazaar-radar-hangi-sorunu-çözer)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#performans-ve-bellek-ölçümleri)
[![Memory](https://img.shields.io/badge/storage_cap-%3C%3D_100_MB-7c3aed?style=flat-square)](#performans-ve-bellek-ölçümleri)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · **Türkçe** · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Bazaar Radar Hangi Sorunu Çözer?

Genel amaçlı bir dil modelini doğrudan canlı alışveriş sorgularına veya ham mağaza kataloglarına bağladığınızda üç hata ilk günden karşınıza çıkar:

1. **Günlük dildeki fiyat ve teknik özellik hataları:** Kullanıcılar *"49 dolar altı hızlı şarj Type-C powerbank"* gibi doğal ifadeler yazar; ham prompt'lar ise para birimlerini karıştırır, watt ile kapasiteyi birbirine katar veya fiyattan bir sıfır düşürür.
2. **Kopya tanıtım yazıları ve sahte yorumlar:** On beş bloga aynı anda basılan sponsorlu incelemeler veya aynı saat içinde atılan yirmi adet 5 yıldızlı yorum, sıradan sohbet botlarına gerçek kullanıcı görüşü gibi görünür.
3. **Bozuk mağaza feed'leri:** Tek bir sıfır hatası 300 TL'lik ürünü 3.000 TL gösterir, feed fiyatı canlı ödeme sayfasından kayar ya da zorunlu teknik özellikler eksik kalır.

Bazaar Radar bu üç problemi Python 3.12+ üzerinde **tamamen deterministik** olarak çözer. Kritik yolların tamamı 5 ms altında çalışır, tarayıcı çerezi okumaz, her yönlendirmede `SSRFGuard` uygular ve öğrenen belleğini **100 MB** altında sabit tutar.

> [!IMPORTANT]
> **Host-LLM Native — <mark>Sıfır LLM API Anahtarı</mark>**
>
> Bazaar Radar, Antigravity, Claude, Codex veya Cursor içinde bir MCP sunucusu ya da Agent Skill olarak çalıştığında **akıl yürütmeyi zaten ana modeliniz yapar**. MCP aracının içinde ikinci bir dil modeli çağırmak token maliyetini ikiye katlar, saniyelerce gecikme ekler ve ayarsız `uvx` kurulumunu bozar. Bazaar Radar sıfır API anahtarıyla yerel ve anlık çalışır; bağımsız CLI özetleme isteyenler için opsiyonel `ILlmRouter` portu açıktır.

---

## Kimler Nasıl Kullanır?

### Mağaza Sahipleri ve WooCommerce Yöneticileri

> [!TIP]
> **Mağazanızı yapay zekâ alışveriş asistanlarına açmanın kodsuz iki yolu:**
> 1. **Tek Tıkla WooCommerce Eklentisi (`8 KB` zip):** [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) sayfasından `bazaar-radar-woocommerce.zip` dosyasını indirip WordPress yönetim panelinden yükleyin. Mağazanız anında `/.well-known/ucp`, salt-okunur MCP uç noktası, `ETag/304` katalog önbelleği, `ProductGroup` JSON-LD ve yönetim paneli içi 10x fiyat kontrolüne kavuşur.
> 2. **Ücretsiz Yerel Feed Denetleyici:** JSON ürün feed'inizi yapıştırın; 10 kat fiyat hatalarını, eksik teknik özellikleri ve canlı sayfa fiyat sapmalarını saniyeler içinde görün.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Tarayıcıda http://127.0.0.1:8088/linter adresini açın
```

### Alıcılar ve Alışveriş Asistanları
- **Kanıt ve iddia ayrımı:** Her ürün iddiası `W3C PROV-O` standardıyla **üretici onaylı**, **satıcı beyanı**, **çelişkili** veya **bilinmiyor** olarak etiketlenir.
- **Advertorial ve sahte yorum kümesi temizliği:** Benzer tanıtım metinleri `SimHash` + `MinHashLSH` ile birleştirilip ağırlığı düşürülür; eşzamanlı sahte yorum dalgaları `NetworkX` graf analiziyle işaretlenir.
- **Şimdi al / bekle ve sahte indirim kontrolü:** 30 günlük fiyat konumunu analiz eder, kampanya öncesi 60–90 günlük şişirilmiş etiketleri (`detect_fake_discount`) yakalar ve kargo + taksit komisyonu dahil gerçek toplam maliyeti (`calculate_total_landed_cost`) hesaplar.
- **İmzalı karar makbuzu:** Önerilen teklifin fiyat, satıcı, varyant ve kontrol zamanı isteğe bağlı `Ed25519` dijital imzasıyla mühürlenir.

---

## Kurulum ve MCP Bağlantısı

```bash
# Agent Skill olarak kurulum (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Veya uv ile global CLI + MCP sunucusu kurulumu
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) ve Claude Desktop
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

### 7 Standart MCP Aracı (`MIOU-Safe-v1`)

| Araç | `readOnlyHint` | `openWorldHint` | Görevi |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi temizliği, `O(n)` eşanlamlılar ve kesin para birimi ayrıştırma |
| `bazaar_research_market` | `true` | `true` | 30 günlük çok kaynaklı araştırma, reklam temizliği ve `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | 10x fiyat sapması, eksik teknik özellik, muğlak iddia ve tazelik kontrolü |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` doğrulaması ve `Ed25519` imzalı karar makbuzu |
| `bazaar_assess_regret` | `true` | `false` | 30 günlük fiyat verisiyle "şimdi al / bekle" kararı |
| `bazaar_catalog_search` | `true` | `false` | Kayıtlı `ICatalogProvider` eklentileri üzerinden katalog araması |
| `bazaar_create_checkout_link` | `false` | `false` | Otomatik çekim yapmadan tekrarlanabilir (`idempotent`) ödeme bağlantısı |

---

## Performans ve Bellek Ölçümleri

Python 3.12 üzerinde çevrimdışı ölçülen değerler:

| Yol / Bellek Sınırı | Ölçülen (p95) | Sert Limit | Sonuç |
| :--- | :---: | :---: | :---: |
| Sorgu normalizasyonu + para birimi ayrıştırma | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 belge) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Bayesyen satıcı güven güncellemesi (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519` makbuz imzalama + doğrulama | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 100 ürünlük mağaza feed denetimi | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Siteler arası ürün eşleştirme imzası (`extract_entity_signature`) | $\color{#0284c7}{\textsf{0.018 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Sıkıştırılmış bellek boyutu (10M yıllık simülasyon) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Türkçe Dil Paketi (`locales/tr/`) Ekleme

Çekirdek paket İngilizce (`en`) ve Farsça (`fa`) dil paketleriyle gelir. Python çekirdeğine tek satır dokunmadan 30 dakikadan kısa sürede tam Türkçe dil paketini (`locales/tr/`) ekleyebilirsiniz: 5 standart dosyayı oluşturup [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md) rehberindeki testi çalıştırmanız yeterli.

### Belgeler ve Şemalar
- **Mimari:** [English](../en/architecture.md) · [فارسی](../fa/architecture.md)
- **MCP ve UCP Rehberi:** [English](../en/mcp-guide.md) · [فارسی](../fa/mcp-guide.md)
- **Şemalar ve Güvenlik:** [JSON Şemaları](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
