<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**Mesin intelijen e-commerce deterministik untuk agen belanja AI dan toko online — nol kunci API LLM, di bawah 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#mengapa-bazaar-radar-dibuat)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · [हिन्दी](../hi/README.md) · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · **Indonesia** · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Mengapa Bazaar Radar dibuat

Hubungkan LLM langsung ke feed produk mentah atau halaman toko, dan masalah yang sama langsung muncul di jam pertama:

- **Satu angka nol salah merusak katalog:** charger `$30` tayang dengan harga `$300`, atau kemasan `500 g` diam-diam menyusut jadi `420 g` di harga yang sama — dan model tetap menyebutnya promo menarik.
- **Ulasan palsu dan advertorial menipu prompt:** dua puluh ulasan bintang 5 dalam satu jam atau teks sponsor yang disalin di lima belas blog terlihat seperti pendapat pembeli asli.
- **Penggabungan varian salah & barang palsu:** serum `30 ml` digabung dengan `50 ml`, atau powerbank `20.000 mAh` berbobot `110 g` lolos tanpa peringatan.

**Bazaar Radar menyelesaikan semuanya secara deterministik di Python 3.12+.** Jalur utama berjalan **di bawah 5 ms**, tidak membaca cookie browser, menerapkan pemeriksaan `SSRF` di setiap redirect, dan **tidak membutuhkan kunci API LLM**.

## Fitur Utama (`v0.7.0`)
- **Linter Feed Ganda (`Google UCP + OpenAI/Stripe ACP 2026`) & Plugin WooCommerce 1-Klik:** buat toko Anda terbaca oleh Google Gemini dan ChatGPT Shopping lewat `/acp-feed` dan `/llms.txt` dengan cache `Transient + ETag/304`, tata kelola `robots.txt` opsional, dan audit GEO di panel admin — **tanpa memperlambat halaman pengunjung**.
- **Audit SEO & GEO E-Commerce (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`):** memeriksa `robots.txt` (bot pencarian AI vs bot pelatihan), lonjakan URL filter (`Facet Bloat`), kanibalisasi, halaman stok habis (`OOS`), skor GEO (`0–100`), dan `/llms.txt`.
- **Pencocokan Produk dengan Veto Spesifikasi (`Spec-Veto ER`):** pencocokan tepat `GTIN/MPN` dan veto keras varian berbeda (`30ml != 50ml`, `2-pack != 4-pack`, `128GB != 256GB`).
- **Validator `GS1 / GTIN` + Jembatan `Open Beauty, Food & Products Facts`:** memvalidasi barcode dalam `< 0.01 ms`, menyaring kode timbangan internal toko, dan mengambil merek/bahan otomatis tanpa API key.
- **Harga per Satuan & Detektor Shrinkflation:** menghitung harga per `100 g / 100 ml / 1 pcs` dan mendeteksi penyusutan ukuran kemasan tersembunyi.
- **Detektor Barang Palsu & Kewajaran Fisik:** menangkap kontradiksi ("Original" di judul vs "Grade A / Tanpa Kotak" di deskripsi) dan spesifikasi yang mustahil secara fisik.
- **Aturan Kompatibilitas (`bazaar_check_compatibility`):** peringatan `< 0.05 ms` untuk elektronik (`E-Marker`, `PPS`) dan skincare (`Retinol + AHA/BHA`).
- **9 Alat MCP + Tanda Terima `Ed25519` & Draf Mandat `Google AP2`:** bukti kriptografis batas harga tanpa penarikan dana otomatis.
- **Pencarian Tanpa API (`SearXNG / ddgs`), Pemangkas `BM25` (`0.43 ms`) & Pemeriksaan `HTTP/2` Multi-Format:** mengekstrak `JSON-LD`, `Microdata`, dan `OpenGraph` dalam `0.15 ms`, memangkas ~78% noise halaman, menarik RSS & transkrip YouTube, serta mendeteksi diskon palsu 60–90 hari.
- **Mode Pustaka Server Tunggal, Konektor & Sinkronisasi Mingguan Google Schema:** berjalan in-process di FastAPI/Taskiq (`< 10 MB` RAM, ranking `Zero-Bias`, `AIMD Recrawl`) dengan konektor resmi Shopify/WooCommerce.

## Instalasi Cepat
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

Lihat [README bahasa Inggris lengkap](../../../README.md) untuk konfigurasi MCP, benchmark, dan skema JSON.
