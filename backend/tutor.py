"""Didi's call flow. The phone line and the website both use this,
so a learner gets the same experience whichever way she comes in.

Every call:  pick language -> (continue unfinished lesson?) -> menu
Menu:        1 pick a lesson, 2 ask Didi anything, 3 continue lesson, 4 business help
Anytime:     * change language, # main menu, or just ask a question
"""

import json
import re
from pathlib import Path

import llm

# Lessons in the order Didi offers them. To add one, put its JSON file
# in backend/lessons/ and add its id here.
LESSON_ORDER = ["upi_safety", "pricing", "savings", "accounts", "whatsapp_selling"]
LESSON_DIR = Path(__file__).parent / "lessons"
LESSONS = {
    lid: json.loads((LESSON_DIR / f"{lid}.json").read_text(encoding="utf-8"))
    for lid in LESSON_ORDER
}
LESSON_KEYS = {str(i): lid for i, lid in enumerate(LESSON_ORDER, start=1)}
LANG_KEYS = {"1": "hi", "2": "te", "3": "en"}

WELCOME_PARTS = {
    "hi": "नमस्ते! दीदी डायल में आपका स्वागत है। हिंदी के लिए 1 दबाइए।",
    "te": "తెలుగు కోసం 2 నొక్కండి.",
    "en": "For English, press 3.",
}
WELCOME = " ".join(WELCOME_PARTS.values())

# Numbers she may say out loud instead of pressing a key
SPOKEN_DIGITS = {
    "1": ["1", "one", "ek", "एक", "okati", "ఒకటి", "ఒకటి."],
    "2": ["2", "two", "do", "दो", "rendu", "రెండు"],
    "3": ["3", "three", "teen", "तीन", "moodu", "మూడు"],
    "4": ["4", "four", "char", "chaar", "चार", "naalugu", "నాలుగు"],
}
WORD_TO_DIGIT = {word: digit for digit, words in SPOKEN_DIGITS.items() for word in words}

