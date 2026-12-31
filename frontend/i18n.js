// Every word on the website in Hindi, Telugu and English.
// Elements with data-i18n="key" get their text from here; data-i18n-ph sets a placeholder.

const UI_TEXT = {
  en: {
    nav_home: "Home", nav_call: "Call", nav_chat: "Chat", nav_voice: "Voice", nav_business: "Business",
    install: "Install app",
    hero_title: "Learn and earn, with an elder sister on call.",
    hero_text: "Didi teaches money safety and small-business skills in Hindi, Telugu or English. No smartphone? Give a missed call and Didi calls you back. Have a phone or laptop? Chat or talk to her right here.",
    tile_call: "Call Didi", tile_call_sub: "See how a missed call works on any phone, or get a real call.",
    tile_chat: "Chat with Didi", tile_chat_sub: "Ask anything, or take a lesson in text.",
    tile_voice: "Talk to Didi", tile_voice_sub: "Hands-free voice assistant: just speak.",
    tile_business: "Business help", tile_business_sub: "Work out your selling price and get business advice.",
    lessons: "Lessons", lessons_tap: "Tap a lesson to start it.",
    lesson_1: "🔒 Safe UPI payments", lesson_2: "🏷️ Pricing your product", lesson_3: "🐷 Saving money safely",
    coming_soon: "Coming soon: government schemes, tailoring, beauty work, and more languages.",
    call_start: "Give a missed call to start", call_sent: "Missed call sent. Hang up and wait…",
    call_ringing: "📲 Didi is calling you back…", call_on: "🟢 On call with Didi",
    call_ended: "Call ended. Call again to continue where you stopped.",
    call_declined: "Call declined. Give a missed call again anytime.",
    call_listening: "🎤 Didi is listening… speak now", call_error: "Can't reach Didi right now. Please try again.",
    keys_help: "✱ Language · # Menu · 🎤 Ask anytime",
    btn_missed: "📞 Missed call", btn_ask: "🎤 Ask", btn_listening: "Listening", btn_end: "End",
    incoming: "is calling you…",
    type_amount: "⌨️ Type the amount, then press #", amount_status: "press # to send",
    how_title: "How a call works",
    how_1: "She gives a missed call. It's free for her.",
    how_2: "Didi calls back and asks her language.",
    how_3: "She picks a lesson, then answers questions on the keypad.",
    how_4: "Wrong answer? Didi explains again, more simply.",
    how_5: "She can ask anything by voice.",
    how_6: "Hang up anytime; the next call resumes.",
    sound_on: "Turn your sound on.",
    real_title: "Get a real call", real_sub: "Didi will call this phone and teach you on a normal call.",
    real_btn: "Call my phone", real_ok: "📲 Didi is calling your phone now. Pick up!",
    real_fail: "Couldn't place the call. Please try again.",
    mode_ask: "Ask anything", mode_lessons: "Lessons",
    ph_ask: "Message Didi…", ph_lessons: "Type a number, or ask a question…",
    typing: "Didi is typing…", read_aloud: "Read Didi's replies aloud",
    chat_welcome: "Hello! I'm Didi. Ask me anything about money, savings, business, studies or daily life.",
    chat_offline: "Can't reach Didi right now. Please check your internet and try again.",
    no_ai: "Open-ended answers need an AI key on the server, and it isn't set up yet. You can still learn with these lessons. Pick one:",
    no_ai_voice: "Open-ended answers need an AI key on the server, and it isn't set up yet. Please try the lessons in Chat.",
    go_lessons: "📚 Go to Lessons",
    q_ask: "Ask Didi", q_business: "Business calculator", q_continue: "Continue", q_choose: "Choose a lesson",
    q_next: "Next ▶", q_repeat: "Repeat ↺", q_again: "Another item", q_menu: "🏠 Menu", q_lang: "🌐 Language",
    voice_idle: "Tap and start talking", voice_listening: "Listening…", voice_thinking: "Didi is thinking…",
    voice_speaking: "Didi is speaking… (tap to interrupt)", voice_stop: "Stop",
    voice_note: "Works best in Chrome. Didi listens, answers aloud, then listens again.",
    voice_unsupported: "Voice works in Chrome or Edge. Please open this page there, or use Chat.",
    biz_title: "Business help", price_title: "What price should I sell at?",
    price_cost: "Total cost of making everything (₹)", price_pieces: "How many pieces did you make?",
    price_margin: "Profit you want on each piece (%)", price_btn: "Work out my price",
    price_check: "Please check the numbers and try again.",
    biz_ask_title: "Ask Business Didi", biz_intro: "Ask me about pricing, keeping accounts, selling more, or saving your profit.",
    biz_ph: "How do I sell more pickles?", biz_btn: "Ask", biz_error: "Something went wrong. Please try again.",
    mic_blocked: "Microphone is blocked. Allow it from the icon at the left of the address bar.",
    mic_retry: "Didn't catch that. Please try again.",
  },

  hi: {
    nav_home: "होम", nav_call: "कॉल", nav_chat: "चैट", nav_voice: "आवाज़", nav_business: "बिज़नेस",
    install: "ऐप इंस्टॉल करें",
    hero_title: "सीखिए और कमाइए, फ़ोन पर बड़ी बहन के साथ।",
    hero_text: "दीदी हिंदी, तेलुगु या अंग्रेज़ी में पैसों की सुरक्षा और छोटे बिज़नेस की बातें सिखाती हैं। स्मार्टफ़ोन नहीं है? मिस्ड कॉल दीजिए, दीदी वापस कॉल करेंगी। फ़ोन या लैपटॉप है? यहीं उनसे चैट कीजिए या बात कीजिए।",
    tile_call: "दीदी को कॉल करें", tile_call_sub: "देखिए किसी भी फ़ोन पर मिस्ड कॉल कैसे काम करती है, या असली कॉल पाइए।",
    tile_chat: "दीदी से चैट करें", tile_chat_sub: "कुछ भी पूछिए, या लिखकर पाठ पढ़िए।",
    tile_voice: "दीदी से बात करें", tile_voice_sub: "बिना हाथ लगाए आवाज़ से बात कीजिए।",
    tile_business: "बिज़नेस मदद", tile_business_sub: "अपना बेचने का दाम निकालिए और बिज़नेस की सलाह लीजिए।",
    lessons: "पाठ", lessons_tap: "शुरू करने के लिए किसी पाठ पर टैप कीजिए।",
    lesson_1: "🔒 सुरक्षित UPI भुगतान", lesson_2: "🏷️ अपने सामान का सही दाम", lesson_3: "🐷 छोटी बचत, सुरक्षित पैसा",
    coming_soon: "जल्द आ रहा है: सरकारी योजनाएँ, सिलाई, ब्यूटी का काम, और ज़्यादा भाषाएँ।",
    call_start: "शुरू करने के लिए मिस्ड कॉल दीजिए", call_sent: "मिस्ड कॉल चली गई। फ़ोन रखिए और इंतज़ार कीजिए…",
    call_ringing: "📲 दीदी आपको वापस कॉल कर रही हैं…", call_on: "🟢 दीदी से बात चल रही है",
    call_ended: "कॉल ख़त्म। जहाँ रुकी थीं, वहीं से आगे बढ़ने के लिए फिर कॉल कीजिए।",
    call_declined: "कॉल काट दी गई। कभी भी फिर मिस्ड कॉल दीजिए।",
    call_listening: "🎤 दीदी सुन रही हैं… अब बोलिए", call_error: "अभी दीदी से जुड़ नहीं पा रहे। फिर कोशिश कीजिए।",
    keys_help: "✱ भाषा · # मेन्यू · 🎤 कभी भी पूछिए",
    btn_missed: "📞 मिस्ड कॉल", btn_ask: "🎤 पूछें", btn_listening: "सुन रही हैं", btn_end: "काटें",
    incoming: "आपको कॉल कर रही हैं…",
    type_amount: "⌨️ रकम टाइप कीजिए, फिर # दबाइए", amount_status: "भेजने के लिए # दबाइए",
    how_title: "कॉल कैसे काम करती है",
    how_1: "वह मिस्ड कॉल देती है। उसका कोई पैसा नहीं लगता।",
    how_2: "दीदी वापस कॉल करती हैं और भाषा पूछती हैं।",
    how_3: "वह पाठ चुनती है, फिर कीपैड से सवालों के जवाब देती है।",
    how_4: "ग़लत जवाब? दीदी और आसान तरीके से फिर समझाती हैं।",
    how_5: "वह आवाज़ से कुछ भी पूछ सकती है।",
    how_6: "कभी भी फ़ोन रखें; अगली कॉल वहीं से आगे बढ़ती है।",
    sound_on: "अपनी आवाज़ (साउंड) चालू कीजिए।",
    real_title: "असली कॉल पाइए", real_sub: "दीदी इस फ़ोन पर कॉल करेंगी और सामान्य कॉल पर सिखाएँगी।",
    real_btn: "मेरे फ़ोन पर कॉल करें", real_ok: "📲 दीदी अभी आपके फ़ोन पर कॉल कर रही हैं। उठाइए!",
    real_fail: "कॉल नहीं लग पाई। फिर कोशिश कीजिए।",
    mode_ask: "कुछ भी पूछें", mode_lessons: "पाठ",
    ph_ask: "दीदी को लिखिए…", ph_lessons: "नंबर लिखिए, या सवाल पूछिए…",
    typing: "दीदी लिख रही हैं…", read_aloud: "दीदी के जवाब सुनिए",
    chat_welcome: "नमस्ते! मैं दीदी हूँ। पैसे, बचत, बिज़नेस, पढ़ाई या किसी भी बात के बारे में पूछिए।",
    chat_offline: "अभी दीदी से जुड़ नहीं पा रहे। इंटरनेट देखकर फिर कोशिश कीजिए।",
    no_ai: "हर तरह के सवालों के जवाब के लिए सर्वर पर AI की चाबी (key) चाहिए, जो अभी लगी नहीं है। तब तक इन पाठों से सीखिए। एक चुनिए:",
    no_ai_voice: "हर तरह के सवालों के जवाब के लिए सर्वर पर AI की चाबी चाहिए, जो अभी लगी नहीं है। चैट में पाठ आज़माइए।",
    go_lessons: "📚 पाठ पर जाएँ",
    q_ask: "दीदी से पूछें", q_business: "बिज़नेस हिसाब", q_continue: "आगे जारी रखें", q_choose: "पाठ चुनें",
    q_next: "आगे ▶", q_repeat: "दोबारा ↺", q_again: "एक और चीज़", q_menu: "🏠 मेन्यू", q_lang: "🌐 भाषा",
    voice_idle: "टैप करके बोलना शुरू कीजिए", voice_listening: "सुन रही हैं…", voice_thinking: "दीदी सोच रही हैं…",
    voice_speaking: "दीदी बोल रही हैं… (रोकने के लिए टैप करें)", voice_stop: "रोकें",
    voice_note: "Chrome में सबसे अच्छा चलता है। दीदी सुनती हैं, बोलकर जवाब देती हैं, फिर सुनती हैं।",
    voice_unsupported: "आवाज़ Chrome या Edge में चलती है। यह पेज वहाँ खोलिए, या चैट इस्तेमाल कीजिए।",
    biz_title: "बिज़नेस मदद", price_title: "मैं किस दाम पर बेचूँ?",
    price_cost: "सब कुछ बनाने का कुल खर्च (₹)", price_pieces: "आपने कितने पीस बनाए?",
    price_margin: "हर पीस पर कितना मुनाफ़ा चाहिए (%)", price_btn: "मेरा दाम निकालिए",
    price_check: "संख्याएँ जाँचकर फिर कोशिश कीजिए।",
    biz_ask_title: "बिज़नेस दीदी से पूछें", biz_intro: "दाम, हिसाब रखना, ज़्यादा बेचना या मुनाफ़ा बचाना, कुछ भी पूछिए।",
    biz_ph: "मैं अपना अचार ज़्यादा लोगों को कैसे बेचूँ?", biz_btn: "पूछें", biz_error: "कुछ गड़बड़ हो गई। फिर कोशिश कीजिए।",
    mic_blocked: "माइक बंद है। पता-बार के बाईं ओर वाले निशान से इसे चालू कीजिए।",
    mic_retry: "सुनाई नहीं दिया। फिर कोशिश कीजिए।",
  },

  te: {
    nav_home: "హోమ్", nav_call: "కాల్", nav_chat: "చాట్", nav_voice: "వాయిస్", nav_business: "వ్యాపారం",
    install: "యాప్ ఇన్‌స్టాల్ చేయండి",
    hero_title: "నేర్చుకోండి, సంపాదించండి, ఫోన్‌లో అక్కతో కలిసి.",
    hero_text: "దీదీ హిందీ, తెలుగు లేదా ఇంగ్లీష్‌లో డబ్బు భద్రత, చిన్న వ్యాపార నైపుణ్యాలు నేర్పిస్తారు. స్మార్ట్‌ఫోన్ లేదా? మిస్డ్ కాల్ ఇవ్వండి, దీదీ తిరిగి కాల్ చేస్తారు. ఫోన్ లేదా ల్యాప్‌టాప్ ఉందా? ఇక్కడే చాట్ చేయండి లేదా మాట్లాడండి.",
    tile_call: "దీదీకి కాల్ చేయండి", tile_call_sub: "ఏ ఫోన్‌లోనైనా మిస్డ్ కాల్ ఎలా పని చేస్తుందో చూడండి, లేదా నిజమైన కాల్ పొందండి.",
    tile_chat: "దీదీతో చాట్", tile_chat_sub: "ఏదైనా అడగండి, లేదా రాతలో పాఠం నేర్చుకోండి.",
    tile_voice: "దీదీతో మాట్లాడండి", tile_voice_sub: "చేతులు వాడకుండా, మాట్లాడితే చాలు.",
    tile_business: "వ్యాపార సహాయం", tile_business_sub: "మీ అమ్మకపు ధర లెక్కించండి, వ్యాపార సలహా పొందండి.",
    lessons: "పాఠాలు", lessons_tap: "మొదలుపెట్టడానికి ఒక పాఠంపై నొక్కండి.",
    lesson_1: "🔒 సురక్షితమైన UPI చెల్లింపులు", lesson_2: "🏷️ మీ వస్తువుకు సరైన ధర", lesson_3: "🐷 చిన్న పొదుపు, సురక్షితమైన డబ్బు",
    coming_soon: "త్వరలో: ప్రభుత్వ పథకాలు, టైలరింగ్, బ్యూటీ పని, మరిన్ని భాషలు.",
    call_start: "మొదలుపెట్టడానికి మిస్డ్ కాల్ ఇవ్వండి", call_sent: "మిస్డ్ కాల్ వెళ్ళింది. ఫోన్ పెట్టేసి వేచి ఉండండి…",
    call_ringing: "📲 దీదీ మీకు తిరిగి కాల్ చేస్తున్నారు…", call_on: "🟢 దీదీతో మాట్లాడుతున్నారు",
    call_ended: "కాల్ ముగిసింది. ఆగిన చోటు నుంచి కొనసాగించడానికి మళ్ళీ కాల్ చేయండి.",
    call_declined: "కాల్ తిరస్కరించారు. ఎప్పుడైనా మళ్ళీ మిస్డ్ కాల్ ఇవ్వండి.",
    call_listening: "🎤 దీదీ వింటున్నారు… ఇప్పుడు మాట్లాడండి", call_error: "ఇప్పుడు దీదీని చేరలేకపోతున్నాం. మళ్ళీ ప్రయత్నించండి.",
    keys_help: "✱ భాష · # మెనూ · 🎤 ఎప్పుడైనా అడగండి",
    btn_missed: "📞 మిస్డ్ కాల్", btn_ask: "🎤 అడగండి", btn_listening: "వింటున్నారు", btn_end: "ముగించు",
    incoming: "మీకు కాల్ చేస్తున్నారు…",
    type_amount: "⌨️ మొత్తం టైప్ చేసి, # నొక్కండి", amount_status: "పంపడానికి # నొక్కండి",
    how_title: "కాల్ ఎలా పని చేస్తుంది",
    how_1: "ఆమె మిస్డ్ కాల్ ఇస్తుంది. ఆమెకు ఖర్చు ఉండదు.",
    how_2: "దీదీ తిరిగి కాల్ చేసి భాష అడుగుతారు.",
    how_3: "ఆమె పాఠం ఎంచుకుని, కీప్యాడ్‌తో ప్రశ్నలకు జవాబిస్తుంది.",
    how_4: "తప్పు జవాబా? దీదీ ఇంకా సులభంగా మళ్ళీ వివరిస్తారు.",
    how_5: "ఆమె మాటతో ఏదైనా అడగవచ్చు.",
    how_6: "ఎప్పుడైనా ఫోన్ పెట్టేయవచ్చు; తర్వాతి కాల్ అక్కడి నుంచే కొనసాగుతుంది.",
    sound_on: "మీ సౌండ్ ఆన్ చేయండి.",
    real_title: "నిజమైన కాల్ పొందండి", real_sub: "దీదీ ఈ ఫోన్‌కు కాల్ చేసి, సాధారణ కాల్‌లో నేర్పిస్తారు.",
    real_btn: "నా ఫోన్‌కు కాల్ చేయండి", real_ok: "📲 దీదీ ఇప్పుడు మీ ఫోన్‌కు కాల్ చేస్తున్నారు. ఎత్తండి!",
    real_fail: "కాల్ కలవలేదు. మళ్ళీ ప్రయత్నించండి.",
    mode_ask: "ఏదైనా అడగండి", mode_lessons: "పాఠాలు",
    ph_ask: "దీదీకి రాయండి…", ph_lessons: "నంబర్ టైప్ చేయండి, లేదా ప్రశ్న అడగండి…",
    typing: "దీదీ రాస్తున్నారు…", read_aloud: "దీదీ జవాబులు వినండి",
    chat_welcome: "నమస్తే! నేను దీదీ. డబ్బు, పొదుపు, వ్యాపారం, చదువు, ఏ విషయం గురించైనా అడగండి.",
    chat_offline: "ఇప్పుడు దీదీని చేరలేకపోతున్నాం. ఇంటర్నెట్ చూసి మళ్ళీ ప్రయత్నించండి.",
    no_ai: "ఏ ప్రశ్నకైనా జవాబు ఇవ్వడానికి సర్వర్‌లో AI కీ (key) కావాలి, అది ఇంకా పెట్టలేదు. అప్పటివరకు ఈ పాఠాలతో నేర్చుకోండి. ఒకటి ఎంచుకోండి:",
    no_ai_voice: "ఏ ప్రశ్నకైనా జవాబుకు సర్వర్‌లో AI కీ కావాలి, అది ఇంకా పెట్టలేదు. చాట్‌లో పాఠాలు ప్రయత్నించండి.",
    go_lessons: "📚 పాఠాలకు వెళ్ళండి",
    q_ask: "దీదీని అడగండి", q_business: "వ్యాపార లెక్క", q_continue: "కొనసాగించండి", q_choose: "పాఠం ఎంచుకోండి",
    q_next: "తర్వాత ▶", q_repeat: "మళ్ళీ ↺", q_again: "ఇంకో వస్తువు", q_menu: "🏠 మెనూ", q_lang: "🌐 భాష",
    voice_idle: "నొక్కి మాట్లాడటం మొదలుపెట్టండి", voice_listening: "వింటున్నారు…", voice_thinking: "దీదీ ఆలోచిస్తున్నారు…",
    voice_speaking: "దీదీ మాట్లాడుతున్నారు… (ఆపడానికి నొక్కండి)", voice_stop: "ఆపండి",
    voice_note: "Chromeలో బాగా పని చేస్తుంది. దీదీ వింటారు, మాట్లాడి జవాబిస్తారు, మళ్ళీ వింటారు.",
    voice_unsupported: "వాయిస్ Chrome లేదా Edgeలో పని చేస్తుంది. ఈ పేజీని అక్కడ తెరవండి, లేదా చాట్ వాడండి.",
    biz_title: "వ్యాపార సహాయం", price_title: "నేను ఏ ధరకు అమ్మాలి?",
    price_cost: "అన్నీ తయారు చేయడానికి మొత్తం ఖర్చు (₹)", price_pieces: "మీరు ఎన్ని పీస్‌లు చేశారు?",
    price_margin: "ఒక్కో పీస్‌పై ఎంత లాభం కావాలి (%)", price_btn: "నా ధర లెక్కించండి",
    price_check: "సంఖ్యలు సరిచూసి మళ్ళీ ప్రయత్నించండి.",
    biz_ask_title: "బిజినెస్ దీదీని అడగండి", biz_intro: "ధర, లెక్కలు రాయడం, ఎక్కువ అమ్మడం, లాభం దాచుకోవడం గురించి అడగండి.",
    biz_ph: "నా ఊరగాయలు ఎక్కువ మందికి ఎలా అమ్మాలి?", biz_btn: "అడగండి", biz_error: "ఏదో తప్పు జరిగింది. మళ్ళీ ప్రయత్నించండి.",
    mic_blocked: "మైక్ ఆపబడింది. అడ్రస్ బార్ ఎడమ వైపు ఉన్న గుర్తు నుంచి అనుమతించండి.",
    mic_retry: "వినిపించలేదు. మళ్ళీ ప్రయత్నించండి.",
  },
};

function detectLang() {
  const fromLink = new URLSearchParams(location.search).get("lang");   // e.g. /?lang=te
  if (UI_TEXT[fromLink]) return fromLink;
  try {
    const saved = localStorage.getItem("didi_lang");
    if (UI_TEXT[saved]) return saved;
  } catch (e) {}
  const browser = (navigator.language || "").slice(0, 2);
  return UI_TEXT[browser] ? browser : "en";
}

let uiLang = detectLang();
const langListeners = [];   // sections that must redraw when the language changes

function t(key) {
  return UI_TEXT[uiLang][key] || UI_TEXT.en[key] || key;
}

function applyUiText() {
  document.documentElement.lang = uiLang;
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  document.querySelectorAll("[data-i18n-title]").forEach(el => { el.title = t(el.dataset.i18nTitle); });
}

function setUiLang(lang) {
  if (!UI_TEXT[lang] || lang === uiLang) return;
  uiLang = lang;
  try { localStorage.setItem("didi_lang", lang); } catch (e) {}
  const picker = document.getElementById("uiLang");
  if (picker) picker.value = lang;
  applyUiText();
  langListeners.forEach(fn => fn(lang));
}
