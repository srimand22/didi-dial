// One learner id per browser, shared by the phone demo and text mode,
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

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: USER, ...body }),
  });
  return res.json();
}

// ---------- tabs ----------

document.querySelectorAll(".tab").forEach(tab => {
  tab.onclick = () => {
    document.querySelectorAll(".tab, .panel").forEach(el => el.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(tab.dataset.tab).classList.add("active");
    if (tab.dataset.tab === "chat" && !chatStarted) startChat();
  };
});

// ---------- phone simulator ----------

const callBtn = document.getElementById("callBtn");
const endBtn = document.getElementById("endBtn");
const micBtn = document.getElementById("micBtn");
const statusEl = document.getElementById("callStatus");
const caption = document.getElementById("caption");
const progressBar = document.getElementById("phoneProgress");

let onCall = false;
let currentLang = "hi";

// ---------- speech ----------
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
  currentAudio.play().catch(err => {
    console.warn("Audio did not play:", err.message);
    playNextAudio();
  });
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

function showReply(reply) {
  currentLang = reply.lang;
  caption.textContent = reply.lines.join("\n\n");
  const done = reply.stage === "lesson" || reply.stage === "quiz" ? reply.step + 1 : 0;
  progressBar.style.width = (100 * done / reply.total_steps) + "%";

  if (reply.stage === "lang") {
    // the welcome mixes three languages, so each part gets its own voice
    const [hi, te, en] = splitWelcome(reply.lines[0]);
    speak([{ text: hi, lang: "hi" }, { text: te, lang: "te" }, { text: en, lang: "en" }]);
  } else {
    // in "ask Didi anything" mode, start listening as soon as she stops talking
    const listenAfter = reply.stage === "ask" && onCall && recognitionSupported();
    speak(reply.lines.map(text => ({ text, lang: reply.lang })), listenAfter ? startListening : null);
  }
}

function splitWelcome(text) {
  const teStart = text.search(/[\u0C00-\u0C7F]/);
  const enStart = text.indexOf("For English");
  return [text.slice(0, teStart), text.slice(teStart, enStart), text.slice(enStart)];
}

callBtn.onclick = () => {
  callBtn.disabled = true;
  statusEl.textContent = "Missed call sent…";
  caption.textContent = "";
  setTimeout(() => {
    statusEl.textContent = "📲 Didi is calling you back…";
    callBtn.textContent = "Answer";
    callBtn.disabled = false;
    callBtn.onclick = answerCall;
  }, 1500);
};

async function answerCall() {
  onCall = true;
  callBtn.disabled = true;
  endBtn.disabled = false;
  micBtn.disabled = !recognitionSupported();
  statusEl.textContent = "🟢 On call with Didi";
  showReply(await api("/api/start", { channel: "phone" }));
}

endBtn.onclick = () => {
  onCall = false;
  stopSpeaking();
  statusEl.textContent = "Call ended. Call again to continue.";
  callBtn.textContent = "📞 Missed call";
  callBtn.disabled = false;
  callBtn.onclick = () => location.reload();
  endBtn.disabled = true;
  micBtn.disabled = true;
};

document.querySelectorAll("#keypad button").forEach(key => {
  key.onclick = async () => {
    if (!onCall) return;
    stopSpeaking();
    showReply(await api("/api/turn", { text: key.textContent }));
  };
});

// voice questions (Chrome / Edge)
function recognitionSupported() {
  return "webkitSpeechRecognition" in window || "SpeechRecognition" in window;
}

let listening = false;

function startListening() {
  if (listening || !onCall) return;
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[currentLang];
  stopSpeaking();
  listening = true;
  micBtn.classList.add("listening");
  micBtn.textContent = "Listening";
  statusEl.textContent = "🎤 Didi is listening… speak now";

  rec.onresult = async e => {
    const question = e.results[0][0].transcript;
    caption.textContent = "🗣️ " + question + "\n\n…";
    showReply(await api("/api/turn", { text: question }));
  };
  rec.onerror = e => {
    caption.textContent = e.error === "not-allowed"
      ? "🎤 Microphone is blocked. Click the icon at the left of the address bar and allow the microphone."
      : "🎤 Didn't catch that. Tap 🎤 Ask and speak again.";
  };
  rec.onend = () => {
    listening = false;
    micBtn.classList.remove("listening");
    micBtn.textContent = "🎤 Ask";
    if (onCall) statusEl.textContent = "🟢 On call with Didi";
  };
  rec.start();
}

micBtn.onclick = startListening;

// ---------- text mode ----------

const messages = document.getElementById("messages");
const quick = document.getElementById("quick");
const chatForm = document.getElementById("chatForm");
const chatText = document.getElementById("chatText");
let chatStarted = false;

const QUICK_KEYS = {
  lang: [["1", "हिंदी"], ["2", "తెలుగు"], ["3", "English"]],
  menu: [["1", "Lessons"], ["2", "Ask Didi anything"], ["4", "Business help"]],
  resume: [["1", "Continue"], ["2", "Start again"]],
  lesson: [["1", "Next ▶"], ["2", "Repeat ↺"]],
  quiz: [["1", "1"], ["2", "2"]],
  ask: [],
};
const ALWAYS_KEYS = [["#", "🏠 Menu"], ["*", "🌐 Language"]];

function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = "msg " + who;
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

function showChatReply(reply) {
  reply.lines.forEach(line => addMessage(line, "didi"));
  quick.innerHTML = "";
  const keys = reply.choices || QUICK_KEYS[reply.stage] || [];   // lesson list comes from the server
  const extra = reply.stage === "lang" ? [] : ALWAYS_KEYS;
  keys.concat(extra).forEach(([key, label]) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.onclick = () => sendChat(key, label);
    quick.appendChild(b);
  });
}

async function startChat() {
  chatStarted = true;
  showChatReply(await api("/api/start", { channel: "web" }));
}

async function sendChat(text, label) {
  addMessage(label || text, "me");
  showChatReply(await api("/api/turn", { text }));
}

chatForm.onsubmit = e => {
  e.preventDefault();
  const text = chatText.value.trim();
  if (!text) return;
  chatText.value = "";
  sendChat(text);
};

// ---------- business helper ----------

const bizLang = document.getElementById("bizLang");

function showResult(el, text) {
  el.textContent = text;   // textContent, so an answer can never inject HTML
  el.hidden = false;
}

async function postJson(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.ok ? res.json() : null;
}

document.getElementById("priceForm").onsubmit = async event => {
  event.preventDefault();
  const result = document.getElementById("priceResult");
  const plan = await postJson("/api/business/price", {
    total_cost: Number(document.getElementById("totalCost").value),
    pieces: Number(document.getElementById("pieces").value),
    margin: Number(document.getElementById("margin").value || 0),
    lang: bizLang.value,
  });
  showResult(result, plan ? plan.message : "Please check the numbers and try again.");
};

document.getElementById("askForm").onsubmit = async event => {
  event.preventDefault();
  const result = document.getElementById("askResult");
  const button = event.target.querySelector("button");
  button.disabled = true;
  showResult(result, "Didi is thinking…");
  const reply = await postJson("/api/business/ask", {
    question: document.getElementById("bizQuestion").value,
    lang: bizLang.value,
  });
  showResult(result, reply ? reply.answer : "Something went wrong. Please try again.");
  button.disabled = false;
};
