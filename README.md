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

The scripted lessons, quizzes, re-explain and resume work with **no AI API key**.
Open-ended questions in Ask Didi, Voice and Business Didi need a provider key on
the backend. Configure one in the server environment:

```powershell
$env:LLM_PROVIDER = "gemini"
$env:GEMINI_API_KEY = "paste-your-private-key-here"
cd backend
uvicorn app:app --reload
```

For Claude, set `LLM_PROVIDER` to `claude` and set `ANTHROPIC_API_KEY` instead.
Set these in the terminal that starts the backend, or in your private local
environment file. Restart the backend after changing them.

The key is a private credential issued by Google Gemini or Anthropic Claude.
It belongs only in the backend's environment, never in browser code or chat.
`GET /api/config` reports whether AI answers are configured as
`{"ai_answers": true|false}`; it never returns the key. `real_calls` in the
same response is a separate Twilio readiness flag.

Use Chrome for the demo: it has Hindi voices and voice input for the 🎤 Ask button.

### The website

- **Call:** phone-call demo with an incoming-call screen and ringtone, plus "Get a real call" when Twilio is set up
- **Chat:** ask Didi anything (remembers the conversation), or take lessons in text; mic and read-aloud
- **Voice:** hands-free voice assistant (Chrome or Edge)
- **Business:** price calculator and Business Didi
- **Install:** on a phone, use "Add to Home screen" (or the Install button) to open it like an app
- **Admin** (`/admin`): stats, learners, recent activity, and the announcement banner

### Business helper (website)

The **Business helper** tab has a price calculator (total cost, pieces, profit % →
selling price, works without an AI key) and **Ask Business Didi** for questions on
pricing, accounts and selling, answered by the LLM in Hindi, Telugu or English.

### Settings and safety

Copy `.env.example` to `.env` (never commit it). Before putting the app online,
set `ADMIN_PASSWORD`: the dashboard then asks for it (any username). For a real
phone callback also set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_NUMBER`,
`ALLOWED_NUMBERS` and `PUBLIC_BASE_URL`. To accept Exotel Passthru events, also set
`EXOTEL_PASSTHRU_KEY` to a private random value. `ALLOWED_NUMBERS` is a comma-separated
list of Indian test phones in `+91XXXXXXXXXX` format. Only these phones can
receive callbacks.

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
  app.py        API routes + Twilio lesson webhook + serves the website
  telephony.py  Exotel missed-call trigger + allowlisted Twilio callback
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

## Real phone callback (Exotel + Twilio)

This uses two separate calls. Exotel receives the missed call and sends the
caller number to `/voice/exotel`, then its flow hangs up. The server asks Twilio
to place a new outbound callback; Twilio runs the tutor at `/voice/twilio`.
There is no transfer or bridge between Exotel and Twilio.

1. In Exotel, create a call flow with **Greeting → Passthru → Hangup**. Set the
   Passthru URL to `https://<public-host>/voice/exotel?key=<EXOTEL_PASSTHRU_KEY>`
   and its method to GET. Keep the key private; the endpoint rejects calls when
   the configured key is missing or does not match. Since it is in a URL, keep
   Exotel settings and request logs private and do not share screenshots containing it.
   Pass Exotel's `CallFrom` value to that endpoint. Route both Passthru results
   (200 and 302) to Hangup. Assign the flow to your ExoPhone.
2. Set `PUBLIC_BASE_URL` to the exact public HTTPS URL for this server. For a
   local test, expose port 8000 with `ngrok http 8000` and use that HTTPS URL.
3. Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_NUMBER` in the
   app environment. Twilio does not allow a +91 outbound caller ID, so use a
   Twilio caller ID allowed for calls to India. Outbound calls have per-minute
   charges. A trial account can call only verified destination numbers.
4. Put only approved test numbers in `ALLOWED_NUMBERS`, separated by commas.
   The number entered in the website's **Call me** test must be on this list;
   for a Twilio trial, it must also be verified in Twilio.
5. After the website's **Get a real call** box is available, use it to test
   the Twilio callback directly. To test the full two-call flow, call the
   ExoPhone and check that Twilio calls the same allowed test phone. The
   callback has a two-minute cooldown.

The backend callback API used by the website is `GET /api/config`, which returns
`{"real_calls": true}` only when Twilio callback settings and the allow-list
are ready, and `POST /api/call-me` with `{"phone": "+91XXXXXXXXXX"}`. The call
endpoint returns `{"ok": true}` when Twilio accepts the request; errors return
`{"ok": false, "error": "…"}`. Keep this endpoint allow-listed because it
starts a billable phone call.

Exotel trial callers outside the verified account may be asked for the trial
PIN. An Exotel trial does not automatically allow calls from every number in
India; check the account's KYC and production limits with Exotel.

In Ask Didi, the learner can ask a question directly. Didi does not redirect an
unanswered question into a UPI lesson or suggest a lesson. If no AI provider is
configured, the site says that open-ended answers are unavailable; scripted
lessons remain available if the learner chooses Lessons.

Keep Twilio values private and never commit real values. Trial limits and
number availability can vary by country and account.

## Add a new lesson

1. Copy `backend/lessons/pricing.json` to a new file, e.g. `savings.json`, and keep
   the same shape (`teach` and `quiz` steps, text in `hi`, `te`, `en`, quiz options `1`/`2`).
2. Add its id to `LESSON_ORDER` at the top of `backend/tutor.py`.
3. Run `python tests/test_flow.py`. A native speaker should check the Hindi and Telugu.

Current lessons: 1. Safe UPI payments, 2. Pricing your product, 3. Saving money safely,
4. Keeping simple accounts, 5. Selling on WhatsApp.

## Team split (suggested)

| Who | Task |
|---|---|
| Lead | Run the demo, record the demo video, final pitch |
| Teammate 1 | Check and polish Hindi + Telugu lesson text, write lesson 2 |
| Teammate 2 | Get a Gemini key, test free questions, tune the Didi prompt in `llm.py` |
| Teammate 3 | Deploy (Render / Railway free tier), try the Twilio call |
