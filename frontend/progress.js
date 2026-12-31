// Progress, badges and certificates.
// Shows "2 of 5 lessons done" on the home page, suggests the next lesson,
// and celebrates with a certificate when a lesson is finished (on the call or in chat).

const BADGE = { upi_safety: "🔒", pricing: "🏷️", savings: "🐷", accounts: "📒", whatsapp_selling: "🛍️" };

// words used only here, added to the site's dictionary
const PROGRESS_TEXT = {
  en: {
    lesson_4: "📒 Keeping simple accounts", lesson_5: "🛍️ Selling on WhatsApp",
    progress_title: "Your progress", progress_count: "{done} of {total} lessons done",
    progress_empty: "Finish a lesson to earn your first badge.", progress_all: "All lessons done. Well done, champion!",
    next_lesson: "Next lesson", in_progress: "in progress",
    cert_title: "Well done!", cert_line: "has completed the lesson", cert_from: "Didi Dial · Team Setu",
    cert_name_ph: "Your name", cert_print: "🖨️ Print or save", cert_close: "Close", cert_next: "Next:",
    hero_bubble: "Namaste! I'm Didi.",
  },
  hi: {
    lesson_4: "📒 आसान हिसाब-किताब", lesson_5: "🛍️ WhatsApp पर सामान बेचना",
    progress_title: "आपकी प्रगति", progress_count: "{total} में से {done} पाठ पूरे",
    progress_empty: "पहला बैज पाने के लिए एक पाठ पूरा कीजिए।", progress_all: "सारे पाठ पूरे! बहुत बढ़िया!",
    next_lesson: "अगला पाठ", in_progress: "चल रहा है",
    cert_title: "शाबाश!", cert_line: "ने यह पाठ पूरा किया", cert_from: "दीदी डायल · टीम सेतु",
    cert_name_ph: "आपका नाम", cert_print: "🖨️ प्रिंट या सेव करें", cert_close: "बंद करें", cert_next: "अगला:",
    hero_bubble: "नमस्ते! मैं दीदी हूँ।",
  },
  te: {
    lesson_4: "📒 సులభమైన లెక్కలు", lesson_5: "🛍️ WhatsAppలో వస్తువులు అమ్మడం",
    progress_title: "మీ ప్రగతి", progress_count: "{total}లో {done} పాఠాలు పూర్తయ్యాయి",
    progress_empty: "మొదటి బ్యాడ్జ్ కోసం ఒక పాఠం పూర్తి చేయండి.", progress_all: "అన్ని పాఠాలు పూర్తయ్యాయి! చాలా బాగుంది!",
    next_lesson: "తర్వాతి పాఠం", in_progress: "జరుగుతోంది",
    cert_title: "శభాష్!", cert_line: "ఈ పాఠం పూర్తి చేశారు", cert_from: "దీదీ డయల్ · టీమ్ సేతు",
    cert_name_ph: "మీ పేరు", cert_print: "🖨️ ప్రింట్ లేదా సేవ్", cert_close: "మూసివేయండి", cert_next: "తర్వాత:",
    hero_bubble: "నమస్తే! నేను దీదీ.",
  },
};
Object.keys(PROGRESS_TEXT).forEach(lang => Object.assign(UI_TEXT[lang], PROGRESS_TEXT[lang]));
applyUiText();

let progress = null;   // last answer from /api/progress

async function loadProgress() {
  try {
    const res = await fetch(`/api/progress?user_id=${USER}&lang=${uiLang}`);
    if (res.ok) progress = await res.json();
  } catch (e) {}
  drawProgress();
  return progress;
}

function nextLesson() {
  if (!progress) return null;
  return progress.lessons.find(l => l.in_progress) || progress.lessons.find(l => !l.done) || null;
}

function drawProgress() {
  const card = document.getElementById("progressCard");
  if (!card || !progress) return;
  const { done, total, lessons } = progress;
  document.getElementById("progressCount").textContent =
    t("progress_count").replace("{done}", done).replace("{total}", total);
  document.getElementById("progressBar").style.width = (100 * done / total) + "%";
  document.getElementById("progressHint").textContent = done === total ? t("progress_all") : done ? "" : t("progress_empty");

  const badges = document.getElementById("badges");
  badges.innerHTML = "";
  lessons.forEach(lesson => {
    const b = document.createElement("button");
    b.className = "badge" + (lesson.done ? " earned" : "");
    b.title = lesson.title;
    const icon = document.createElement("span");
    icon.textContent = (BADGE[lesson.id] || "⭐") + (lesson.done ? "✓" : "");
    const name = document.createElement("small");
    name.textContent = lesson.title + (lesson.in_progress ? " · " + t("in_progress") : "");
    b.append(icon, name);
    b.onclick = () => openLesson(lesson.key);
    badges.appendChild(b);
  });

  const next = nextLesson();
  const nextBtn = document.getElementById("nextLessonBtn");
  nextBtn.hidden = !next;
  if (next) {
    nextBtn.textContent = t("next_lesson") + ": " + (BADGE[next.id] || "") + " " + next.title;
    nextBtn.onclick = () => openLesson(next.key);
  }
}

// ---------- certificate when a lesson is finished ----------

const modal = document.getElementById("certificate");
const certName = document.getElementById("certName");
try { certName.value = localStorage.getItem("didi_name") || ""; } catch (e) {}
certName.oninput = () => { try { localStorage.setItem("didi_name", certName.value); } catch (e) {} };

function showCertificate(lesson) {
  document.getElementById("certBadge").textContent = BADGE[lesson.id] || "⭐";
  document.getElementById("certLesson").textContent = lesson.title;
  document.getElementById("certDate").textContent = new Date().toLocaleDateString(SPEECH_LANG[uiLang]);
  const next = nextLesson();
  const nextBtn = document.getElementById("certNext");
  nextBtn.hidden = !next;
  if (next) {
    nextBtn.textContent = t("cert_next") + " " + next.title;
    nextBtn.onclick = () => { modal.hidden = true; openLesson(next.key); };
  }
  modal.hidden = false;
}

document.getElementById("certClose").onclick = () => { modal.hidden = true; };
document.getElementById("certPrint").onclick = () => window.print();

// A lesson has just ended when a reply goes from a lesson or quiz back to the menu.
// Then fetch progress and celebrate any lesson that is newly done.
const lastStage = {};

async function checkLessonEnd(source, reply) {
  if (!reply) return;
  const was = lastStage[source];
  lastStage[source] = reply.stage;
  if (reply.stage !== "menu" || (was !== "lesson" && was !== "quiz")) return;
  const before = progress ? progress.lessons.filter(l => l.done).map(l => l.id) : [];
  await loadProgress();
  const fresh = progress && progress.lessons.find(l => l.done && !before.includes(l.id));
  if (fresh) setTimeout(() => showCertificate(fresh), 1500);   // let Didi's recap start first
}

// Listen to the replies of the call demo and of the chat lessons without changing their code.
function afterReply(name, source) {
  const original = window[name];
  if (typeof original !== "function") return;
  window[name] = function (reply, ...rest) {
    const result = original.call(this, reply, ...rest);
    checkLessonEnd(source, reply);
    return result;
  };
}

afterReply("showReply", "call");
afterReply("showLessonReply", "chat");

langListeners.push(() => loadProgress());
viewOpeners.home = () => loadProgress();
loadProgress();
