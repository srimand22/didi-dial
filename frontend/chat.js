// Chat with Didi (free questions, or lessons in text) and the hands-free voice assistant.
// Everything follows the site language (uiLang).

const messagesEl = document.getElementById("messages");
const quick = document.getElementById("quick");
const chatForm = document.getElementById("chatForm");
const chatText = document.getElementById("chatText");
const speakToggle = document.getElementById("speakToggle");
const chatMic = document.getElementById("chatMic");

const LANG_KEY = { hi: "1", te: "2", en: "3" };   // the tutor's language menu

let chatMode = "ask";
let readAloud = false;
const askHistory = [];      // [{ role: "user" | "assistant", text }]
const lessonHistory = [];   // [{ who: "me" | "didi", text }]
let lessonStarted = false;
let lessonStage = "";
let lessonLang = uiLang;
let lessonBusy = false;

function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = "msg " + who;
  div.textContent = text;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return div;
}

function addButtons(buttons) {
  quick.innerHTML = "";
  buttons.forEach(([label, onClick]) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.onclick = onClick;
    quick.appendChild(b);
  });
}

function setChatMode(mode) {
  chatMode = mode;
  document.querySelectorAll("#chatMode button").forEach(b => b.classList.toggle("on", b.dataset.mode === mode));
  stopSpeaking();
  renderChat();
}

function renderChat() {
  messagesEl.innerHTML = "";
  quick.innerHTML = "";
  if (chatMode === "ask") {
    addMessage(t("chat_welcome"), "didi");
    askHistory.forEach(m => addMessage(m.text, m.role === "user" ? "me" : "didi"));
    chatText.placeholder = t("ph_ask");
  } else {
    lessonHistory.forEach(m => addMessage(m.text, m.who));
    chatText.placeholder = t("ph_lessons");
    if (!lessonStarted) startLessons();
    else showLessonButtons();
  }
}

document.querySelectorAll("#chatMode button").forEach(button => {
  button.onclick = () => setChatMode(button.dataset.mode);
});

speakToggle.onclick = () => {
  readAloud = !readAloud;
  speakToggle.textContent = readAloud ? "🔊" : "🔇";
  speakToggle.classList.toggle("on", readAloud);
  if (!readAloud) stopSpeaking();
};

// ---------- "Ask anything" ----------

async function askDidi(text) {
  askHistory.push({ role: "user", text });
  addMessage(text, "me");
  const typing = addMessage(t("typing"), "didi typing");
  const recent = askHistory.slice(-10).map(m => ({ role: m.role, text: m.text.slice(0, 800) }));
  const data = await api("/api/chat", { lang: uiLang, messages: recent });
  typing.remove();

  if (data && !data.ai) {
    // no AI key on the server: say so plainly and send her to the lessons
    askHistory.pop();
    addMessage(t("no_ai"), "didi");
    addButtons([lessonButton("1"), lessonButton("2"), lessonButton("3")]);
    return;
  }
  const reply = data ? data.reply : t("chat_offline");
  if (data) askHistory.push({ role: "assistant", text: reply });
  else askHistory.pop();
  addMessage(reply, "didi");
  if (readAloud && data) speak(sentences(reply, uiLang));
}

// ---------- "Lessons" (same lessons as the phone call, in text) ----------

function lessonButton(key) {
  return [t("lesson_" + key), () => openLesson(key)];
}

function showLessonButtons() {
  const key = (k, label) => [label, () => sendLesson(k, label)];
  const always = [key("#", t("q_menu")), key("*", t("q_lang"))];
  const byStage = {
    // the menu shows the lessons themselves, so nothing starts until she picks one
    menu: [lessonButton("1"), lessonButton("2"), lessonButton("3"),
           key("2", t("q_ask")), key("4", t("q_business"))],
    pick: [lessonButton("1"), lessonButton("2"), lessonButton("3")],
    resume: [key("1", t("q_continue")), key("2", t("q_choose"))],
    lesson: [key("1", t("q_next")), key("2", t("q_repeat"))],
    quiz: [key("1", "1"), key("2", "2")],
    business_result: [key("1", t("q_again"))],
    lang: [key("1", "हिंदी"), key("2", "తెలుగు"), key("3", "English")],
  };
  const buttons = byStage[lessonStage] || [];
  const extra = lessonStage === "lang" || lessonStage === "menu" ? [] : always;
  addButtons(buttons.concat(extra));
}

function showLessonReply(reply, quiet) {
  if (!reply) {
    addMessage(t("call_error"), "didi");
    return;
  }
  lessonStage = reply.stage;
  if (reply.stage !== "lang") {
    lessonLang = reply.lang;
    setUiLang(reply.lang);   // the site follows the language she chose
  }
  if (!quiet) {
    reply.lines.forEach(line => {
      lessonHistory.push({ who: "didi", text: line });
      if (chatMode === "lessons") addMessage(line, "didi");
    });
    if (readAloud && reply.stage !== "lang") speak(reply.lines.map(text => ({ text, lang: reply.lang })));
  }
  if (chatMode === "lessons") showLessonButtons();
}

async function turn(text) {
  return api("/api/turn", { text });
}

// starts the lesson flow already in the site's language, so she sees the lessons straight away
async function startLessons() {
  lessonStarted = true;
  lessonBusy = true;
  await api("/api/start", { channel: "web" });
  showLessonReply(await turn(LANG_KEY[uiLang]));
  lessonBusy = false;
}