PHRASES = {
    "hi": {
        "menu": "पाठ सुनने के लिए 1 दबाइए। दीदी से कुछ भी पूछने के लिए 2 दबाइए। बिज़नेस की मदद के लिए 4 दबाइए। भाषा बदलने के लिए स्टार दबाइए।",
        "continue": "पिछला पाठ जहाँ छोड़ा था, वहीं से सुनने के लिए 3 दबाइए।",
        "resume": "आपका पाठ \"{title}\" अधूरा है। वहीं से शुरू करने के लिए 1, दूसरा पाठ चुनने के लिए 2, मेन्यू के लिए हैश दबाइए।",
        "hint": "आगे बढ़ने के लिए 1, दोबारा सुनने के लिए 2 दबाइए। कोई सवाल हो तो पूछिए।",
        "ask": "पूछिए, आपका क्या सवाल है? आप हिंदी या अंग्रेज़ी मिलाकर भी बोल सकती हैं। मेन्यू के लिए हैश दबाइए।",
        "ask_more": "और कुछ पूछना हो तो पूछिए। मेन्यू के लिए हैश दबाइए।",
        "right": "बहुत बढ़िया! सही जवाब।",
        "wrong": "कोई बात नहीं, चलिए इसे आसान तरीके से समझते हैं।",
        "reveal": "सही जवाब है: {answer}।",
        "business": "एक चीज़ बनाने में आपका कितना खर्च आता है? रुपये में रकम टाइप करें, फिर हैश (#) दबाएँ।",
        "business_price": "अब आप वह चीज़ कितने रुपये में बेचती हैं? रुपये में रकम टाइप करें, फिर हैश (#) दबाएँ।",
        "business_invalid": "मुझे रकम समझ नहीं आई। रुपये में संख्या टाइप करें, जैसे 25, फिर हैश (#) दबाएँ।",
        "business_profit": "हर चीज़ पर आपका हिसाब: बनाने का खर्च {cost} रुपये, बिक्री {price} रुपये, और {kind} {amount} रुपये।",
        "business_gain": "मुनाफ़ा",
        "business_loss": "नुकसान",
        "business_break_even": "न मुनाफ़ा, न नुकसान",
        "business_again": "दूसरी चीज़ का हिसाब करने के लिए 1 दबाइए। मेन्यू के लिए हैश दबाइए।",
        "done": "यह पाठ पूरा हुआ! शाबाश।",
        "pick": "कौन सा पाठ सुनना है?",
        "pick_item": "{title} के लिए {key} दबाइए।",
        "no_ai": "अभी खुले सवालों के जवाब नहीं मिल पा रहे हैं। सर्वर पर AI जवाब सेट नहीं हैं।",
        "no_llm": "माफ़ कीजिए, दीदी अभी जवाब नहीं दे पा रही हैं। थोड़ी देर बाद फिर पूछिए।",
        "invalid": "माफ़ कीजिए, समझ नहीं आया। फिर से कोशिश कीजिए।",
        "bye": "कोई आवाज़ नहीं आई। दीदी डायल से जुड़ने के लिए धन्यवाद, फिर मिलेंगे।",
    },
    "te": {
        "menu": "పాఠాలు వినడానికి 1 నొక్కండి. దీదీని ఏదైనా అడగడానికి 2 నొక్కండి. వ్యాపార సహాయం కోసం 4 నొక్కండి. భాష మార్చడానికి స్టార్ నొక్కండి.",
        "continue": "గతసారి ఆపిన చోటు నుంచి పాఠం వినడానికి 3 నొక్కండి.",
        "resume": "మీ పాఠం \"{title}\" పూర్తి కాలేదు. అక్కడి నుంచి కొనసాగించడానికి 1, వేరే పాఠం ఎంచుకోవడానికి 2, మెనూ కోసం హ్యాష్ నొక్కండి.",
        "hint": "ముందుకు వెళ్ళడానికి 1, మళ్ళీ వినడానికి 2 నొక్కండి. ఏదైనా సందేహం ఉంటే అడగండి.",
        "ask": "అడగండి, మీ ప్రశ్న ఏమిటి? తెలుగు, ఇంగ్లీష్ కలిపి కూడా మాట్లాడవచ్చు. మెనూ కోసం హ్యాష్ నొక్కండి.",
        "ask_more": "ఇంకా ఏదైనా అడగాలంటే అడగండి. మెనూ కోసం హ్యాష్ నొక్కండి.",
        "right": "చాలా బాగుంది! సరైన సమాధానం.",
        "wrong": "పర్వాలేదు, దీన్ని ఇంకా సులభంగా అర్థం చేసుకుందాం.",
        "reveal": "సరైన సమాధానం: {answer}.",
        "business": "ఒక వస్తువు తయారు చేయడానికి మీకు ఎంత ఖర్చవుతుంది? రూపాయల్లో మొత్తాన్ని టైప్ చేసి, తర్వాత హ్యాష్ (#) నొక్కండి.",
        "business_price": "ఇప్పుడు ఆ వస్తువును ఎన్ని రూపాయలకు అమ్ముతారు? రూపాయల్లో మొత్తాన్ని టైప్ చేసి, తర్వాత హ్యాష్ (#) నొక్కండి.",
        "business_invalid": "మొత్తం అర్థం కాలేదు. 25 లాగా రూపాయల్లో సంఖ్య టైప్ చేసి, తర్వాత హ్యాష్ (#) నొక్కండి.",
        "business_profit": "ఒక్కో వస్తువుకు లెక్క: తయారీ ఖర్చు {cost} రూపాయలు, అమ్మకం {price} రూపాయలు, {kind} {amount} రూపాయలు.",
        "business_gain": "లాభం",
        "business_loss": "నష్టం",
        "business_break_even": "లాభం లేదు, నష్టం లేదు",
        "business_again": "మరో వస్తువుకు లెక్క వేయడానికి 1 నొక్కండి. మెనూ కోసం హ్యాష్ నొక్కండి.",
        "done": "ఈ పాఠం పూర్తయింది! శభాష్.",
        "pick": "ఏ పాఠం వినాలనుకుంటున్నారు?",
        "pick_item": "{title} కోసం {key} నొక్కండి.",
        "no_ai": "ఇప్పుడు మీ ప్రశ్నలకు సమాధానం ఇవ్వలేకపోతున్నాను. సర్వర్‌లో AI సమాధానాలు సెటప్ కాలేదు.",
        "no_llm": "క్షమించండి, దీదీ ఇప్పుడు సమాధానం చెప్పలేకపోతోంది. కాసేపటి తర్వాత మళ్ళీ అడగండి.",
        "invalid": "క్షమించండి, అర్థం కాలేదు. దయచేసి మళ్ళీ ప్రయత్నించండి.",
        "bye": "ఏమీ వినిపించలేదు. దీదీ డయల్‌కు ఫోన్ చేసినందుకు ధన్యవాదాలు, మళ్ళీ కలుద్దాం.",
    },
    "en": {
        "menu": "Press 1 to choose a lesson. Press 2 to ask Didi anything. Press 4 for business help. Press star to change the language.",
        "continue": "Press 3 to continue your lesson from where you stopped.",
        "resume": "Your lesson \"{title}\" is not finished. Press 1 to continue, 2 to choose a lesson, or hash for the menu.",
        "hint": "Press 1 to go on, 2 to hear it again. You can also ask me a question.",
        "ask": "Go ahead, what is your question? Press hash for the menu.",
        "ask_more": "Ask me anything else, or press hash for the menu.",
        "right": "Very good! That's right.",
        "wrong": "No problem, let's understand it in an easier way.",
        "reveal": "The right answer is: {answer}.",
        "business": "How much does it cost to make one item? Type the amount in rupees, then press hash (#).",
        "business_price": "How many rupees do you sell that item for? Type the amount in rupees, then press hash (#).",
        "business_invalid": "I couldn't read that amount. Type a number of rupees, for example 25, then press hash (#).",
        "business_profit": "For each item: cost {cost} rupees, selling price {price} rupees, and {kind} {amount} rupees.",
        "business_gain": "profit",
        "business_loss": "loss",
        "business_break_even": "no profit and no loss",
        "business_again": "Press 1 to calculate another item. Press hash for the menu.",
        "done": "You finished this lesson! Well done.",
        "pick": "Which lesson would you like?",
        "pick_item": "Press {key} for {title}.",
        "no_ai": "I can't answer open questions right now. AI answers aren't set up on the server.",
        "no_llm": "Sorry, Didi cannot answer right now. Please ask again in a little while.",
        "invalid": "Sorry, I didn't get that. Please try again.",
        "bye": "I can't hear anything. Thank you for calling Didi Dial. Goodbye!",
    },
}


