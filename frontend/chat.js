// Chat with Didi (free questions, or lessons in text) and the hands-free voice assistant.

const messagesEl = document.getElementById("messages");
const quick = document.getElementById("quick");
const chatForm = document.getElementById("chatForm");
const chatText = document.getElementById("chatText");
const chatLang = document.getElementById("chatLang");
const speakToggle = document.getElementById("speakToggle");
const chatMic = document.getElementById("chatMic");

const WELCOME = {
  hi: "नमस्ते! मैं दीदी हूँ। पैसे, बचत, बिज़नेस, पढ़ाई या किसी भी बात के बारे में पूछिए।",
  te: "నమస్తే! నేను దీదీ. డబ్బు, పొదుపు, వ్యాపారం, చదువు, ఏ విషయం గురించైనా అడగండి.",
  en: "Hello! I'm Didi. Ask me anything about money, savings, business, studies or daily life.",
};

let chatMode = "ask";
let readAloud = false;
const askHistory = [];      // [{ role: "user" | "assistant", text }]
const lessonHistory = [];   // [{ who: "me" | "didi", text }]
let lessonStarted = false;
let lessonStage = "lang";
let lessonLang = "hi";

function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = "msg " + who;
  div.textContent = text;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return div;
}

function renderChat() {
  messagesEl.innerHTML = "";
  quick.innerHTML = "";
  chatLang.hidden = chatMode !== "ask";
  if (chatMode === "ask") {
    addMessage(WELCOME[chatLang.value], "didi");
    askHistory.forEach(m => addMessage(m.text, m.role === "user" ? "me" : "didi"));
    chatText.placeholder = "Message Didi…";
  } else {
    lessonHistory.forEach(m => addMessage(m.text, m.who));
    chatText.placeholder = "Type a number, or ask a question…";
    if (!lessonStarted) startLessons();
  }
}

document.querySelectorAll("#chatMode button").forEach(button => {
  button.onclick = () => {
    chatMode = button.dataset.mode;
    document.querySelectorAll("#chatMode button").forEach(b => b.classList.toggle("on", b === button));
    stopSpeaking();
    renderChat();
  };
});

chatLang.onchange = renderChat;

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
  const typing = addMessage("Didi is typing…", "didi typing");
  const recent = askHistory.slice(-10).map(m => ({ role: m.role, text: m.text.slice(0, 800) }));
  const data = await api("/api/chat", { lang: chatLang.value, messages: recent });
  typing.remove();
  const reply = data ? data.reply : "Can't reach Didi right now. Please check your internet and try again.";
  askHistory.push({ role: "assistant", text: reply });
  addMessage(reply, "didi");
  if (readAloud) speak(sentences(reply, chatLang.value));
}

// ---------- "Lessons" (same lessons as the phone call, in text) ----------

const QUICK_KEYS = {
  lang: [["1", "हिंदी"], ["2", "తెలుగు"], ["3", "English"]],
  menu: [["1", "Lessons"], ["2", "Ask Didi"], ["4", "Business calculator"]],
  resume: [["1", "Continue"], ["2", "Start again"]],
  lesson: [["1", "Next ▶"], ["2", "Repeat ↺"]],
  quiz: [["1", "1"], ["2", "2"]],
  business_result: [["1", "Another item"]],
};
const ALWAYS_KEYS = [["#", "🏠 Menu"], ["*", "🌐 Language"]];

function showLessonReply(reply) {
  if (!reply) {
    addMessage("Can't reach Didi right now. Please try again.", "didi");
    return;
  }
  lessonStage = reply.stage;
  lessonLang = reply.lang;
  reply.lines.forEach(line => {
    lessonHistory.push({ who: "didi", text: line });
    if (chatMode === "lessons") addMessage(line, "didi");
  });
  quick.innerHTML = "";
  const keys = reply.choices || QUICK_KEYS[reply.stage] || [];   // lesson list comes from the server
  const extra = reply.stage === "lang" ? [] : ALWAYS_KEYS;
  keys.concat(extra).forEach(([key, label]) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.onclick = () => sendLesson(key, label);
    quick.appendChild(b);
  });
  if (readAloud && reply.stage !== "lang") speak(reply.lines.map(text => ({ text, lang: reply.lang })));
}

async function startLessons() {
  lessonStarted = true;
  showLessonReply(await api("/api/start", { channel: "web" }));
}

async function sendLesson(text, label) {
  lessonHistory.push({ who: "me", text: label || text });
  addMessage(label || text, "me");
  showLessonReply(await api("/api/turn", { text }));
}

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
  const lang = chatMode === "ask" ? chatLang.value : lessonLang;
  listenOnce(lang, {
    onText: text => {
      chatText.value = text;
      chatForm.requestSubmit();
    },
    onError: error => addMessage(micErrorText(error), "didi typing"),
    onEnd: () => chatMic.classList.remove("listening"),
  });
};

viewOpeners.chat = () => { if (!messagesEl.children.length) renderChat(); };

// ---------- voice assistant: listen -> think -> speak -> listen again ----------

const orb = document.getElementById("orb");
const voiceState = document.getElementById("voiceState");
const voiceHeard = document.getElementById("voiceHeard");
const voiceReply = document.getElementById("voiceReply");
const voiceStop = document.getElementById("voiceStop");
const voiceLang = document.getElementById("voiceLang");

const VOICE_TEXT = {
  idle: "Tap and start talking",
  listening: "Listening…",
  thinking: "Didi is thinking…",
  speaking: "Didi is speaking… (tap to interrupt)",
};

const voiceHistory = [];
let voiceOn = false;
let voiceRec = null;
let silentTries = 0;

function setVoiceState(state) {
  orb.className = "orb " + (state === "idle" ? "" : state);
  voiceState.textContent = VOICE_TEXT[state];
  voiceStop.hidden = state === "idle";
}

function voiceListen() {
  if (!voiceOn) return;
  setVoiceState("listening");
  let heard = false;
  voiceRec = listenOnce(voiceLang.value, {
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
  const data = await api("/api/chat", { lang: voiceLang.value, messages: voiceHistory.slice(-10) });
  if (!voiceOn) return;
  const reply = data ? data.reply : "Sorry, I can't reach Didi right now.";
  voiceHistory.push({ role: "assistant", text: reply });
  voiceReply.textContent = reply;
  setVoiceState("speaking");
  speak(sentences(reply, voiceLang.value), voiceListen);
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
    voiceReply.textContent = "Voice works in Chrome or Edge. Please open this page there, or use Chat.";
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
voiceLang.onchange = () => { voiceHistory.length = 0; };
viewOpeners.voice = () => {};
window.addEventListener("hashchange", () => { if (location.hash !== "#voice") stopVoice(); });