async function sendLesson(text, label) {
  if (lessonBusy) return;
  lessonHistory.push({ who: "me", text: label || text });
  addMessage(label || text, "me");
  showLessonReply(await turn(text));
}

// opens one lesson from anywhere (home page chips, menu buttons) without auto-starting another
async function openLesson(key) {
  if (lessonBusy) return;
  location.hash = "#chat";
  if (chatMode !== "lessons") setChatMode("lessons");
  while (lessonBusy) await new Promise(r => setTimeout(r, 100));   // let startLessons finish
  lessonBusy = true;
  stopSpeaking();
  const label = t("lesson_" + key);
  lessonHistory.push({ who: "me", text: label });
  addMessage(label, "me");

  // walk the menus to the lesson list, then pick the lesson
  let reply = null;
  for (let i = 0; i < 6 && lessonStage !== "pick"; i++) {
    const next = { lang: LANG_KEY[uiLang], resume: "2", menu: "1" }[lessonStage] || "#";
    reply = await turn(next);
    if (!reply) break;
    showLessonReply(reply, true);
  }
  reply = await turn(key);
  showLessonReply(reply);
  lessonBusy = false;
}

document.querySelectorAll("[data-lesson]").forEach(chip => {
  chip.onclick = () => openLesson(chip.dataset.lesson);
});

// ---------- typing and the mic ----------

chatForm.onsubmit = e => {
  e.preventDefault();
  const text = chatText.value.trim();
  if (!text) return;
  chatText.value = "";
  stopSpeaking();
  if (chatMode === "ask") askDidi(text);
  else sendLesson(text);
};

chatMic.hidden = !canListen();
chatMic.onclick = () => {
  stopSpeaking();
  chatMic.classList.add("listening");
  listenOnce(uiLang, {
    onText: text => {
      chatText.value = text;
      chatForm.requestSubmit();
    },
    onError: error => addMessage(micErrorText(error), "didi typing"),
    onEnd: () => chatMic.classList.remove("listening"),
  });
};

// when the site language changes, the lessons switch language too
langListeners.push(async lang => {
  if (lessonStarted && lessonLang !== lang && !lessonBusy) {
    lessonBusy = true;
    await turn("*");
    showLessonReply(await turn(LANG_KEY[lang]));
    lessonBusy = false;
  }
  if (!lessonBusy) renderChat();
});

viewOpeners.chat = () => { if (!messagesEl.children.length) renderChat(); };

// ---------- voice assistant: listen -> think -> speak -> listen again ----------

const orb = document.getElementById("orb");
const voiceState = document.getElementById("voiceState");
const voiceHeard = document.getElementById("voiceHeard");
const voiceReply = document.getElementById("voiceReply");
const voiceStop = document.getElementById("voiceStop");

const voiceHistory = [];
let voiceOn = false;
let voiceRec = null;
let silentTries = 0;
let voiceStateKey = "voice_idle";

function setVoiceState(state) {
  orb.className = "orb " + (state === "idle" ? "" : state);
  voiceStateKey = "voice_" + state;
  voiceState.textContent = t(voiceStateKey);
  voiceStop.hidden = state === "idle";
}

langListeners.push(() => {
  voiceState.textContent = t(voiceStateKey);
  voiceHistory.length = 0;
});

function voiceListen() {
  if (!voiceOn) return;
  setVoiceState("listening");
  let heard = false;
  voiceRec = listenOnce(uiLang, {
    onText: text => {
      heard = true;
      silentTries = 0;
      voiceHeard.textContent = "🗣️ " + text;
      voiceAnswer(text);
    },
    onError: error => {
      if (error === "not-allowed") {
        voiceReply.textContent = micErrorText(error);
        stopVoice();
      }
    },
    onEnd: () => {
      voiceRec = null;
      if (!voiceOn || heard) return;
      silentTries += 1;
      if (silentTries < 2) voiceListen();   // give her one more chance to speak
      else stopVoice();
    },
  });
}

async function voiceAnswer(text) {
  setVoiceState("thinking");
  voiceHistory.push({ role: "user", text });
  const data = await api("/api/chat", { lang: uiLang, messages: voiceHistory.slice(-10) });
  if (!voiceOn) return;
  let reply;
  if (!data) reply = t("chat_offline");
  else if (!data.ai) reply = t("no_ai_voice");
  else reply = data.reply;
  if (data && data.ai) voiceHistory.push({ role: "assistant", text: reply });
  else voiceHistory.pop();
  voiceReply.textContent = reply;
  setVoiceState("speaking");
  // without AI there is nothing to talk about, so stop after explaining
  speak(sentences(reply, uiLang), data && data.ai ? voiceListen : stopVoice);
}

function stopVoice() {
  voiceOn = false;
  silentTries = 0;
  stopSpeaking();
  if (voiceRec) voiceRec.abort();
  voiceRec = null;
  setVoiceState("idle");
}

orb.onclick = () => {
  if (!canListen()) {
    voiceReply.textContent = t("voice_unsupported");
    return;
  }
  if (orb.classList.contains("speaking")) {   // interrupt Didi and listen
    stopSpeaking();
    voiceListen();
    return;
  }
  if (voiceOn) { stopVoice(); return; }
  voiceOn = true;
  voiceHeard.textContent = "";
  voiceReply.textContent = "";
  voiceListen();
};

voiceStop.onclick = stopVoice;
window.addEventListener("hashchange", () => { if (location.hash !== "#voice") stopVoice(); });