def pick_lines(lang):
    items = [
        PHRASES[lang]["pick_item"].format(key=key, title=LESSONS[lid]["title"][lang])
        for key, lid in LESSON_KEYS.items()
    ]
    return [PHRASES[lang]["pick"], " ".join(items)]


def fixed_lines():
    """Every line Didi says that never changes, as (text, lang) pairs."""
    lines = [(text, lang) for lang, text in WELCOME_PARTS.items()]
    for lang in LANG_KEYS.values():
        lines += [(t, lang) for t in PHRASES[lang].values() if "{" not in t]
        lines += [(t, lang) for t in pick_lines(lang)]
        for lesson in LESSONS.values():
            lines.append((lesson["recap"][lang], lang))
            for step in lesson["steps"]:
                if step["type"] == "teach":
                    lines.append((step["text"][lang], lang))
                else:
                    lines += [(step["question"][lang], lang), (step["explain"][lang], lang)]
    return lines


def lesson_text(lesson_id, lang):
    parts = []
    for step in LESSONS[lesson_id]["steps"]:
        parts.append(step["text"][lang] if step["type"] == "teach" else step["explain"][lang])
    return "\n".join(parts)


def to_key(text):
    """'1', ' ek. ', 'ఒకటి' -> '1'. Anything else comes back unchanged."""
    word = re.sub(r"[\s.,!?।]+", "", text).lower()
    return WORD_TO_DIGIT.get(word, text.strip())


def is_key(text):
    return text in ("*", "#") or text.isdigit()


def guess_language(text):
    if re.search(r"[ఀ-౿]", text):
        return "te"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    return "en"


