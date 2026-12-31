# Didi Dial: Project Status

Last updated: 30 Dec 2026 (branch `codex/business-call-prompts`)
Deadline: submission window 1-3 Jan 2027 (target: 2 Jan)

## Architecture

```
Phone (Exotel) ─> GET /voice/exotel ─> Twilio callback ─> POST /voice/twilio ─┐
Website (browser) ─> /api/start, /api/turn ───────────────────────────────────┤
                                                                             └─> tutor.py ─> llm.py
                                                                                   └─> store.py
Admin page ─> /api/stats (password protected)
Website speech ─> /api/tts (gTTS, cached mp3)
```

- `backend/app.py`: routes, Twilio webhook, admin password, speech endpoint
- `backend/telephony.py`: Exotel webhook, allowlisted Twilio callback, cooldown, live call test endpoint
- `backend/tutor.py`: language pick, menu, lesson, quiz, re-explain, resume
- `backend/llm.py`: free questions and simpler explanations (falls back to script with no key)
- `backend/store.py`: learner state and event log
- `backend/business.py`: website Business helper (price calculator + Business Didi questions)
- `backend/lessons/*.json`: lesson content in Hindi, Telugu, English
- `frontend/`: landing page, phone simulator, text mode, admin dashboard
- `tests/test_flow.py`: run with `python tests/test_flow.py`

## Done

- Call flow: language pick, menu, lesson parts, keypad quiz, simpler re-explain, answer reveal, recap
- Resume an unfinished lesson on the next call
- Website phone simulator + quiet text mode, sharing progress
- Admin dashboard with live stats
- Twilio lesson webhook for a real phone line (TwiML tested with fake requests; no live call yet)
- Safety fixes (claude/hardening): admin password, masked phone numbers, input checks,
  Twilio signature check, hang up after 3 silences, Gemini key kept out of URLs and logs,
  speech endpoint limits, thread-safe database, test script
- Lesson catalog (claude/lessons): "pick a lesson" menu, progress and resume per lesson,
  completed lessons saved; lesson 2 "Pricing your product" in Hindi, Telugu, English
- Website Business helper (claude/business-didi): price calculator (works with no AI key)
  and "Ask Business Didi" (LLM with a small-business prompt), in Hindi, Telugu, English
- Press-4 phone business calculator: asks cost and selling price, then reports
  per-item profit or loss in Hindi, Telugu, and English
- Exotel Passthru webhook and website `Call me` endpoint request the same
  allowlisted Twilio callback; a two-minute per-number cooldown is stored in SQLite
- Exotel Passthru requires the configured `EXOTEL_PASSTHRU_KEY`; business call prompts
  explain typing amounts and pressing hash in Hindi, Telugu, and English
- Website text mode: lesson suggestions plus offline answers for common UPI safety questions
- Website text controls follow the selected Hindi, Telugu, or English language; phone labels and speech-recognition guidance do too
- Phone simulator falls back to browser speech when server audio cannot play and shows a readable message if no browser voice is available
- Lesson 3 "Saving money safely" (claude/lesson-3): daily saving, bank/post office account,
  prize and loan-app scams, in Hindi, Telugu, English
- Deployment setup (claude/deploy): render.yaml blueprint, version ranges in requirements.txt

## In progress

- Final checks and owner review on `codex/business-call-prompts`

## Pending

- Native-speaker check of lessons 2 and 3
- Real-call test on Twilio (requires callback settings and a verified trial recipient; voices and Hindi/Telugu speech recognition)
- Test Exotel Passthru to confirm `CallFrom` format and trial PIN/KYC restrictions
- Live Twilio and Exotel calls still require provider settings and an approved test phone
- Deploy on Render (render.yaml ready; needs the team lead's Render account)
- Submission: PPT, architecture diagram, 3-5 min demo video, README

## Known issues

- Twilio voice names (`Google.*-IN-Standard-A`) not yet confirmed on a real call
- Twilio cannot use a +91 caller ID for outbound India calls; use a permitted non-Indian caller ID
- Exotel trial calls from unverified callers may require a trial PIN; live public access may need KYC
- Website speech uses gTTS (unofficial Google endpoint); can fail or rate-limit
- Browser speech fallback depends on the voices installed in the learner's browser/device, especially for Telugu
- Phone numbers are stored in plain text in the local SQLite file
- Without ADMIN_PASSWORD the dashboard is open (a warning is printed at startup)

## Decisions

- Turn-based voice (Twilio Gather), not real-time streaming: simpler and reliable before the deadline
- Website phone simulator is the main demo; a real Twilio call is recorded as proof
- Each agent works on its own branch (`claude/*`, `codex/*`); only the team lead merges into main
- Secrets live only in a private `.env`, never in the repo

## Website v2 (claude/website-v2, 30 Dec)

- New layout: Home, Call, Chat, Voice, Business; bottom navigation on phones; installable as an app (manifest + service worker)
- Call demo: missed call -> incoming-call screen with ringtone, Accept/Decline; "Get a real call" box (shown when `/api/config` says real calls are set up); business amounts typed on the keypad and sent with #
- Chat with Didi: free questions with conversation memory (`/api/chat`), or lessons in text; mic input and read-aloud
- Voice assistant: hands-free listen -> answer aloud -> listen again
- Business: price calculator + Business Didi chat
- Admin: KPIs, per-lesson starts/completions, languages, channels, learners list (masked), recent activity, website announcement editor
- Real calls: Twilio `<Gather>` takes multi-digit amounts with # in the calculator steps

## Language and lessons fixes (claude/ui-language, 30 Dec)

- One site language switch (Hindi / Telugu / English) drives every label, button and instruction; picking a language on the call or in lessons switches the site too; links can use `?lang=hi|te|en`
- Lessons are offered as buttons (home page chips, chat menu) and open the chosen lesson directly; the resume question names the unfinished lesson and "2" shows the lesson list instead of restarting it
- Previous behavior: without an AI key, chat and voice offered a "Go to Lessons" button after a question. This was removed in the Ask Didi behavior update below.

## Ask Didi behavior and AI readiness (codex/ask-didi-no-upi)

- Ask mode accepts the learner's own question and no longer injects lesson or UPI suggestions when an AI answer is unavailable.
- The backend reports `ai_answers` in `GET /api/config`; this is a readiness boolean only and never exposes credentials.
- Scripted lesson flows work without an AI provider key. Open-ended Ask Didi, Voice and Business Didi answers require a server-side Gemini or Claude API key.
- Verified: all 24 `tests/test_flow.py` checks pass in an isolated no-key run that blocks `.env` access.
- Pending: verify a real open-ended answer after the project owner configures a valid provider key privately.

## More lessons, progress and new look (31 Dec)

- claude/more-lessons: lesson 4 "Keeping simple accounts" and lesson 5 "Selling on WhatsApp" (hi/te/en)
- claude/progress-look: `/api/progress`; home page progress card with badges and a "next lesson" suggestion;
  certificate with the learner's name after each finished lesson (call demo and chat), printable;
  Didi illustration on the home page and the incoming-call screen; lesson chips for all 5 lessons

