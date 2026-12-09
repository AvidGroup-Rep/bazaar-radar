<div align="center">

# Bazaar Radar

**Mesin intelijen e-commerce deterministik, filter ulasan palsu & artikel berbayar, validator feed toko, memori ringkas skalabel (`<= 100 MB` default), dan server `UCP-over-MCP`.**

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#masalah-yang-diselesaikan-bazaar-radar)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#benchmark-dan-memori)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#benchmark-dan-memori)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · **Indonesia** · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Masalah yang Diselesaikan Bazaar Radar

Saat LLM biasa langsung dihubungkan ke pencarian belanja atau katalog toko, tiga masalah ini langsung muncul sejak hari pertama:

1. **Salah baca harga harian dan satuan:** Pembeli mengetik *"charger fast charging type-c di bawah 300rb"* atau *"powerbank 1.5jt"*. Prompt mentah sering tertukar antara ribu (`rb`), juta (`jt`), mata uang, atau mencampur watt dengan kapasitas baterai.
2. **Artikel advertorial dan ulasan palsu:** Teks promosi yang sama persis di lima belas blog, atau dua puluh ulasan bintang 5 yang masuk dalam satu jam, terbaca seperti ulasan asli oleh chatbot biasa.
3. **Feed katalog toko yang rusak:** Satu angka nol berlebih membuat harga Rp200.000 tampil Rp2.000.000, harga di feed beda dengan halaman checkout, atau spesifikasi wajib tidak diisi.

Bazaar Radar membereskan ketiganya secara **100% deterministik** di Python 3.12+. Jalur utamanya berjalan di bawah 5 ms, tidak membaca cookie browser, memblokir SSRF di setiap redirect (`SSRFGuard`), dan menjaga memori tetap ringkas (`< 50 MB` default, atau tanpa batas lewat `StorageLimits.unlimited()` saat data terus tumbuh).

> [!IMPORTANT]
> **Host-LLM Native — <mark>Tanpa API Key LLM Internal</mark>**
>
> Ketika Bazaar Radar dijalankan sebagai server MCP atau Agent Skill di Antigravity, Claude, Codex, atau Cursor, **model utama Anda sudah menjadi otak penalarannya**. Memanggil LLM kedua di dalam tool MCP hanya menggandakan biaya token, menambah latensi beberapa detik, dan merusak instalasi langsung `uvx`. Bazaar Radar tetap lokal, deterministik, dan instan, sementara port opsional `ILlmRouter` tetap terbuka bila Anda butuh ringkasan CLI mandiri.

---

## Siapa yang Memakainya

### Pemilik Toko & Pengguna WooCommerce

> [!TIP]
> **Dua cara tanpa coding agar toko Anda mudah dibaca agen belanja AI:**
> 1. **Plugin WooCommerce 1-Klik (zip `8 KB`):** Unduh `bazaar-radar-woocommerce.zip` dari [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases), unggah di WordPress Admin, lalu aktifkan. Toko Anda langsung menyediakan `/.well-known/ucp`, endpoint MCP read-only, cache `ETag/304`, `ProductGroup` JSON-LD, dan pemeriksa salah ketik harga 10x.
> 2. **Web Linter Lokal Gratis:** Tempel atau unggah feed JSON Anda untuk mendeteksi kesalahan harga 10x, spesifikasi yang hilang, dan selisih harga dengan halaman produk asli.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Buka http://127.0.0.1:8088/linter di browser Anda
```

### Pembeli & Asisten Belanja
- **Fakta terpisah dari klaim iklan:** Setiap spesifikasi diberi label `W3C PROV-O` — **terverifikasi pabrikan**, **klaim penjual**, **bertentangan**, atau **tidak diketahui**.
- **Pembersih advertorial dan sindikat ulasan:** Menggabungkan tulisan promosi duplikat (`SimHash` + `MinHashLSH`) dan menandai lonjakan ulasan terkoordinasi lewat graf (`NetworkX`).
- **Cek "beli sekarang atau tunggu" + diskon palsu:** Menganalisis posisi harga 30 hari, mendeteksi markup harga 60–90 hari sebelum promo (`detect_fake_discount`), dan menghitung total biaya akhir termasuk ongkir serta biaya cicilan (`calculate_total_landed_cost`).
- **Tanda terima bertanda tangan:** Tanda tangan kriptografi `Ed25519` opsional yang mencatat harga, varian, penjual, dan waktu pengecekan.

---

## Instalasi & Pengaturan MCP

```bash
# Pasang sebagai Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Atau pasang CLI dan server MCP secara global lewat uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) & Claude Desktop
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

### 7 Tool Standar MCP (`MIOU-Safe-v1`)

| Tool | `readOnlyHint` | `openWorldHint` | Fungsi |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Pembersihan Unicode/BiDi, sinonim `O(n)`, dan parsing mata uang presisi |
| `bazaar_research_market` | `true` | `true` | Riset pasar 30 hari, deduplikasi anti-slop, dan jalur `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Deteksi salah harga 10x, spesifikasi kosong, klaim kabur, dan kesegaran data |
| `bazaar_verify_offer_evidence` | `true` | `true` | Rekonsiliasi `W3C PROV-O` + tanda terima bertanda tangan `Ed25519` |
| `bazaar_assess_regret` | `true` | `false` | Analisis 30 hari untuk keputusan beli sekarang atau tunggu |
| `bazaar_catalog_search` | `true` | `false` | Pencarian katalog lewat plugin `ICatalogProvider` |
| `bazaar_create_checkout_link` | `false` | `false` | Tautan checkout idempoten tanpa penagihan otomatis |

---

## Benchmark dan Memori

Diukur secara offline di Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Jalur / Batas | Hasil (p95) | Target | Status |
| :--- | :---: | :---: | :---: |
| Normalisasi kueri + parsing mata uang | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 dokumen) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Pembaruan skor kepercayaan penjual (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Tanda tangan + verifikasi `Ed25519` | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Lint feed toko berisi 100 produk | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Penyimpanan ringkas (simulasi 10 juta event/tahun) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## Menambahkan Paket Bahasa Indonesia (`locales/id/`)

Paket inti membawa `en` dan `fa`. Anda dapat menambahkan paket bahasa Indonesia lengkap (`locales/id/`, termasuk aturan `IDR/Rp`, singkatan `rb`/`jt`, dan pola ulasan palsu) dalam kurang dari 30 menit **tanpa mengubah kode Python** lewat panduan [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md).

### Dokumentasi & Skema
- **Arsitektur:** [English](../en/architecture.md) · [Persian](../fa/architecture.md)
- **Panduan MCP & UCP:** [English](../en/mcp-guide.md) · [Persian](../fa/mcp-guide.md)
- **Skema & Keamanan:** [JSON Schemas](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
