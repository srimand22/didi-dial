"""Business Didi on the website: a price calculator and business questions.
The calculator is plain arithmetic, so it works even with no AI key."""

import math
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

import llm

router = APIRouter(prefix="/api/business")
store = None  # set by app.py, used only to count questions for the admin page

PRICE_SENTENCE = {
    "hi": "एक पीस की लागत ₹{cost} है। इसे ₹{price} में बेचिए, तो हर पीस पर ₹{profit} "
          "का मुनाफ़ा होगा, और सारे {pieces} पीस बिकने पर कुल ₹{total} का मुनाफ़ा।",
    "te": "ఒక్క పీస్ ఖర్చు ₹{cost}. దాన్ని ₹{price}కి అమ్మండి, ప్రతి పీస్ మీద ₹{profit} "
          "లాభం, మొత్తం {pieces} పీస్‌లు అమ్మితే ₹{total} లాభం వస్తుంది.",
    "en": "One piece costs you ₹{cost}. Sell it for ₹{price} to earn ₹{profit} on each "
          "piece, and ₹{total} in total if you sell all {pieces}.",
}

NO_AI = {
    "hi": "माफ़ कीजिए, बिज़नेस दीदी अभी जवाब नहीं दे पा रही हैं। तब तक ऊपर दाम का हिसाब लगाइए।",
    "te": "క్షమించండి, బిజినెస్ దీదీ ఇప్పుడు జవాబు ఇవ్వలేకపోతున్నారు. అప్పటివరకు పైన ధర లెక్క వేసుకోండి.",
    "en": "Sorry, Business Didi can't answer right now. Meanwhile, you can use the price calculator.",
}

Lang = Literal["hi", "te", "en"]


def rupees(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def price_plan(total_cost, pieces, margin):
    """Cost of one piece, plus the profit she wants, rounded up to a whole rupee."""
    cost = total_cost / pieces
    price = math.ceil(round(cost * (1 + margin / 100), 2))  # round first: 65.0000001 must stay 65
    profit = price - cost
    return {
        "cost_per_piece": round(cost, 2),
        "price": price,
        "profit_per_piece": round(profit, 2),
        "total_profit": round(profit * pieces, 2),
    }


class PriceIn(BaseModel):
    total_cost: float = Field(gt=0, le=10_000_000)
    pieces: int = Field(gt=0, le=100_000)
    margin: float = Field(default=30, ge=0, le=300)
    lang: Lang = "en"


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=400)
    lang: Lang = "en"


@router.post("/price")
def price(body: PriceIn):
    plan = price_plan(body.total_cost, body.pieces, body.margin)
    plan["message"] = PRICE_SENTENCE[body.lang].format(
        cost=rupees(plan["cost_per_piece"]),
        price=rupees(plan["price"]),
        profit=rupees(plan["profit_per_piece"]),
        total=rupees(plan["total_profit"]),
        pieces=body.pieces,
    )
    return plan


@router.post("/ask")
def ask(body: AskIn):
    if store:
        store.log("web-business", "web", "business", body.lang)
    answer = llm.answer_business(body.question, body.lang)
    return {"answer": answer or NO_AI[body.lang], "ai": answer is not None}
