<div align="center">

![Bazaar Radar Banner](../../assets/banner-en.jpg)

# Bazaar Radar

**AI शॉपिंग एजेंट्स और ऑनलाइन स्टोर्स के लिए तेज़, डिटरमिनिस्टिक कॉमर्स इंटेलिजेंस — शून्य LLM API कीज़, 5 ms से कम समय।**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#bazaar-radar-क्यों-बनाया-गया)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · **हिन्दी** · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Bazaar Radar क्यों बनाया गया?

जब आप किसी सामान्य LLM को सीधे प्रोडक्ट फीड या शॉपिंग साइट्स से जोड़ते हैं, तो पहले ही घंटे में तीन बड़ी गड़बड़ियां सामने आती हैं:

- **एक ज़ीरो की गलती से कीमत बिगड़ जाती है:** `$30` का चार्जर गलती से `$300` पर लिस्ट हो जाता है, या `500 g` का पैक उसी कीमत पर `420 g` हो जाता है — और मॉडल फिर भी उसे बढ़िया डील बता देता है।
- **नकली रिव्यू और पेड ब्लॉग मॉडल को भ्रमित कर देते हैं:** एक ही घंटे में आए बीस 5-स्टार रिव्यू या पंद्रह वेबसाइटों पर कॉपी किया गया स्पॉन्सर्ड लेख असली यूज़र राय जैसा लगता है।
- **गलत वैरिएंट मर्ज और नकली उत्पाद:** `30 ml` सीरम को `50 ml` से मिला दिया जाता है या `110 g` वज़न वाला `20,000 mAh` पावरबैंक बिना किसी चेतावनी के पास हो जाता है।

**Bazaar Radar Python 3.12+ में इन सबको बिना किसी LLM API Key के और 5 ms से कम समय में हल करता है।** यह ब्राउज़र कुकीज़ नहीं पढ़ता, हर रीडायरेक्ट पर `SSRF` चेक करता है और मेमोरी को 100 MB से नीचे रखता है।

## मुख्य विशेषताएँ (`v0.7.0`)
- **डुअल प्रोटोकॉल फीड लिंटर (`Google UCP + OpenAI/Stripe ACP 2026`) और 1-क्लिक WooCommerce प्लगइन:** अपने स्टोर को Gemini और ChatGPT Shopping दोनों के लिए तैयार करें — `Transient + ETag/304` कैश्ड `/acp-feed` व `/llms.txt`, वैकल्पिक `robots.txt` नियंत्रण और एडमिन GEO ऑडिट के साथ (ग्राहक पेजों पर शून्य धीमापन)।
- **ई-कॉमर्स SEO और GEO ऑडिट (`bazaar_audit_seo_geo` + `seo-audit`, `< 0.5 ms`):** `robots.txt` में AI सर्च बनाम ट्रेनिंग बॉट्स की जाँच, फ़िल्टर URL ब्लोट, कैनिबलाइज़ेशन, आउट-ऑफ़-स्टॉक (`OOS`) सुरक्षा, GEO स्कोर (`0–100`) और `/llms.txt` सत्यापन।
- **Spec-Veto प्रोडक्ट मैचिंग (`< 0.2 ms`):** `GTIN/MPN` मैचिंग और सख्त स्पेक वीटो (`30ml != 50ml`, `2-pack != 4-pack`, `128GB != 256GB`)।
- **GS1 / GTIN वैलिडेटर + Open Beauty, Food & Products Facts ब्रिज:** गलत और इन-स्टोर बारकोड को `< 0.01 ms` में रोकता है और कैटेगरी के हिसाब से ब्रांड व इंग्रीडिएंट्स जानकारी लाता है।
- **यूनिट प्राइस और Shrinkflation गार्ड:** `100g / 100ml / 1pc` के हिसाब से असली कीमत निकालता है और छिपी हुई पैक-साइज़ कटौती पकड़ता है।
- **नकली/रीपैक और फिजिकल-सैनिटी गार्ड:** टाइटल में "Original" और डिस्क्रिप्शन में "Grade A / No Box" जैसे विरोधाभास और असंभव स्पेक्स को पकड़ता है।
- **कम्पैटिबिलिटी नियम (`bazaar_check_compatibility`):** इलेक्ट्रॉनिक्स (`E-Marker`, `PPS`) और स्किनकेयर (`Retinol + AHA/BHA`) टकराव की तुरंत चेतावनी।
- **9 MCP टूल्स + `Ed25519` रसीद और `Google AP2` मैंडेट ड्राफ्ट:** बिना ऑटो-पेमेंट के क्रिप्टोग्राफिक प्राइस-कैप प्रमाण।
- **बिना API सर्च (`SearXNG / ddgs`), `BM25` प्रूनिंग (`0.43 ms`) और `HTTP/2` मल्टी-फ़ॉर्मेट जाँच:** `JSON-LD`, `Microdata` और `OpenGraph` को `0.15 ms` में पढ़ता है, पेज का ~78% शोर हटाता है, नकली रिव्यू और 60–90 दिन के नकली डिस्काउंट पकड़ता है।
- **सिंगल-सर्वर लाइब्रेरी मोड, कनेक्टर्स और साप्ताहिक Google Schema सिंक:** FastAPI/Taskiq में `< 10 MB` RAM के साथ चलता है; Shopify/WooCommerce एडाप्टर और `Zero-Bias` रैंकिंग शामिल हैं।

## तुरंत शुरू करें
```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt
pip install bazaar-radar
npx skills add AvidGroup-Rep/bazaar-radar
```

पूरी डॉक्यूमेंटेशन, MCP सेटअप और बेंचमार्क के लिए [अंग्रेज़ी README](../../../README.md) देखें।
