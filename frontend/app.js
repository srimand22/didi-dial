// Shared helpers for every page section: learner id, API calls, speech,
// navigation, announcement banner and "install as app".

// One learner id per browser, shared by the call demo and the chat,
// so a lesson started on the "call" can continue in text and back.
function getUserId() {
  let id = null;
  try { id = localStorage.getItem("didi_user"); } catch (e) {}
  if (!id) {
    id = "web-" + Math.random().toString(36).slice(2, 10);
    try { localStorage.setItem("didi_user", id); } catch (e) {}
  }
  return id;
}

const USER = getUserId();
const SPEECH_LANG = { hi: "hi-IN", te: "te-IN", en: "en-IN" };

async function postJson(path, body) {
  try {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return res.ok ? await res.json() : null;
  } catch (e) {
    return null;   // offline or server down
  }
}

function api(path, body) {
  return postJson(path, { user_id: USER, ...body });
}

// ---------- speaking ----------
// All speech is audio made by the server: browser voices are missing for
// Telugu and unreliable in Chrome after using the mic.

const SPEED = 1.15;
let audioQueue = [];
let currentAudio = null;
let afterSpeaking = null;   // runs once Didi has finished talking

function loadAudio(part) {
  const audio = new Audio(`/api/tts?lang=${part.lang}&text=${encodeURIComponent(part.text)}`);
  audio.preload = "auto";
  audio.defaultPlaybackRate = SPEED;
  audio.playbackRate = SPEED;
  return audio;
}

function playNextAudio() {
  currentAudio = audioQueue.shift();
  if (!currentAudio) {
    const next = afterSpeaking;
    afterSpeaking = null;
    if (next) next();
    return;
  }
  currentAudio.onended = playNextAudio;
  currentAudio.onerror = playNextAudio;
  currentAudio.play().catch(() => playNextAudio());
}

function stopSpeaking() {
  afterSpeaking = null;
  audioQueue = [];
  if (currentAudio) {
    currentAudio.pause();
    currentAudio = null;
  }
}

// parts: [{ text, lang }, ...] spoken one after another
function speak(parts, onDone) {
  stopSpeaking();
  afterSpeaking = onDone || null;
  audioQueue = parts.map(loadAudio);   // all sentences start loading together
  playNextAudio();
}

// long replies are split into sentences so speech starts sooner
function sentences(text, lang) {
  return text.split(/(?<=[.!?।])\s+/).filter(Boolean).map(t => ({ text: t, lang }));
}

// ---------- listening (Chrome / Edge) ----------

function canListen() {
  return "webkitSpeechRecognition" in window || "SpeechRecognition" in window;
}

// Listens for one sentence. handlers: { onText, onError, onEnd }
function listenOnce(lang, handlers) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[lang];
  rec.onresult = e => handlers.onText && handlers.onText(e.results[0][0].transcript);
  rec.onerror = e => handlers.onError && handlers.onError(e.error);
  rec.onend = () => handlers.onEnd && handlers.onEnd();
  rec.start();
  return rec;
}

function micErrorText(error) {
  return t(error === "not-allowed" ? "mic_blocked" : "mic_retry");
}

// ---------- navigation ----------

const VIEWS = ["home", "call", "chat", "voice", "business"];
const viewOpeners = {};   // each section can register a function to run when opened

function showView() {
  const name = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "home";
  VIEWS.forEach(v => { document.getElementById("view-" + v).hidden = v !== name; });
  document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("on", a.dataset.view === name));
  if (name !== "voice" && name !== "chat") stopSpeaking();
  if (viewOpeners[name]) viewOpeners[name]();
  window.scrollTo(0, 0);
}

window.addEventListener("hashchange", showView);
document.addEventListener("DOMContentLoaded", showView);

// ---------- one language for the whole site ----------

const uiLangPicker = document.getElementById("uiLang");
uiLangPicker.value = uiLang;
uiLangPicker.onchange = () => setUiLang(uiLangPicker.value);
applyUiText();

// ---------- announcement from the admin page ----------

fetch("/api/announcement")
  .then(r => r.json())
  .then(data => {
    const box = document.getElementById("announcement");
    if (data.text) {
      box.textContent = "📢 " + data.text;   // textContent: never treated as HTML
      box.hidden = false;
    }
  })
  .catch(() => {});

// ---------- install as an app ----------

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

let installPrompt = null;
const installBtn = document.getElementById("installBtn");

window.addEventListener("beforeinstallprompt", e => {
  e.preventDefault();
  installPrompt = e;
  installBtn.hidden = false;
});

installBtn.onclick = async () => {
  if (!installPrompt) return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt = null;
  installBtn.hidden = true;
};
