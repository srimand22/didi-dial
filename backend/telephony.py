"""Exotel missed-call trigger and Twilio callback routes."""

import hmac
import httpx
import logging
import os
import re
import sqlite3
import time
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse, PlainTextResponse

import llm

router = APIRouter()
logger = logging.getLogger(__name__)

DATABASE_PATH = Path(os.getenv("DIDI_DB", Path(__file__).with_name("didi.db")))
CALLBACK_COOLDOWN = 120


def _normalize_indian_number(number):
    """Normalize Indian mobile numbers to E.164 without accepting other countries."""
    digits = re.sub(r"\D", "", str(number or ""))
    if digits.startswith("0091"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10:
        return "+91" + digits
    if len(digits) == 12 and digits.startswith("91"):
        return "+" + digits
    return None


def _allowed_numbers():
    values = os.getenv("ALLOWED_NUMBERS", "").split(",")
    return {
        normalized
        for value in values
        if (normalized := _normalize_indian_number(value))
    }


def _callback_settings():
    account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    twilio_number = os.getenv("TWILIO_NUMBER", "").strip()
    public_base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if not all((account_sid, auth_token, twilio_number, public_base_url)):
        return None
    if not twilio_number.startswith("+") or _normalize_indian_number(twilio_number):
        return None
    return account_sid, auth_token, twilio_number, public_base_url


def _reserve_callback(caller):
    """Atomically reserve one callback per caller for two minutes."""
    now = time.time()
    db = sqlite3.connect(DATABASE_PATH, timeout=10)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS callback_cooldowns ("
            "caller TEXT PRIMARY KEY, requested_at REAL NOT NULL)"
        )
        db.execute(
            "DELETE FROM callback_cooldowns WHERE requested_at <= ?",
            (now - CALLBACK_COOLDOWN,),
        )
        row = db.execute(
            "SELECT requested_at FROM callback_cooldowns WHERE caller = ?",
            (caller,),
        ).fetchone()
        if row:
            db.rollback()
            return None
        db.execute(
            "INSERT INTO callback_cooldowns (caller, requested_at) VALUES (?, ?)",
            (caller, now),
        )
        db.commit()
        return now
    finally:
        db.close()


def _release_callback(caller, reserved_at):
    """Allow a retry if Twilio did not accept the callback request."""
    db = sqlite3.connect(DATABASE_PATH, timeout=10)
    try:
        db.execute(
            "DELETE FROM callback_cooldowns WHERE caller = ? AND requested_at = ?",
            (caller, reserved_at),
        )
        db.commit()
    finally:
        db.close()


async def _place_callback(caller, reserved_at):
    settings = _callback_settings()
    if not settings:
        logger.warning("Twilio callback settings are incomplete")
        _release_callback(caller, reserved_at)
        return

    account_sid, auth_token, twilio_number, public_base_url = settings
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls.json"
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                url,
                auth=(account_sid, auth_token),
                data={
                    "To": caller,
                    "From": twilio_number,
                    "Url": f"{public_base_url}/voice/twilio",
                },
            )
        if response.is_success:
            logger.info("Twilio accepted a Didi callback")
            return True
        logger.warning("Twilio callback request failed with HTTP %s", response.status_code)
    except httpx.HTTPError:
        logger.warning("Twilio callback request failed due to a network error")

    _release_callback(caller, reserved_at)
    return False


@router.api_route("/voice/exotel", methods=["GET", "POST"])
async def exotel_missed_call(request: Request, background_tasks: BackgroundTasks):
    """Queue a Twilio callback from an Exotel Passthru event, then return to Exotel."""
    expected_key = os.getenv("EXOTEL_PASSTHRU_KEY", "").strip()
    supplied_key = request.query_params.get("key", "")
    if not expected_key or not hmac.compare_digest(supplied_key, expected_key):
        logger.warning("Ignoring an Exotel event with an invalid Passthru key")
        return PlainTextResponse("unauthorized", status_code=403)

    caller = request.query_params.get("CallFrom", "")
    if request.method == "POST":
        try:
            form = await request.form()
            caller = caller or form.get("CallFrom", "")
        except Exception:
            pass

    number = _normalize_indian_number(caller)
    if number and number in _allowed_numbers() and _callback_settings():
        reserved_at = _reserve_callback(number)
        if reserved_at is not None:
            background_tasks.add_task(_place_callback, number, reserved_at)
        else:
            logger.info("Skipping Exotel callback inside the per-number cooldown")
    else:
        logger.info("Ignoring an Exotel event without an allowed test number")

    # Configure both Passthru branches to Hangup; never keep the inbound call open.
    return PlainTextResponse("ok")


@router.post("/api/call-me", status_code=202)
async def call_me(request: Request):
    """Place the live demo callback using the same Twilio call path as Exotel."""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "Send a JSON body with a phone number."},
        )
    if not isinstance(body, dict) or not isinstance(body.get("phone"), str):
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "Enter a phone number."},
        )

    number = _normalize_indian_number(body["phone"])
    if not number:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "Enter a valid Indian phone number."},
        )
    if number not in _allowed_numbers():
        return JSONResponse(
            status_code=403,
            content={"ok": False, "error": "This test number is not allowed."},
        )
    if not _callback_settings():
        return JSONResponse(
            status_code=503,
            content={"ok": False, "error": "Real calls are not configured."},
        )

    reserved_at = _reserve_callback(number)
    if reserved_at is None:
        return JSONResponse(
            status_code=429,
            content={"ok": False, "error": "Wait two minutes before trying again."},
        )
    if not await _place_callback(number, reserved_at):
        return JSONResponse(
            status_code=502,
            content={"ok": False, "error": "Twilio did not accept the callback."},
        )
    return {"ok": True}


@router.get("/api/config")
def public_config():
    """Expose readiness booleans only; never send credentials to the browser."""
    ready = bool(_callback_settings() and _allowed_numbers())
    return {"real_calls": ready, "ai_answers": llm.is_configured()}
