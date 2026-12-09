<div align="center">

# Bazaar Radar

**डिटरमिनिस्टिक कॉमर्स इंटेलिजेंस, फेक रिव्यू और पेड प्रमोशन फ़िल्टर, मर्चेंट फ़ीड लिंटर, `100 MB` से कम लर्निंग मेमोरी और `UCP-over-MCP` सर्वर।**

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](../../../LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#bazaar-radar-किस-समस्या-को-हल-करता-है)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#परफॉर्मेंस-और-मेमोरी-बेंचमार्क)
[![Memory](https://img.shields.io/badge/storage_cap-%3C%3D_100_MB-7c3aed?style=flat-square)](#परफॉर्मेंस-और-मेमोरी-बेंचमार्क)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](../../../SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](../../../packages/woocommerce-plugin/)

[English](../../../README.md) · [فارسی](../../../README.fa.md) · [العربية](../ar/README.md) · [Türkçe](../tr/README.md) · [Русский](../ru/README.md) · **हिन्दी** · [Español](../es/README.md) · [Português (BR)](../pt-BR/README.md) · [Indonesia](../id/README.md) · [简体中文](../zh-CN/README.md) · [Deutsch](../de/README.md) · [Français](../fr/README.md)

</div>

---

## Bazaar Radar किस समस्या को हल करता है?

जब किसी सामान्य LLM को सीधे लाइव शॉपिंग सर्च या मर्चेंट कैटलॉग से जोड़ा जाता है, तो पहले ही दिन तीन व्यावहारिक गड़बड़ियाँ सामने आती हैं:

1. **बोलचाल की कीमत और स्पेक्स में गलती:** खरीदार आम भाषा में लिखते हैं — *"4000 रुपये के अंदर फास्ट चार्ज टाइप-सी पावरबैंक"* या *"under $49 65W charger"*। सीधे प्रॉम्प्ट अक्सर करेंसी स्केल, वॉटेज और बैटरी कैपेसिटी को आपस में मिला देते हैं।
2. **पेड ब्लॉग और नकली रिव्यू का शोर:** पंद्रह वेबसाइटों पर कॉपी किया गया एक ही प्रमोशनल लेख, या एक घंटे में आए बीस 5-स्टार रिव्यू, सामान्य चैटबॉट को असली ग्राहक अनुभव लगने लगते हैं।
3. **अधूरे या गलत मर्चेंट फ़ीड:** एक अतिरिक्त शून्य ₹3,000 के चार्जर को ₹30,000 बना देता है, फ़ीड और चेकआउट पेज की कीमत मेल नहीं खाती, या ज़रूरी तकनीकी जानकारी गायब होती है।

Bazaar Radar इन तीनों समस्याओं को Python 3.12+ में **पूरी तरह डिटरमिनिस्टिक लॉजिक** से हल करता है। सभी मुख्य पाथ 5 ms से कम समय में चलते हैं, कोई ब्राउज़र कुकी नहीं पढ़ी जाती, हर रीडायरेक्ट पर `SSRFGuard` लागू होता है और मेमोरी डेटाबेस **100 MB** के भीतर रहता है।

> [!IMPORTANT]
> **होस्ट-मॉडल नेटिव आर्किटेक्चर — <mark>कोई आंतरिक LLM API Key ज़रूरी नहीं</mark>**
>
> जब आप Bazaar Radar को Antigravity, Claude, Codex या Cursor के अंदर MCP सर्वर या Agent Skill के रूप में चलाते हैं, तो **तर्क (reasoning) पहले से आपका होस्ट मॉडल कर रहा होता है**। MCP टूल के अंदर दूसरा LLM कॉल करने से टोकन खर्च दोगुना होता है, लेटेंसी बढ़ती है और बिना सेटअप वाला `uvx` रन टूट जाता है। Bazaar Radar बिना किसी API key के लोकल और तुरंत चलता है; अलग से CLI समरी चाहने वालों के लिए वैकल्पिक `ILlmRouter` पोर्ट खुला है।

---

## इसका उपयोग कौन और कैसे करता है?

### ऑनलाइन स्टोर मालिक और WooCommerce उपयोगकर्ता

> [!TIP]
> **बिना कोड लिखे अपने स्टोर को AI शॉपिंग एजेंट्स के लिए तैयार करने के दो तरीके:**
> 1. **1-क्लिक WooCommerce प्लगइन (`8 KB` ज़िप):** [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases) से `bazaar-radar-woocommerce.zip` डाउनलोड करें और WordPress एडमिन में अपलोड करके एक्टिवेट करें। आपके स्टोर में तुरंत `/.well-known/ucp`, रीड-ओनली MCP एंडपॉइंट, `ETag/304` कैशिंग, `ProductGroup` JSON-LD और 10x प्राइस एरर चेकर जुड़ जाता है।
> 2. **फ्री लोकल वेब लिंटर:** अपना JSON फ़ीड पेस्ट या अपलोड करें और सेकंडों में 10x कीमत की गलती, छूटे हुए स्पेक्स और लाइव पेज प्राइस अंतर पकड़ें।

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# अपने ब्राउज़र में http://127.0.0.1:8088/linter खोलें
```

### खरीदार और शॉपिंग असिस्टेंट
- **तथ्य और विज्ञापन में साफ फर्क:** हर दावे को `W3C PROV-O` मानक के साथ **निर्माता द्वारा सत्यापित**, **विक्रेता का दावा**, **विरोधाभासी**, या **अज्ञात** के रूप में चिह्नित किया जाता है।
- **डुप्लिकेट प्रमोशन और फेक रिव्यू रिंग फ़िल्टर:** मिलते-जुलते विज्ञापन `SimHash` + `MinHashLSH` से एक क्लस्टर में समेटे जाते हैं और एक साथ आए संदिग्ध रिव्यू `NetworkX` ग्राफ़ विश्लेषण से पकड़े जाते हैं।
- **अभी खरीदें या रुकें + नकली डिस्काउंट जांच:** 30 दिन की कीमत स्थिति देखता है, सेल से 60–90 दिन पहले बढ़ाए गए दाम (`detect_fake_discount`) पकड़ता है और डिलीवरी व EMI शुल्क जोड़कर वास्तविक कुल कीमत (`calculate_total_landed_cost`) निकालता है।
- **डिजिटल हस्ताक्षरित रसीद:** वैकल्पिक `Ed25519` रसीद सटीक कीमत, विक्रेता, वेरिएंट और जांच का समय सुरक्षित रखती है।

---

## इंस्टॉलेशन और MCP सेटअप

```bash
# Agent Skill के रूप में इंस्टॉल करें (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# या uv से ग्लोबल CLI और MCP सर्वर इंस्टॉल करें
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Google Antigravity (`mcp_config.json`) और Claude Desktop कॉन्फ़िगरेशन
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

### सभी 7 मानक MCP टूल्स (`MIOU-Safe-v1`)

| टूल | `readOnlyHint` | `openWorldHint` | उपयोग |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi सफाई, `O(n)` समानार्थी शब्द और सटीक करेंसी पार्सिंग |
| `bazaar_research_market` | `true` | `true` | 30-दिन का मल्टी-सोर्स रिसर्च, एंटी-स्लॉप फ़िल्टर और `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | 10x प्राइस एरर, छूटे स्पेक्स, अस्पष्ट दावे और फ़ीड ताज़गी की जांच |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` मिलान और `Ed25519` हस्ताक्षरित रसीद |
| `bazaar_assess_regret` | `true` | `false` | 30 दिन के डेटा पर "अभी खरीदें या रुकें" विश्लेषण |
| `bazaar_catalog_search` | `true` | `false` | पंजीकृत `ICatalogProvider` प्लगइन्स के ज़रिए कैटलॉग खोज |
| `bazaar_create_checkout_link` | `false` | `false` | बिना ऑटो-पेमेंट के सुरक्षित (`idempotent`) चेकआउट लिंक |

---

## परफॉर्मेंस और मेमोरी बेंचमार्क

Python 3.12 पर ऑफ़लाइन मापा गया (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| पाथ / स्टोरेज सीमा | मापा गया (p95) | अधिकतम सीमा | स्थिति |
| :--- | :---: | :---: | :---: |
| क्वेरी नॉर्मलाइज़ेशन + करेंसी पार्स | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| एंटी-स्लॉप `SimHash` + `MinHashLSH` (20 दस्तावेज़) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| बेयसियन सेलर ट्रस्ट अपडेट (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519` रसीद साइन + वेरिफाई | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 100-आइटम मर्चेंट फ़ीड लिंटिंग | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| क्रॉस-साइट प्रोडक्ट सिग्नेचर (`extract_entity_signature`) | $\color{#0284c7}{\textsf{0.018 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| कॉम्पैक्ट ब्रेन स्टोरेज (1 करोड़ वार्षिक इवेंट सिमुलेशन) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

---

## हिंदी लोकैल पैक (`locales/hi/`) जोड़ें

कोर पैकेज में अंग्रेज़ी (`en`) और फ़ारसी (`fa`) लोकैल पैक पहले से शामिल हैं। बिना Python कोड बदले आप 30 मिनट से कम में पूरा हिंदी पैक (`locales/hi/` — जैसे *हज़ार*, *लाख*, *करोड़*, `INR/₹` नियम और समानार्थी शब्द) जोड़ सकते हैं। पूरी गाइड [ADD_NEW_LOCALE.md](../ADD_NEW_LOCALE.md) में है।

### दस्तावेज़ और स्कीमा
- **आर्किटेक्चर:** [English](../en/architecture.md) · [فارسی](../fa/architecture.md)
- **MCP और UCP गाइड:** [English](../en/mcp-guide.md) · [فارسی](../fa/mcp-guide.md)
- **स्कीमा और सुरक्षा:** [JSON स्कीमा](../../schemas/) · [SECURITY.md](../../../SECURITY.md) · [CONTRIBUTING.md](../../../CONTRIBUTING.md) · [Apache-2.0](../../../LICENSE)
