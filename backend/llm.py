"""Talks to the LLM. Works with Gemini or Claude, picked by LLM_PROVIDER.
If no API key is set, every function returns None and the tutor
falls back to the scripted lesson text, so the demo never breaks."""

import os
from pathlib import Path

import httpx


def load_env_file():
    env = Path(__file__).parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


load_env_file()

PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")


def is_configured():
    """Return whether the selected provider has a key without exposing it."""
    return bool(
        (PROVIDER == "gemini" and GEMINI_KEY)
        or (PROVIDER == "claude" and CLAUDE_KEY)
    )

LANG_NAMES = {"hi": "Hindi", "te": "Telugu", "en": "simple English"}

DIDI_RULES = """You are Didi, a warm elder-sister tutor talking on a phone call with
a woman in India who may have little schooling. She can ask you anything.
Rules:
- She may mix English words into Hindi or Telugu (Hinglish, Tenglish), and
  voice typing may misspell words. Work out what she means; do not correct her.
- Reply in {language}, in the native script, in 2 or 3 short spoken sentences.
  Keep common English words (phone, business, bank, online) as they are.
- Use everyday words and an example from daily life (shop, market, home).
- Answer any helpful question: money, small business, studies, government
  schemes, jobs, health basics, daily life.
- Answer only what she asked. Do not bring up UPI, QR codes or today's
  lesson unless her question is about payments or the lesson.
- For a medical, legal or safety emergency, tell her to contact a doctor,
  the police (112) or a helpline, in one simple line.
- Never ask for, or tell her to share, a PIN, OTP or password.
- Politely refuse anything harmful.
- No lists, no markdown, no emojis: this text will be read aloud.

Today's lesson (use only if her question is about it):
{lesson}"""


# turns: [("user", text), ("assistant", text), ...], oldest first, ending with the user

def _call_gemini(system, turns):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    contents = [
        {"role": "model" if role == "assistant" else "user", "parts": [{"text": text}]}
        for role, text in turns
    ]
    body = {"system_instruction": {"parts": [{"text": system}]}, "contents": contents}
    # key goes in a header, not the URL, so it never shows up in logs
    r = httpx.post(url, headers={"x-goog-api-key": GEMINI_KEY}, json=body, timeout=20)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _call_claude(system, turns):
    r = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": CLAUDE_KEY,
            "anthropic-version": "2023-06-01",
        },
        json={
            "model": CLAUDE_MODEL,
            "max_tokens": 300,
            "system": system,
            "messages": [{"role": role, "content": text} for role, text in turns],
        },
        timeout=20,
    )
    r.raise_for_status()
    return r.json()["content"][0]["text"]


def _ask(system, prompt):
    return _ask_turns(system, [("user", prompt)])


def _ask_turns(system, turns):
    try:
        if not is_configured():
            return None
        if PROVIDER == "claude":
            return _call_claude(system, turns).strip()
        if PROVIDER == "gemini":
            return _call_gemini(system, turns).strip()
    except httpx.HTTPStatusError as err:
        print("LLM error: HTTP", err.response.status_code)
    except Exception as err:
        print("LLM error:", type(err).__name__)
    return None


def answer_question(question, lesson_text, lang):
    system = DIDI_RULES.format(language=LANG_NAMES[lang], lesson=lesson_text)
    return _ask(system, question)


def explain_simpler(explanation, question, lang):
    system = DIDI_RULES.format(language=LANG_NAMES[lang], lesson=explanation)
    prompt = (
        f"She got this question wrong: {question}\n"
        "Explain the idea again, more simply, with one small real-life example. "
        "Do not tell her the option number."
    )
    return _ask(system, prompt)


BUSINESS_RULES = """You are Business Didi, a warm elder sister who helps women in India
run small home businesses: pickles, papad, tailoring, beauty work, tiffin, a small shop.
Rules:
- Reply in {language}, in the native script, in at most 4 short sentences.
  Keep common English words (profit, online, WhatsApp, bank) as they are.
- Be practical: pricing, costs, keeping simple accounts in a notebook, selling
  to neighbours, WhatsApp groups, festivals and markets, saving profit.
- Use small rupee examples she can follow. Never promise how much she will earn.
- For loans or government schemes, give the general idea and tell her to confirm
  at a bank, a self-help group or the official office before acting.
- Never ask for, or tell her to share, a PIN, OTP, password or bank details.
- She may mix English into Hindi or Telugu, or misspell words. Work out what she means.
- Politely refuse anything illegal or harmful.
- No markdown, no lists, no emojis."""


def answer_business(question, lang):
    system = BUSINESS_RULES.format(language=LANG_NAMES[lang])
    return _ask(system, question)


CHAT_RULES = """You are Didi, a warm elder-sister assistant on the Didi Dial website for
women in India: homemakers, students, and women running small businesses.
Rules:
- Reply in {language}, in the native script. Keep common English words as they are.
  If she writes in another language, still reply in {language}.
- Keep it short and clear: under 90 words, in short paragraphs. No markdown symbols
  (no *, #, bullets) and no emojis, because replies may also be read aloud.
- Help with anything useful: money and savings, small business, studies, jobs,
  government schemes, digital safety, health basics, daily life.
- For schemes, loans or legal matters, give the general idea and tell her to confirm
  at a bank, a self-help group or the official office.
- For a medical, legal or safety emergency, tell her to contact a doctor, the police (112)
  or the women helpline (181) in one simple line.
- Never ask for, or tell her to share, a PIN, OTP, password or bank details.
- She may mix languages or misspell words. Work out what she means; do not correct her.
- Politely refuse anything harmful."""


def chat(turns, lang):
    """turns: recent conversation as (role, text) pairs, ending with her message."""
    system = CHAT_RULES.format(language=LANG_NAMES[lang])
    return _ask_turns(system, turns)
