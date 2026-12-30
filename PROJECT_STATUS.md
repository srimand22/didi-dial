# Didi Dial: Project Status

Last updated: 30 Dec 2026 (branch `claude/deploy`)
Deadline: submission window 1-3 Jan 2027 (target: 2 Jan)

## Architecture

```
Phone (Twilio) ──> POST /voice/twilio ─┐
                                       ├─> tutor.py (one call flow) ─> llm.py (Gemini / Claude)
Website (browser) ─> /api/start, /api/turn ┘          │
                                                       └─> store.py (SQLite: progress + events)
Admin page ─> /api/stats (password protected)
Website speech ─> /api/tts (gTTS, cached mp3)
```

- `backend/app.py`: routes, Twilio webhook, admin password, speech endpoint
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
- Twilio webhook for a real phone line (not yet tested on a real call)
- Safety fixes (claude/hardening): admin password, masked phone numbers, input checks,
  Twilio signature check, hang up after 3 silences, Gemini key kept out of URLs and logs,
  speech endpoint limits, thread-safe database, test script
- Lesson catalog (claude/lessons): "pick a lesson" menu, progress and resume per lesson,
  completed lessons saved; lesson 2 "Pricing your product" in Hindi, Telugu, English
- Website Business helper (claude/business-didi): price calculator (works with no AI key)
  and "Ask Business Didi" (LLM with a small-business prompt), in Hindi, Telugu, English
- Lesson 3 "Saving money safely" (claude/lesson-3): daily saving, bank/post office account,
  prize and loan-app scams, in Hindi, Telugu, English
- Deployment setup (claude/deploy): render.yaml blueprint, version ranges in requirements.txt

## In progress

- `codex/missed-call`: missed call -> automatic callback (Twilio)

## Pending

- Native-speaker check of lessons 2 and 3
- Press-4 profit calculator on the call (codex/business-calc)
- Real-call test on Twilio (voices, Hindi/Telugu speech recognition)
- Deploy on Render (render.yaml ready; needs the team lead's Render account)
- Submission: PPT, architecture diagram, 3-5 min demo video, README

## Known issues

- Twilio voice names (`Google.*-IN-Standard-A`) not yet confirmed on a real call
- Website speech uses gTTS (unofficial Google endpoint); can fail or rate-limit
- Phone numbers are stored in plain text in the local SQLite file
- Without ADMIN_PASSWORD the dashboard is open (a warning is printed at startup)

## Decisions

- Turn-based voice (Twilio Gather), not real-time streaming: simpler and reliable before the deadline
- Website phone simulator is the main demo; a real Twilio call is recorded as proof
- Each agent works on its own branch (`claude/*`, `codex/*`); only the team lead merges into main
- Secrets live only in a private `.env`, never in the repo
