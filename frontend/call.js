// Phone call demo: missed call -> Didi rings back -> lesson on the keypad.
// Also the "Get a real call" box, shown only when the server can make real calls.

const callBtn = document.getElementById("callBtn");
const endBtn = document.getElementById("endBtn");
const micBtn = document.getElementById("micBtn");
const statusEl = document.getElementById("callStatus");
const caption = document.getElementById("caption");
const progressBar = document.getElementById("phoneProgress");
const incoming = document.getElementById("incoming");

let onCall = false;
let callLang = "hi";
let callStage = "";
let typedAmount = "";   // digits typed for the business calculator, sent with #

// ---------- ringtone, made in the browser (no sound file needed) ----------

let ringContext = null;
let ringTimer = null;

function ringOnce() {
  const ctx = ringContext;
  const now = ctx.currentTime;
  // classic Indian ring: two short bursts, then a pause
  [0, 0.6].forEach(start => {
    const gain = ctx.createGain();
    gain.gain.setValueAtTime(0, now + start);
    gain.gain.linearRampToValueAtTime(0.15, now + start + 0.03);
    gain.gain.setValueAtTime(0.15, now + start + 0.4);
    gain.gain.linearRampToValueAtTime(0, now + start + 0.45);
    gain.connect(ctx.destination);
    [400, 450].forEach(freq => {
      const osc = ctx.createOscillator();
      osc.frequency.value = freq;
      osc.connect(gain);
      osc.start(now + start);
      osc.stop(now + start + 0.45);
    });
  });
  if (navigator.vibrate) navigator.vibrate([400, 200, 400]);
}

function startRinging() {
  ringContext = ringContext || new (window.AudioContext || window.webkitAudioContext)();
  ringContext.resume();
  ringOnce();
  ringTimer = setInterval(ringOnce, 2200);
}

function stopRinging() {
  clearInterval(ringTimer);
  ringTimer = null;
  if (navigator.vibrate) navigator.vibrate(0);
}

// ---------- the call ----------

function showReply(reply) {
  if (!reply) {
    caption.textContent = "Can't reach Didi right now. Please try again.";
    return;
  }
  callLang = reply.lang;
  callStage = reply.stage;
  typedAmount = "";
  caption.textContent = reply.lines.join("\n\n");
  if (wantsAmount()) caption.textContent += "\n\n⌨️ Type the amount, then press #";
  const done = reply.stage === "lesson" || reply.stage === "quiz" ? reply.step + 1 : 0;
  progressBar.style.width = (100 * done / reply.total_steps) + "%";

  if (reply.stage === "lang") {
    // the welcome mixes three languages, so each part gets its own voice
    const [hi, te, en] = splitWelcome(reply.lines[0]);
    speak([{ text: hi, lang: "hi" }, { text: te, lang: "te" }, { text: en, lang: "en" }]);
  } else {
    // in "ask Didi anything" mode, start listening as soon as she stops talking
    const listenAfter = reply.stage === "ask" && onCall && canListen();
    speak(reply.lines.map(text => ({ text, lang: reply.lang })), listenAfter ? askByVoice : null);
  }
}

function splitWelcome(text) {
  const teStart = text.search(/[\u0C00-\u0C7F]/);
  const enStart = text.indexOf("For English");
  return [text.slice(0, teStart), text.slice(teStart, enStart), text.slice(enStart)];
}

function resetPhone(message) {
  onCall = false;
  stopSpeaking();
  stopRinging();
  incoming.hidden = true;
  statusEl.textContent = message;
  callBtn.textContent = "📞 Missed call";
  callBtn.disabled = false;
  endBtn.disabled = true;
  micBtn.disabled = true;
}

callBtn.onclick = () => {
  if (onCall) return;
  callBtn.disabled = true;
  statusEl.textContent = "Missed call sent. Hang up and wait…";
  caption.textContent = "";
  progressBar.style.width = "0";
  setTimeout(() => {
    statusEl.textContent = "📲 Didi is calling you back…";
    incoming.hidden = false;
    startRinging();
  }, 1800);
};

document.getElementById("acceptBtn").onclick = async () => {
  stopRinging();
  incoming.hidden = true;
  onCall = true;
  endBtn.disabled = false;
  micBtn.disabled = !canListen();
  statusEl.textContent = "🟢 On call with Didi";
  showReply(await api("/api/start", { channel: "phone" }));
};

document.getElementById("declineBtn").onclick = () => resetPhone("Call declined. Give a missed call again anytime.");
endBtn.onclick = () => resetPhone("Call ended. Call again to continue where you stopped.");

function wantsAmount() {
  return callStage === "business_cost" || callStage === "business_price";
}

async function sendKey(text) {
  stopSpeaking();
  showReply(await api("/api/turn", { text }));
}

document.querySelectorAll("#keypad button").forEach(key => {
  key.onclick = () => {
    if (!onCall) return;
    const k = key.textContent;
    // the calculator needs whole amounts like 25, so digits build up until #
    if (wantsAmount() && /\d/.test(k)) {
      stopSpeaking();
      typedAmount += k;
      statusEl.textContent = "⌨️ ₹" + typedAmount + "  (press # to send)";
      return;
    }
    if (wantsAmount() && k === "#" && typedAmount) {
      statusEl.textContent = "🟢 On call with Didi";
      sendKey(typedAmount);
      return;
    }
    sendKey(k);
  };
});

// ---------- voice questions during the call ----------

let callListening = false;

function askByVoice() {
  if (callListening || !onCall) return;
  stopSpeaking();
  callListening = true;
  micBtn.classList.add("listening");
  micBtn.textContent = "Listening";
  statusEl.textContent = "🎤 Didi is listening… speak now";
  listenOnce(callLang, {
    onText: async question => {
      caption.textContent = "🗣️ " + question + "\n\n…";
      showReply(await api("/api/turn", { text: question }));
    },
    onError: error => { caption.textContent = "🎤 " + micErrorText(error); },
    onEnd: () => {
      callListening = false;
      micBtn.classList.remove("listening");
      micBtn.textContent = "🎤 Ask";
      if (onCall) statusEl.textContent = "🟢 On call with Didi";
    },
  });
}

micBtn.onclick = askByVoice;

// ---------- real phone call (only when the server is set up for it) ----------

const realCallForm = document.getElementById("realCallForm");
const realCallResult = document.getElementById("realCallResult");

fetch("/api/config")
  .then(r => (r.ok ? r.json() : {}))
  .then(config => { realCallForm.hidden = !config.real_calls; })
  .catch(() => {});

realCallForm.onsubmit = async e => {
  e.preventDefault();
  const button = realCallForm.querySelector("button");
  button.disabled = true;
  const phone = document.getElementById("realCallPhone").value.replace(/[\s-]/g, "");
  const reply = await postJson("/api/call-me", { phone });
  realCallResult.textContent = reply && reply.ok
    ? "📲 Didi is calling your phone now. Pick up!"
    : (reply && reply.error) || "Couldn't place the call. Please try again.";
  realCallResult.hidden = false;
  button.disabled = false;
};
