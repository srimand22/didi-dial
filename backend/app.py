import hashlib
import threading
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from gtts import gTTS
from pydantic import BaseModel

from store import Store
from tutor import WELCOME_PARTS, Tutor, fixed_lines

FRONTEND = Path(__file__).parent.parent / "frontend"
AUDIO_DIR = Path(__file__).parent / "audio_cache"
AUDIO_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Didi Dial")
store = Store()
tutor = Tutor(store)


class StartIn(BaseModel):
    user_id: str
    channel: str = "web"


class TurnIn(BaseModel):
    user_id: str
    text: str


@app.post("/api/start")
def start(body: StartIn):
    return tutor.start(body.user_id, body.channel)


@app.post("/api/turn")
def turn(body: TurnIn):
    return tutor.handle(body.user_id, body.text)


@app.get("/api/stats")
def stats():
    return store.stats()


# ---------- speech for the website ----------
# Browsers often have no Telugu voice, so the server makes the audio.
# Each sentence is made once and saved, so later plays are instant.

def make_speech(text, lang):
    name = hashlib.sha1(f"{lang}:{text}".encode()).hexdigest() + ".mp3"
    path = AUDIO_DIR / name
    if not path.exists():
        audio = BytesIO()
        gTTS(text=text[:800], lang=lang, tld="co.in").write_to_fp(audio)
        path.write_bytes(audio.getvalue())
    return path.read_bytes()


def prepare_lesson_audio():
    for text, lang in fixed_lines():
        try:
            make_speech(text, lang)
        except Exception as err:
            print("Could not make audio:", err)
            return


@app.on_event("startup")
def start_audio_prep():
    threading.Thread(target=prepare_lesson_audio, daemon=True).start()


@app.get("/api/tts")
def tts(text: str, lang: str = "hi"):
    if lang not in ("hi", "te", "en"):
        lang = "hi"
    return Response(content=make_speech(text, lang), media_type="audio/mpeg")


# ---------- real phone line (Twilio) ----------
# Point your Twilio number's "A call comes in" webhook to POST /voice/twilio.

VOICES = {
    "hi": ("hi-IN", "Google.hi-IN-Standard-A"),
    "te": ("te-IN", "Google.te-IN-Standard-A"),
    "en": ("en-IN", "Google.en-IN-Standard-A"),
}


@app.post("/voice/twilio")
async def twilio_voice(request: Request):
    form = await request.form()
    caller = "phone:" + form.get("From", "unknown")
    digits = form.get("Digits")
    speech = form.get("SpeechResult")

    silent = request.query_params.get("silent") == "1"

    if digits or speech or silent:
        reply = tutor.handle(caller, digits or speech or "")
    else:
        reply = tutor.start(caller, "phone")

    if reply["stage"] == "lang":
        spoken = list(WELCOME_PARTS.items())
    else:
        spoken = [(reply["lang"], line) for line in reply["lines"]]

    says = "".join(
        f'<Say language="{VOICES[lang][0]}" voice="{VOICES[lang][1]}">{escape(line)}</Say>'
        for lang, line in spoken
    )
    lang_code = VOICES[reply["lang"]][0]
    twiml = (
        "<Response>"
        f'<Gather input="dtmf speech" numDigits="1" timeout="8" '
        f'language="{lang_code}" action="/voice/twilio">{says}</Gather>'
        '<Redirect method="POST">/voice/twilio?silent=1</Redirect>'
        "</Response>"
    )
    return Response(content=twiml, media_type="application/xml")


# ---------- website ----------

@app.get("/")
def home():
    return FileResponse(FRONTEND / "index.html")


@app.get("/admin")
def admin():
    return FileResponse(FRONTEND / "admin.html")


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")
