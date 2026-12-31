import base64
import hashlib
import hmac
import os
import secrets
import threading
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Literal
from xml.sax.saxutils import escape

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from gtts import gTTS
from pydantic import BaseModel, Field

import business
import llm
from store import Store
from tutor import LESSON_KEYS, LESSONS, PHRASES, WELCOME_PARTS, Tutor, fixed_lines  # tutor imports llm, which loads .env
from telephony import router as telephony_router

FRONTEND = Path(__file__).parent.parent / "frontend"
AUDIO_DIR = Path(__file__).parent / "audio_cache"
AUDIO_DIR.mkdir(exist_ok=True)

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")

MAX_SILENCES = 3        # hang up after this many turns with no answer
MAX_AUDIO_FILES = 1000  # cap on the speech cache


@asynccontextmanager
async def lifespan(app):
    if not ADMIN_PASSWORD:
        print("WARNING: ADMIN_PASSWORD is not set, so the admin dashboard is open to everyone.")
    threading.Thread(target=prepare_lesson_audio, daemon=True).start()
    yield


app = FastAPI(title="Didi Dial", lifespan=lifespan)
app.include_router(business.router)
app.include_router(telephony_router)
store = Store()
tutor = Tutor(store)
business.store = store

# Letters, digits, - and _ only. This also stops the website from
# pretending to be a phone caller, whose ids look like "phone:+91...".
USER_ID = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$")


class StartIn(BaseModel):
    user_id: str = USER_ID
    channel: Literal["web", "phone"] = "web"


class TurnIn(BaseModel):
    user_id: str = USER_ID
    text: str = Field(default="", max_length=500)


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=800)


class ChatIn(BaseModel):
    user_id: str = USER_ID
    lang: Literal["hi", "te", "en"] = "en"
    messages: list[ChatTurn] = Field(min_length=1, max_length=12)


CHAT_NO_AI = {
    "hi": "अभी खुले सवालों के जवाब नहीं मिल पा रहे हैं। सर्वर पर AI जवाब सेट नहीं हैं।",
    "te": "ఇప్పుడు మీ ప్రశ్నలకు సమాధానం ఇవ్వలేకపోతున్నాను. సర్వర్‌లో AI సమాధానాలు సెటప్ కాలేదు.",
    "en": "I can't answer open questions right now. AI answers aren't set up on the server.",
}
CHAT_AI_UNAVAILABLE = {
    "hi": "दीदी अभी जवाब नहीं दे पा रही हैं। थोड़ी देर बाद फिर कोशिश कीजिए।",
    "te": "దీదీ ఇప్పుడు సమాధానం ఇవ్వలేకపోతున్నారు. కాసేపటి తర్వాత మళ్ళీ ప్రయత్నించండి.",
    "en": "Didi couldn't answer right now. Please try again shortly.",
}


def clean_turns(messages):
    """Start with the learner, merge repeated roles, end with the learner."""
    turns = []
    for m in messages:
        if not turns and m.role == "assistant":
            continue
        if turns and turns[-1][0] == m.role:
            turns[-1] = (m.role, turns[-1][1] + "\n" + m.text)
        else:
            turns.append((m.role, m.text))
    return turns if turns and turns[-1][0] == "user" else []


@app.post("/api/chat")
def chat(body: ChatIn):
    turns = clean_turns(body.messages)
    if not turns:
        raise HTTPException(422, "The last message must be from the learner")
    store.log(body.user_id, "web", "chat", body.lang)
    reply = llm.chat(turns, body.lang)
    fallback = CHAT_NO_AI if not llm.is_configured() else CHAT_AI_UNAVAILABLE
    return {
        "reply": reply or fallback[body.lang],
        "ai": reply is not None,
        "ai_configured": llm.is_configured(),
    }


@app.get("/api/progress")
def progress(user_id: str = Query(pattern=r"^[A-Za-z0-9_-]{1,40}$"), lang: Literal["hi", "te", "en"] = "en"):
    """Which lessons this learner has finished, for the badges on the website."""
    state = store.get_state(user_id) or {}
    done = state.get("done", [])
    lessons = []
    for key, lid in LESSON_KEYS.items():
        current = state.get("unfinished") and state.get("lesson") == lid
        lessons.append({
            "key": key,
            "id": lid,
            "title": LESSONS[lid]["title"][lang],
            "done": lid in done,
            "in_progress": bool(current),
        })
    return {"lessons": lessons, "done": len(done), "total": len(lessons)}


@app.get("/api/announcement")
def announcement():
    return {"text": store.get_setting("announcement")}


@app.post("/api/start")
def start(body: StartIn):
    return tutor.start(body.user_id, body.channel)


@app.post("/api/turn")
def turn(body: TurnIn):
    return tutor.handle(body.user_id, body.text)


# ---------- admin ----------

basic_auth = HTTPBasic(auto_error=False)


def check_admin(creds: HTTPBasicCredentials | None = Depends(basic_auth)):
    if not ADMIN_PASSWORD:
        return
    ok = creds and secrets.compare_digest(creds.password.encode(), ADMIN_PASSWORD.encode())
    if not ok:
        raise HTTPException(401, "Admin password needed", {"WWW-Authenticate": "Basic"})


