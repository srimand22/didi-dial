"""Quick checks for the call flow and the safety fixes.
Run from the project folder:  python tests/test_flow.py
Uses a throwaway database, needs no API keys and no internet."""

import base64
import hashlib
import hmac
import os
import sys
import tempfile
from pathlib import Path

os.environ["DIDI_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
for key in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "ADMIN_PASSWORD", "TWILIO_AUTH_TOKEN"):
    os.environ[key] = ""
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

import app as didi  # noqa: E402

client = TestClient(didi.app)  # not used as a context manager, so no audio is downloaded


def start(user, channel="web"):
    return client.post("/api/start", json={"user_id": user, "channel": channel}).json()


def press(user, text):
    return client.post("/api/turn", json={"user_id": user, "text": text}).json()


def test_full_lesson():
    start("t1")
    assert press("t1", "1")["stage"] == "menu"           # Hindi
    assert press("t1", "1")["stage"] == "pick"           # lesson list
    assert press("t1", "1")["stage"] == "lesson"         # lesson 1: UPI
    press("t1", "1")
    reply = press("t1", "1")
    assert reply["stage"] == "quiz"
    reply = press("t1", "1")                             # wrong once: explain again
    assert reply["stage"] == "quiz" and len(reply["lines"]) == 3
    assert press("t1", "2")["stage"] == "lesson"         # right answer moves on
    press("t1", "1")
    assert press("t1", "1")["stage"] == "lesson"         # quiz 2: answer is now 1
    assert press("t1", "1")["stage"] == "menu"           # recap, lesson done


def test_resume():
    start("t2")
    press("t2", "2")                                     # Telugu
    press("t2", "1")
    press("t2", "1")
    press("t2", "1")
    start("t2")                                          # hang up and call again
    assert press("t2", "2")["stage"] == "resume"
    assert press("t2", "1")["step"] == 1


def test_pricing_lesson():
    start("t4")
    press("t4", "3")                                     # English
    reply = press("t4", "1")
    assert reply["stage"] == "pick" and len(reply["choices"]) == 5
    assert "Pricing" in reply["lines"][1]
    assert press("t4", "9")["stage"] == "pick"           # wrong key: list again
    reply = press("t4", "2")                             # lesson 2: pricing
    assert reply["stage"] == "lesson" and "cost" in reply["lines"][0]
    press("t4", "1")
    assert press("t4", "1")["stage"] == "quiz"
    assert press("t4", "1")["stage"] == "lesson"         # 30 rupees is right
    assert press("t4", "1")["stage"] == "quiz"
    assert press("t4", "2")["stage"] == "lesson"         # loss is right
    reply = press("t4", "1")
    assert reply["stage"] == "menu" and "never sell below" in reply["lines"][0]
    assert didi.store.get_state("t4")["done"] == ["pricing"]


def test_savings_lesson():
    start("t7")
    press("t7", "1")
    press("t7", "1")
    reply = press("t7", "3")                             # lesson 3: savings
    assert "10 रुपये" in reply["lines"][0]
    press("t7", "1")
    assert press("t7", "1")["stage"] == "quiz"
    assert press("t7", "1")["stage"] == "lesson"         # bank account is right
    assert press("t7", "1")["stage"] == "quiz"
    assert press("t7", "2")["stage"] == "lesson"         # refuse the fee is right
    assert press("t7", "1")["stage"] == "menu"
    assert didi.store.get_state("t7")["done"] == ["savings"]


def walk_lesson(user, key, answers):
    """English learner opens lesson `key` and answers the two quizzes; returns the last reply."""
    start(user)
    press(user, "3")
    press(user, "1")
    reply = press(user, key)
    assert reply["stage"] == "lesson"
    for answer in answers:
        while reply["stage"] == "lesson":
            reply = press(user, "1")
        assert reply["stage"] == "quiz"
        reply = press(user, answer)
    while reply["stage"] == "lesson":
        reply = press(user, "1")
    return reply


def test_accounts_lesson():
    reply = walk_lesson("t9", "4", ["1", "2"])
    assert reply["stage"] == "menu" and "save part of it" in reply["lines"][0]
    assert didi.store.get_state("t9")["done"] == ["accounts"]


