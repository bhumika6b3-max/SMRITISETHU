/**
 * SMRITISETU Multilingual Engine — English (en), Telugu (te), Hindi (hi)
 * Applies live translations across all pages and syncs language preference for the AI Chatbot.
 */

const SMRITISETU_I18N = {
  en: {
    brand_sub: "Smart Museum & Digital Heritage Vault",
    nav_home: "Home",
    nav_museum: "Digital Museum",
    nav_timeline: "Timeline",
    nav_chatbot: "AI Heritage Chat",
    nav_qr: "QR Studio",
    nav_research: "Research AI",
    nav_approvals: "Approvals",
    nav_about: "About SDG 11",
    nav_dashboard: "Dashboard",
    nav_login: "Curator Login",
    nav_logout: "Sign Out",
    hero_badge: "UN SDG 11 · Target 11.4 Cultural Heritage Preservation",
    hero_title: "Preserving Our Past, Connecting Our Future.",
    hero_subtitle: "Explore, preserve and understand cultural heritage through Artificial Intelligence and 3D technology.",
    cta_explore: "Explore Digital Museum",
    cta_discover: "Discover Historical Objects",
    cta_learn: "Learn About Heritage Preservation",
    stat_total: "Catalogued Heritage Objects",
    stat_physical: "Physical Gallery Display",
    stat_digital: "Digital Vault Preserved",
    stat_3d: "Interactive 3D Models",
    museum_heading: "Digital Museum Collection",
    museum_subheading: "Browse physical exhibitions and reserve vault artifacts preserved digitally with transparent historical evidence.",
    search_placeholder: "Search by object name, period, location, category, or ID...",
    filter_apply: "Apply Filters",
    filter_reset: "Reset",
    filter_bookmarks: "Bookmarked Only",
    chatbot_heading: "AI Historical Heritage Assistant",
    chatbot_placeholder: "Ask a verified question about an artifact, period, materials, or missing history...",
    chatbot_send: "Ask Archive",
    timeline_heading: "Historical Timeline & Evidence Gaps",
    research_heading: "Agentic AI Historical Research & Gap Analysis",
    approvals_heading: "Curator Verification & Research Approvals",
    qr_heading: "QR Code Exhibition Studio & Live Scanner",
    footer_note: "Supporting UN SDG 11.4 — Safeguarding Cultural & Natural Heritage Without Fabricating History."
  },
  te: {
    brand_sub: "స్మార్ట్ మ్యూజియం & డిజిటల్ వారసత్వ వేదిక",
    nav_home: "హోమ్",
    nav_museum: "డిజిటల్ మ్యూజియం",
    nav_timeline: "చారిత్రక కాలక్రమం",
    nav_chatbot: "AI వారసత్వ చాట్‌బాట్",
    nav_qr: "QR కోడ్ స్టూడియో",
    nav_research: "AI పరిశోధన",
    nav_approvals: "క్యూరేటర్ ఆమోదం",
    nav_about: "SDG 11 గురించి",
    nav_dashboard: "డాష్‌బోర్డ్",
    nav_login: "క్యూరేటర్ లాగిన్",
    nav_logout: "లాగ్ అవుట్",
    hero_badge: "UN SDG 11 · లక్ష్యం 11.4 సాంస్కృతిక వారసత్వ పరిరక్షణ",
    hero_title: "మన గతాన్ని కాపాడుకుంటూ, భవిష్యత్తును కలుపుదాం.",
    hero_subtitle: "కృత్రిమ మేధస్సు (AI) మరియు 3D సాంకేతికత ద్వారా సాంస్కృతిక వారసత్వాన్ని అన్వేషించండి, సంరక్షించండి మరియు అర్థం చేసుకోండి.",
    cta_explore: "డిజిటల్ మ్యూజియం చూడండి",
    cta_discover: "చారిత్రక వస్తువులను అన్వేషించండి",
    cta_learn: "వారసత్వ పరిరక్షణ గురించి తెలుసుకోండి",
    stat_total: "నమోదైన వారసత్వ వస్తువులు",
    stat_physical: "ప్రత్యక్ష ప్రదర్శనలో ఉన్నవి",
    stat_digital: "డిజిటల్ వాల్ట్‌లో భద్రపరిచినవి",
    stat_3d: "ఇంటరాక్టివ్ 3D మోడల్స్",
    museum_heading: "డిజిటల్ మ్యూజియం సేకరణ",
    museum_subheading: "ధృవీకరించబడిన చారిత్రక ఆధారాలతో డిజిటల్‌గా భద్రపరిచిన వస్తువులను అన్వేషించండి.",
    search_placeholder: "వస్తువు పేరు, కాలం, ప్రాంతం లేదా ID తో శోధించండి...",
    filter_apply: "ఫిల్టర్ చేయండి",
    filter_reset: "రీసెట్",
    filter_bookmarks: "బుక్‌మార్క్ చేసినవి మాత్రమే",
    chatbot_heading: "AI చారిత్రక వారసత్వ సహాయకుడు",
    chatbot_placeholder: "చారిత్రక వస్తువు, కాలం, పదార్థాలు లేదా తెలియని విషయాల గురించి అడగండి...",
    chatbot_send: "ప్రశ్న అడగండి",
    timeline_heading: "చారిత్రక కాలక్రమం & ఆధారాల అంతరాలు",
    research_heading: "ఏజెంటిక్ AI చారిత్రక పరిశోధన & అంతరాల విశ్లేషణ",
    approvals_heading: "క్యూరేటర్ ధృవీకరణ & ఆమోద ప్రక్రియ",
    qr_heading: "QR కోడ్ ప్రదర్శన స్టూడియో & స్కానర్",
    footer_note: "UN SDG 11.4 కు మద్దతు — ఊహాగానాలు లేకుండా నిజమైన చారిత్రక వారసత్వ పరిరక్షణ."
  },
  hi: {
    brand_sub: "स्मार्ट संग्रहालय एवं डिजिटल विरासत मंच",
    nav_home: "होम",
    nav_museum: "डिजिटल संग्रहालय",
    nav_timeline: "ऐतिहासिक समयरेखा",
    nav_chatbot: "AI विरासत चैटबॉट",
    nav_qr: "QR कोड स्टूडियो",
    nav_research: "AI शोध",
    nav_approvals: "क्यूरेटर स्वीकृति",
    nav_about: "SDG 11 के बारे में",
    nav_dashboard: "डैशबोर्ड",
    nav_login: "क्यूरेटर लॉगिन",
    nav_logout: "साइन आउट",
    hero_badge: "UN SDG 11 · लक्ष्य 11.4 सांस्कृतिक विरासत संरक्षण",
    hero_title: "अपने अतीत का संरक्षण, भविष्य से जुड़ाव।",
    hero_subtitle: "कृत्रिम बुद्धिमत्ता (AI) और 3D तकनीक के माध्यम से सांस्कृतिक विरासत का अन्वेषण, संरक्षण और अध्ययन करें।",
    cta_explore: "डिजिटल संग्रहालय देखें",
    cta_discover: "ऐतिहासिक वस्तुएं खोजें",
    cta_learn: "विरासत संरक्षण के बारे में जानें",
    stat_total: "सूचीबद्ध विरासत वस्तुएं",
    stat_physical: "प्रत्यक्ष प्रदर्शनी में",
    stat_digital: "डिजिटल वॉल्ट में संरक्षित",
    stat_3d: "इंटरएक्टिव 3D मॉडल",
    museum_heading: "डिजिटल संग्रहालय संग्रह",
    museum_subheading: "सत्यापित ऐतिहासिक साक्ष्यों के साथ डिजिटल रूप से संरक्षित कलाकृतियों को खोजें।",
    search_placeholder: "वस्तु का नाम, कालखंड, स्थान, श्रेणी या ID खोजें...",
    filter_apply: "फ़िल्टर लागू करें",
    filter_reset: "रीसेट",
    filter_bookmarks: "केवल बुकमार्क",
    chatbot_heading: "AI ऐतिहासिक विरासत सहायक",
    chatbot_placeholder: "किसी वस्तु, कालखंड, सामग्री या अज्ञात इतिहास के बारे में प्रश्न पूछें...",
    chatbot_send: "प्रश्न पूछें",
    timeline_heading: "ऐतिहासिक समयरेखा एवं साक्ष्य अंतराल",
    research_heading: "एजेंटिक AI ऐतिहासिक शोध एवं अंतराल विश्लेषण",
    approvals_heading: "क्यूरेटर सत्यापन एवं अनुमोदन कार्यप्रवाह",
    qr_heading: "QR कोड प्रदर्शनी स्टूडियो एवं लाइव स्कैनर",
    footer_note: "UN SDG 11.4 का समर्थन — बिना कल्पना के प्रामाणिक सांस्कृतिक विरासत संरक्षण।"
  }
};

window.SmritiLang = {
  get() {
    return localStorage.getItem("smritisetu_lang") || "en";
  },
  set(lang) {
    if (!SMRITISETU_I18N[lang]) lang = "en";
    localStorage.setItem("smritisetu_lang", lang);
    document.documentElement.lang = lang;
    this.apply();
    window.dispatchEvent(new CustomEvent("smritisetu:langchange", { detail: { lang } }));
  },
  t(key) {
    const lang = this.get();
    return (SMRITISETU_I18N[lang] && SMRITISETU_I18N[lang][key]) || SMRITISETU_I18N.en[key] || key;
  },
  apply() {
    const lang = this.get();
    const dict = SMRITISETU_I18N[lang] || SMRITISETU_I18N.en;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const key = el.getAttribute("data-i18n-placeholder");
      if (dict[key]) el.setAttribute("placeholder", dict[key]);
    });
    const selector = document.getElementById("lang-switcher");
    if (selector && selector.value !== lang) selector.value = lang;
  }
};

document.addEventListener("DOMContentLoaded", () => {
  window.SmritiLang.apply();
  const switcher = document.getElementById("lang-switcher");
  if (switcher) {
    switcher.addEventListener("change", (e) => window.SmritiLang.set(e.target.value));
  }
});