@app.get("/api/stats", dependencies=[Depends(check_admin)])
def stats():
    data = store.stats()
    data["lesson_titles"] = {lid: lesson["title"]["en"] for lid, lesson in LESSONS.items()}
    return data


@app.get("/api/admin/learners", dependencies=[Depends(check_admin)])
def learners():
    return store.learners()


class AnnouncementIn(BaseModel):
    text: str = Field(default="", max_length=300)


@app.post("/api/admin/announcement", dependencies=[Depends(check_admin)])
def set_announcement(body: AnnouncementIn):
    store.set_setting("announcement", body.text.strip())
    return {"text": body.text.strip()}


# ---------- speech for the website ----------
# Browsers often have no Telugu voice, so the server makes the audio.
# Each sentence is made once and saved, so later plays are instant.

def trim_audio_cache():
    files = sorted(AUDIO_DIR.glob("*.mp3"), key=lambda f: f.stat().st_mtime)
    for f in files[:-MAX_AUDIO_FILES]:
        f.unlink(missing_ok=True)


def make_speech(text, lang):
    name = hashlib.sha1(f"{lang}:{text}".encode()).hexdigest() + ".mp3"
    path = AUDIO_DIR / name
    if not path.exists():
        audio = BytesIO()
        gTTS(text=text, lang=lang, tld="co.in").write_to_fp(audio)
        path.write_bytes(audio.getvalue())
        trim_audio_cache()
    return path.read_bytes()


def prepare_lesson_audio():
    for text, lang in fixed_lines():
        try:
            make_speech(text, lang)
        except Exception as err:
            print("Could not make audio:", type(err).__name__)
            return


@app.get("/api/tts")
def tts(text: str = Query(max_length=800), lang: Literal["hi", "te", "en"] = "hi"):
    try:
        audio = make_speech(text, lang)
    except Exception as err:
        print("TTS error:", type(err).__name__)
        raise HTTPException(503, "Speech is not available right now")
    return Response(content=audio, media_type="audio/mpeg")


# ---------- real phone line (Twilio) ----------
# Point your Twilio number's "A call comes in" webhook to POST /voice/twilio.

VOICES = {
    "hi": ("hi-IN", "Google.hi-IN-Standard-A"),
    "te": ("te-IN", "Google.te-IN-Standard-A"),
    "en": ("en-IN", "Google.en-IN-Standard-A"),
}


def from_twilio(request, form):
    """Check Twilio's signature so nobody else can fake calls.
    Skipped when TWILIO_AUTH_TOKEN is not set (local testing)."""
    if not TWILIO_AUTH_TOKEN:
        return True
    url = str(request.url)
    if PUBLIC_BASE_URL:  # behind ngrok or a host, Twilio signs the public URL
        url = PUBLIC_BASE_URL + request.url.path
        if request.url.query:
            url += "?" + request.url.query
    data = url + "".join(key + form[key] for key in sorted(form.keys()))
    digest = hmac.new(TWILIO_AUTH_TOKEN.encode(), data.encode(), hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode()
    return hmac.compare_digest(expected, request.headers.get("X-Twilio-Signature", ""))


def say(lang, line):
    code, voice = VOICES[lang]
    return f'<Say language="{code}" voice="{voice}">{escape(line)}</Say>'


@app.post("/voice/twilio")
async def twilio_voice(request: Request):
    form = await request.form()
    if not from_twilio(request, form):
        raise HTTPException(403, "Not from Twilio")

    caller = "phone:" + form.get("From", "unknown")
    digits = form.get("Digits")
    speech = form.get("SpeechResult")
    silences = int(request.query_params.get("silent", "0") or 0)

    if digits or speech:
        reply = tutor.handle(caller, digits or speech)
    elif silences >= MAX_SILENCES:
        state = store.get_state(caller) or {}
        lang = state.get("lang") or "hi"
        return Response(
            content=f"<Response>{say(lang, PHRASES[lang]['bye'])}<Hangup/></Response>",
            media_type="application/xml",
        )
    elif silences:
        reply = tutor.handle(caller, "")
    else:
        reply = tutor.start(caller, "phone")

    if reply["stage"] == "lang":
        spoken = list(WELCOME_PARTS.items())
    else:
        spoken = [(reply["lang"], line) for line in reply["lines"]]

    says = "".join(say(lang, line) for lang, line in spoken)
    lang_code = VOICES[reply["lang"]][0]
    if reply["stage"] in ("business_cost", "business_price"):
        keys = 'finishOnKey="#" timeout="10"'   # amounts like 25: digits until # (or a pause)
    else:
        keys = 'numDigits="1" timeout="8"'
    twiml = (
        "<Response>"
        f'<Gather input="dtmf speech" {keys} '
        f'language="{lang_code}" action="/voice/twilio">{says}</Gather>'
        f'<Redirect method="POST">/voice/twilio?silent={silences + 1}</Redirect>'
        "</Response>"
    )
    return Response(content=twiml, media_type="application/xml")


# ---------- website ----------

@app.get("/")
def home():
    return FileResponse(FRONTEND / "index.html")


# the service worker and app manifest must sit at the site root to cover every page
@app.get("/sw.js")
def service_worker():
    return FileResponse(FRONTEND / "sw.js", media_type="text/javascript")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(FRONTEND / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/admin", dependencies=[Depends(check_admin)])
def admin():
    return FileResponse(FRONTEND / "admin.html")


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