def test_whatsapp_lesson():
    reply = walk_lesson("t10", "5", ["1", "2"])
    assert reply["stage"] == "menu" and "PIN or OTP" in reply["lines"][0]
    assert didi.store.get_state("t10")["done"] == ["whatsapp_selling"]


def test_progress_for_badges():
    walk_lesson("t11", "2", ["1", "2"])                  # finish pricing
    data = client.get("/api/progress?user_id=t11&lang=hi").json()
    assert data["done"] == 1 and data["total"] == 5
    pricing = [x for x in data["lessons"] if x["id"] == "pricing"][0]
    assert pricing["done"] and pricing["title"] == "अपने सामान का सही दाम तय करना"
    assert client.get("/api/progress?user_id=nobody").json()["done"] == 0
    assert client.get("/api/progress?user_id=phone:+91").status_code == 422


def test_resume_keeps_the_right_lesson():
    start("t5")
    press("t5", "3")
    press("t5", "1")
    press("t5", "2")                                     # pricing lesson
    press("t5", "1")
    start("t5")
    press("t5", "3")
    reply = press("t5", "1")                             # continue
    assert "Divide the total cost" in reply["lines"][0]


def test_old_saved_state_still_works():
    didi.store.save_state("t6", {"stage": "lesson", "lang": "en", "step": 3,
                                 "unfinished": True, "tries": 0, "channel": "web"})
    assert press("t6", "1")["stage"] in ("lesson", "quiz")


def test_resume_names_lesson_and_offers_the_list():
    start("t8")
    press("t8", "3")
    press("t8", "1")
    press("t8", "3")                                     # savings lesson
    start("t8")                                          # call again
    reply = press("t8", "3")
    assert reply["stage"] == "resume" and "Saving money safely" in reply["lines"][0]
    reply = press("t8", "2")                             # choose a lesson, not a restart
    assert reply["stage"] == "pick" and len(reply["choices"]) == 5


def test_no_key_question_does_not_suggest_lessons():
    start("t3")
    press("t3", "3")
    reply = press("t3", "How do I price my pickles?")
    assert reply["stage"] == "ask"
    assert "AI answers aren't set up" in reply["lines"][0]
    assert len(reply["lines"]) == 1


def test_bad_input_rejected():
    bad_channel = client.post("/api/start", json={"user_id": "x1", "channel": "<img src=x>"})
    assert bad_channel.status_code == 422
    fake_caller = client.post("/api/start", json={"user_id": "phone:+919999900001"})
    assert fake_caller.status_code == 422
    too_long = client.post("/api/turn", json={"user_id": "x1", "text": "a" * 501})
    assert too_long.status_code == 422
    assert client.get("/api/tts?lang=xx&text=hi").status_code == 422


def test_stats_hide_phone_numbers():
    client.post("/voice/twilio", data={"From": "+919999912345"})
    recent = client.get("/api/stats").json()["recent"]
    assert all("+91" not in r["user_id"] for r in recent)
    assert any(r["user_id"] == "phone ••••2345" for r in recent)


def test_silent_caller_is_hung_up():
    caller = {"From": "+919999955555"}
    assert "<Gather" in client.post("/voice/twilio", data=caller).text
    assert "<Gather" in client.post("/voice/twilio?silent=1", data=caller).text
    last = client.post(f"/voice/twilio?silent={didi.MAX_SILENCES}", data=caller).text
    assert "<Hangup/>" in last


def test_business_price():
    plan = client.post("/api/business/price",
                       json={"total_cost": 1000, "pieces": 20, "margin": 30}).json()
    assert plan["cost_per_piece"] == 50 and plan["price"] == 65
    assert plan["profit_per_piece"] == 15 and plan["total_profit"] == 300
    assert "₹65" in plan["message"]
    odd = client.post("/api/business/price",
                      json={"total_cost": 100, "pieces": 3, "margin": 0, "lang": "hi"}).json()
    assert odd["price"] == 34                              # 33.33 rounds up, never a loss
    assert "मुनाफ़ा" in odd["message"]
    bad = client.post("/api/business/price", json={"total_cost": 0, "pieces": 5})
    assert bad.status_code == 422


