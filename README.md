# Didi Dial: Learn and Earn

A voice-first AI tutor for women. She can learn over a normal phone call
(missed call → Didi calls back) or in a quiet text mode on the website.
Team Setu · GHCI 27 Hackathon (Accessible Learning).

## Run it (5 minutes)

```bash
pip install -r requirements.txt
cd backend
uvicorn app:app --reload
```

Open:
- http://localhost:8000 : website, phone-call demo and text mode
- http://localhost:8000/admin : live admin dashboard

The demo works with **no API key**: lessons, quizzes, re-explain and resume
are all scripted. Add a key to make Didi answer free questions:

```bash
export LLM_PROVIDER=gemini        # or: claude
export GEMINI_API_KEY=your-key    # or: ANTHROPIC_API_KEY=your-key
```

Use Chrome for the demo: it has Hindi voices and voice input for the 🎤 Ask button.

### Business helper (website)

The **Business helper** tab has a price calculator (total cost, pieces, profit % →
selling price, works without an AI key) and **Ask Business Didi** for questions on
pricing, accounts and selling, answered by the LLM in Hindi, Telugu or English.

### Settings and safety

Copy `.env.example` to `.env` (never commit it). Before putting the app online,
set `ADMIN_PASSWORD`: the dashboard then asks for it (any username). For a real
phone line also set `TWILIO_AUTH_TOKEN` and `PUBLIC_BASE_URL`, so only genuine
Twilio requests are accepted.

### Put it online (Render, free)

1. Sign in at render.com with GitHub, then **New → Blueprint** and pick this repo.
   `render.yaml` sets everything up.
2. When asked, type in `GEMINI_API_KEY` and `ADMIN_PASSWORD` (leave the Twilio ones empty
   unless you use a real phone line). They stay in Render, never in the repo.
3. Open the `https://didi-dial-….onrender.com` link Render gives you.

The free plan sleeps after a while, so the first visit can take about a minute, and
learner progress resets when it restarts. For a real Twilio call, run locally with ngrok
instead (Twilio gives up if the server is asleep).

### Tests

```bash
python tests/test_flow.py
```
Runs the call flow and the safety checks on a throwaway database. No keys or internet needed.

## How it is built

```
backend/
  app.py        API routes + Twilio phone webhook + serves the website
  tutor.py      the call flow (same for phone and website)
  llm.py        Gemini / Claude: answers questions, re-explains simply
  store.py      SQLite: learner progress (for resume) + events (for admin)
  lessons/      lesson content as JSON, in Hindi, Telugu and English
frontend/
  index.html    landing page, phone simulator, text mode
  app.js        browser speech (TTS + voice input), chat
  admin.html    dashboard
```

**Call flow:** language pick (1 Hindi, 2 Telugu, 3 English) → menu
(1 pick a lesson, 2 ask Didi, 4 business help) → lesson parts (1 next, 2 repeat, or ask a
question) → keypad quiz → wrong once: simpler explanation and try again →
wrong twice: answer revealed → recap. Hang up anytime; the next call asks
"continue or start again".

## Real phone line (Twilio)

1. Get a Twilio number. Run the server and expose it: `ngrok http 8000`
2. Set the number's "A call comes in" webhook to `POST https://<ngrok-url>/voice/twilio`
3. Call the number. The same tutor runs over the call.

Note: a Twilio trial account can only call verified numbers, and Indian
numbers need KYC. For the hackathon, the website phone simulator is the
main demo. Exotel is the India-friendly option for a later version.

## Add a new lesson

1. Copy `backend/lessons/pricing.json` to a new file, e.g. `savings.json`, and keep
   the same shape (`teach` and `quiz` steps, text in `hi`, `te`, `en`, quiz options `1`/`2`).
2. Add its id to `LESSON_ORDER` at the top of `backend/tutor.py`.
3. Run `python tests/test_flow.py`. A native speaker should check the Hindi and Telugu.

Current lessons: 1. Safe UPI payments, 2. Pricing your product, 3. Saving money safely.

## Team split (suggested)

| Who | Task |
|---|---|
| Lead | Run the demo, record the demo video, final pitch |
| Teammate 1 | Check and polish Hindi + Telugu lesson text, write lesson 2 |
| Teammate 2 | Get a Gemini key, test free questions, tune the Didi prompt in `llm.py` |
| Teammate 3 | Deploy (Render / Railway free tier), try the Twilio call |