class Tutor:
    def __init__(self, store):
        self.store = store

    # ---------- public ----------

    def start(self, user_id, channel):
        """A new call always begins with the language choice."""
        old = self.store.get_state(user_id) or {}
        state = {
            "stage": "lang",
            "lang": None,
            "lesson": old.get("lesson", LESSON_ORDER[0]),
            "step": old.get("step", 0),
            "unfinished": old.get("unfinished", False),
            "done": old.get("done", []),
            "tries": 0,
            "channel": channel,
        }
        self.store.log(user_id, channel, "call_start")
        return self._reply(user_id, state, [WELCOME])

    def handle(self, user_id, text):
        state = self.store.get_state(user_id)
        if state is None:
            return self.start(user_id, "web")
        if state.get("lesson") not in LESSONS:  # saved before lessons existed, or lesson removed
            state.update(lesson=LESSON_ORDER[0], step=0, unfinished=False)
        state.setdefault("done", [])

        text = to_key(text or "")

        if text == "*":
            state["stage"] = "lang"
            return self._reply(user_id, state, [WELCOME])

        if text == "#" and state["lang"]:
            state["stage"] = "menu"
            return self._reply(user_id, state, self._menu(state))

        if (
            text and not is_key(text) and state["stage"] != "quiz"
            and not state["stage"].startswith("business_")
        ):
            lines = self._answer_question(user_id, state, text)
            return self._reply(user_id, state, lines)

        handler = getattr(self, "_on_" + state["stage"])
        return self._reply(user_id, state, handler(user_id, state, text))

    # ---------- stages ----------

    def _on_lang(self, user_id, state, text):
        if text not in LANG_KEYS:
            return [WELCOME]
        state["lang"] = LANG_KEYS[text]
        self._log(user_id, state, "lang_chosen")

        if state.get("unfinished"):
            state["stage"] = "resume"
            return [self._resume_line(state)]
        state["stage"] = "menu"
        return self._menu(state)

    def _on_menu(self, user_id, state, text):
        if text == "3" and state.get("unfinished"):
            return self._go_to_step(state, state["step"])
        if text == "1":
            state["stage"] = "pick"
            return pick_lines(state["lang"])
        if text == "2":
            state["stage"] = "ask"
            return [self._say(state, "ask")]
        if text == "4":
            self._log(user_id, state, "business_help")
            state["stage"] = "business_cost"
            return [self._say(state, "business")]
        return [self._say(state, "invalid")] + self._menu(state)

    def _on_pick(self, user_id, state, text):
        if text not in LESSON_KEYS:
            return [self._say(state, "invalid")] + pick_lines(state["lang"])
        state["lesson"] = LESSON_KEYS[text]
        self._log(user_id, state, "lesson_start", state["lesson"])
        return self._go_to_step(state, 0)

    def _on_resume(self, user_id, state, text):
        if text == "1":
            return self._go_to_step(state, state["step"])
        if text == "2":   # show the lesson list, never restart a lesson on its own
            state["stage"] = "pick"
            return pick_lines(state["lang"])
        return [self._resume_line(state)]

    def _on_ask(self, user_id, state, text):
        # a key pressed while in "ask Didi anything" mode
        return [self._say(state, "ask")]

    def _on_business_cost(self, user_id, state, text):
        amount = self._money_amount(text)
        if amount is None:
            return [self._say(state, "business_invalid"), self._say(state, "business")]
        state["business_cost"] = amount
        state["stage"] = "business_price"
        return [self._say(state, "business_price")]

    def _on_business_price(self, user_id, state, text):
        price = self._money_amount(text)
        if price is None:
            return [self._say(state, "business_invalid"), self._say(state, "business_price")]
        cost = state.pop("business_cost", 0)
        difference = price - cost
        if difference > 0:
            kind = "business_gain"
        elif difference < 0:
            kind = "business_loss"
        else:
            kind = "business_break_even"
        state["stage"] = "business_result"
        result = self._say(state, "business_profit").format(
            cost=self._format_rupees(cost),
            price=self._format_rupees(price),
            kind=self._say(state, kind),
            amount=self._format_rupees(abs(difference)),
        )
        return [result, self._say(state, "business_again")]

    def _on_business_result(self, user_id, state, text):
        if text == "1":
            state["stage"] = "business_cost"
            return [self._say(state, "business")]
        state["stage"] = "menu"
        return self._menu(state)

    @staticmethod
    def _money_amount(text):
        if text.strip().startswith("-"):
            return None
        match = re.search(r"\d+(?:[,.]\d{1,2})?", text.replace(",", ""))
        if not match:
            return None
        try:
            value = float(match.group())
        except ValueError:
            return None
        return value if 0 <= value <= 100000000 else None

    @staticmethod
    def _format_rupees(value):
        return f"{value:.2f}".rstrip("0").rstrip(".")

    def _on_lesson(self, user_id, state, text):
        if text == "1":
            return self._go_to_step(state, state["step"] + 1, user_id)
        if text == "2":
            return self._go_to_step(state, state["step"])
        return [self._say(state, "invalid"), self._say(state, "hint")]

    def _on_quiz(self, user_id, state, text):
        lang = state["lang"]
        quiz = self._steps(state)[state["step"]]

        if text and not is_key(text):
            answer = self._answer_question(user_id, state, text)[0]
            return [answer, quiz["question"][lang]]

        if text not in quiz["options"][lang]:
            return [self._say(state, "invalid"), quiz["question"][lang]]

        if text == quiz["answer"]:
            self._log(user_id, state, "answer", "right")
            return [self._say(state, "right")] + self._go_to_step(state, state["step"] + 1, user_id)

        self._log(user_id, state, "answer", "wrong")

        if state["tries"] == 0:
            state["tries"] = 1
            simpler = llm.explain_simpler(quiz["explain"][lang], quiz["question"][lang], lang)
            return [self._say(state, "wrong"), simpler or quiz["explain"][lang], quiz["question"][lang]]

        answer = quiz["options"][lang][quiz["answer"]]
        reveal = self._say(state, "reveal").format(answer=answer)
        return [reveal, quiz["explain"][lang]] + self._go_to_step(state, state["step"] + 1, user_id)

    # ---------- helpers ----------

    def _go_to_step(self, state, index, user_id=None):
        lang = state["lang"]
        lesson = LESSONS[state["lesson"]]
        state["tries"] = 0

        if index >= len(lesson["steps"]):
            state["stage"] = "menu"
            state["step"] = 0
            state["unfinished"] = False
            if state["lesson"] not in state["done"]:
                state["done"].append(state["lesson"])
            if user_id:
                self._log(user_id, state, "lesson_done", state["lesson"])
            return [lesson["recap"][lang], self._say(state, "done"), self._say(state, "menu")]

        state["step"] = index
        state["unfinished"] = True
        step = lesson["steps"][index]
        if step["type"] == "quiz":
            state["stage"] = "quiz"
            return [step["question"][lang]]

        state["stage"] = "lesson"
        return [step["text"][lang], self._say(state, "hint")]

    def _answer_question(self, user_id, state, question):
        if not state["lang"]:
            # she spoke before picking a language: answer in the one she used
            state["lang"] = guess_language(question)
            state["stage"] = "ask"

        self._log(user_id, state, "question", question[:200])
        reply = llm.answer_question(question, lesson_text(state["lesson"], state["lang"]), state["lang"])
        if not reply:
            if state["stage"] in ("menu", "resume"):
                state["stage"] = "ask"
            message = "no_llm" if llm.is_configured() else "no_ai"
            return [self._say(state, message)]

        follow_up = "hint" if state["stage"] == "lesson" else "ask_more"
        if state["stage"] in ("menu", "resume"):
            state["stage"] = "ask"
        return [reply, self._say(state, follow_up)]

    def _menu(self, state):
        if state.get("unfinished"):
            return [self._say(state, "continue"), self._say(state, "menu")]
        return [self._say(state, "menu")]

    def _resume_line(self, state):
        title = LESSONS[state["lesson"]]["title"][state["lang"]]
        return PHRASES[state["lang"]]["resume"].format(title=title)

    def _steps(self, state):
        return LESSONS[state["lesson"]]["steps"]

    def _say(self, state, key):
        return PHRASES[state["lang"]][key]

    def _log(self, user_id, state, kind, detail=""):
        self.store.log(user_id, state.get("channel", "web"), kind, state["lang"], detail)

    def _reply(self, user_id, state, lines):
        self.store.save_state(user_id, state)
        lang = state["lang"] or "hi"
        reply = {
            "lines": lines,
            "lang": lang,
            "stage": state["stage"],
            "step": state["step"],
            "total_steps": len(self._steps(state)),
        }
        if state["stage"] == "pick":
            reply["choices"] = [[k, LESSONS[lid]["title"][lang]] for k, lid in LESSON_KEYS.items()]
        return reply