def test_phone_business_helper():
    start("t8")
    press("t8", "3")
    reply = press("t8", "4")
    assert reply["stage"] == "business_cost"
    assert press("t8", "not a number")["stage"] == "business_cost"
    assert press("t8", "25")["stage"] == "business_price"
    reply = press("t8", "40")
    assert reply["stage"] == "business_result" and "profit 15 rupees" in reply["lines"][0]
    assert press("t8", "1")["stage"] == "business_cost"
    press("t8", "40")
    reply = press("t8", "20")
    assert "loss 20 rupees" in reply["lines"][0]


def test_business_ask_without_key():
    reply = client.post("/api/business/ask", json={"question": "How to sell more?", "lang": "te"}).json()
    assert reply["ai"] is False and "దీదీ" in reply["answer"]
    assert client.post("/api/business/ask", json={"question": ""}).status_code == 422


def test_chat_without_key():
    msgs = [{"role": "assistant", "text": "hello"}, {"role": "user", "text": "How to save money?"}]
    reply = client.post("/api/chat", json={"user_id": "c1", "lang": "hi", "messages": msgs}).json()
    assert reply["ai"] is False and reply["ai_configured"] is False
    assert "AI" in reply["reply"] and "पाठ" not in reply["reply"] and "UPI" not in reply["reply"]
    only_didi = [{"role": "assistant", "text": "hi"}]
    assert client.post("/api/chat", json={"user_id": "c1", "messages": only_didi}).status_code == 422
    too_many = [{"role": "user", "text": "x"}] * 13
    assert client.post("/api/chat", json={"user_id": "c1", "messages": too_many}).status_code == 422


def test_clean_turns_merges_and_trims():
    turns = didi.clean_turns([
        didi.ChatTurn(role="assistant", text="welcome"),
        didi.ChatTurn(role="user", text="a"),
        didi.ChatTurn(role="user", text="b"),
    ])
    assert turns == [("user", "a\nb")]


def test_announcement_and_learners():
    assert client.get("/api/announcement").json()["text"] == ""
    client.post("/api/admin/announcement", json={"text": "  New lesson live!  "})
    assert client.get("/api/announcement").json()["text"] == "New lesson live!"
    client.post("/api/admin/announcement", json={"text": ""})
    client.post("/voice/twilio", data={"From": "+919999977777"})
    people = client.get("/api/admin/learners").json()
    assert people and all("+91" not in p["learner"] for p in people)
    assert "upi_safety" in client.get("/api/stats").json()["lesson_titles"]


def test_app_files_and_config():
    config = client.get("/api/config").json()
    assert config["real_calls"] is False and type(config["ai_answers"]) is bool
    assert client.get("/sw.js").status_code == 200
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200 and manifest.json()["short_name"] == "Didi Dial"


def test_phone_amounts_need_more_than_one_key():
    caller = {"From": "+919999988888"}
    client.post("/voice/twilio", data=caller)
    client.post("/voice/twilio", data={**caller, "Digits": "3"})   # English
    asking = client.post("/voice/twilio", data={**caller, "Digits": "4"}).text
    assert 'finishOnKey="#"' in asking and "numDigits" not in asking
    menu = client.post("/voice/twilio", data={**caller, "Digits": "25"}).text
    assert 'finishOnKey="#"' in menu                      # now asking the selling price


def test_admin_password():
    didi.ADMIN_PASSWORD = "secret"
    try:
        assert client.get("/api/stats").status_code == 401
        assert client.get("/admin").status_code == 401
        assert client.get("/api/admin/learners").status_code == 401
        assert client.post("/api/admin/announcement", json={"text": "x"}).status_code == 401
        assert client.get("/api/stats", auth=("admin", "wrong")).status_code == 401
        assert client.get("/api/stats", auth=("admin", "secret")).status_code == 200
    finally:
        didi.ADMIN_PASSWORD = ""


def test_twilio_signature():
    didi.TWILIO_AUTH_TOKEN = "token123"
    try:
        form = {"From": "+919999900002", "Digits": "1"}
        assert client.post("/voice/twilio", data=form).status_code == 403

        url = "http://testserver/voice/twilio"
        data = url + "".join(k + form[k] for k in sorted(form))
        sig = base64.b64encode(hmac.new(b"token123", data.encode(), hashlib.sha1).digest()).decode()
        ok = client.post("/voice/twilio", data=form, headers={"X-Twilio-Signature": sig})
        assert ok.status_code == 200
    finally:
        didi.TWILIO_AUTH_TOKEN = ""


def test_indian_callback_number_normalization():
    import telephony

    assert telephony._normalize_indian_number("09876543210") == "+919876543210"
    assert telephony._normalize_indian_number("9876543210") == "+919876543210"
    assert telephony._normalize_indian_number("+919876543210") == "+919876543210"
    assert telephony._normalize_indian_number("+14155550123") is None

    settings = {
        "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
        "TWILIO_AUTH_TOKEN": "test-token",
        "TWILIO_NUMBER": "+919876543210",
        "PUBLIC_BASE_URL": "https://example.test",
    }
    old_settings = {key: os.environ.get(key) for key in settings}
    try:
        os.environ.update(settings)
        assert telephony._callback_settings() is None
    finally:
        for key, value in old_settings.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_exotel_callback_and_call_me_are_allowlisted_and_throttled():
    import telephony

    settings = {
        "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
        "TWILIO_AUTH_TOKEN": "test-token",
        "TWILIO_NUMBER": "+15550000000",
        "PUBLIC_BASE_URL": "http://testserver",
        "ALLOWED_NUMBERS": "+919876543210, 9876543211",
        "EXOTEL_PASSTHRU_KEY": "test-exotel-key",
    }
    old_settings = {key: os.environ.get(key) for key in settings}
    calls = []

    async def fake_callback(caller, reserved_at):
        calls.append(caller)
        return True

    old_callback = telephony._place_callback
    try:
        os.environ.update(settings)
        telephony._place_callback = fake_callback
        unauthorized = client.get("/voice/exotel", params={"CallFrom": "09876543210"})
        first = client.get("/voice/exotel", params={"CallFrom": "09876543210", "key": "test-exotel-key"})
        duplicate = client.get("/voice/exotel", params={"CallFrom": "09876543210", "key": "test-exotel-key"})
        ignored = client.get("/voice/exotel", params={"CallFrom": "09999999999", "key": "test-exotel-key"})
        assert unauthorized.status_code == 403
        assert first.status_code == duplicate.status_code == 200
        assert ignored.status_code == 200
        assert calls == ["+919876543210"]
        config = client.get("/api/config").json()
        assert config["real_calls"] is True and type(config["ai_answers"]) is bool

        direct = client.post("/api/call-me", json={"phone": "+919876543211"})
        assert direct.status_code == 202
        assert direct.json() == {"ok": True}
        assert calls == ["+919876543210", "+919876543211"]
        duplicate_direct = client.post("/api/call-me", json={"phone": "9876543211"})
        assert duplicate_direct.status_code == 429
        assert duplicate_direct.json()["ok"] is False
        assert "error" in duplicate_direct.json()
        blocked = client.post("/api/call-me", json={"phone": "+919999999999"})
        assert blocked.status_code == 403
        assert blocked.json()["ok"] is False and "error" in blocked.json()
        invalid = client.post("/api/call-me", json={"phone_number": "+919876543211"})
        assert invalid.status_code == 400 and invalid.json()["ok"] is False
    finally:
        telephony._place_callback = old_callback
        for key, value in old_settings.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        db = __import__("sqlite3").connect(telephony.DATABASE_PATH)
        db.executemany(
            "DELETE FROM callback_cooldowns WHERE caller = ?",
            [("+919876543210",), ("+919876543211",)],
        )
        db.commit()
        db.close()


def test_real_call_config_is_boolean_and_secret_free():
    old_settings = {
        key: os.environ.get(key)
        for key in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_NUMBER", "PUBLIC_BASE_URL", "ALLOWED_NUMBERS")
    }
    try:
        for key in old_settings:
            os.environ.pop(key, None)
        config = client.get("/api/config").json()
        assert config["real_calls"] is False and type(config["ai_answers"]) is bool
        os.environ.update({
            "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
            "TWILIO_AUTH_TOKEN": "test-token",
            "TWILIO_NUMBER": "+15550000000",
            "PUBLIC_BASE_URL": "https://example.test",
            "ALLOWED_NUMBERS": "+919876543210",
        })
        config = client.get("/api/config").json()
        assert config["real_calls"] is True and type(config["ai_answers"]) is bool
    finally:
        for key, value in old_settings.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print("ok  ", test.__name__)
    print(f"\nAll {len(tests)} tests passed.")
