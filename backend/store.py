import json
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "didi.db"


class Store:
    def __init__(self, path=DB_PATH):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS learners (
                user_id TEXT PRIMARY KEY,
                state   TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                channel TEXT,
                kind    TEXT,
                lang    TEXT,
                detail  TEXT,
                ts      REAL
            );
        """)

    def get_state(self, user_id):
        row = self.db.execute(
            "SELECT state FROM learners WHERE user_id = ?", (user_id,)
        ).fetchone()
        return json.loads(row["state"]) if row else None

    def save_state(self, user_id, state):
        self.db.execute(
            "INSERT OR REPLACE INTO learners (user_id, state) VALUES (?, ?)",
            (user_id, json.dumps(state)),
        )
        self.db.commit()

    def log(self, user_id, channel, kind, lang=None, detail=""):
        self.db.execute(
            "INSERT INTO events (user_id, channel, kind, lang, detail, ts) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, channel, kind, lang, detail, time.time()),
        )
        self.db.commit()

    def stats(self):
        def count(sql, *args):
            return self.db.execute(sql, args).fetchone()[0]

        right = count("SELECT COUNT(*) FROM events WHERE kind = 'answer' AND detail = 'right'")
        answers = count("SELECT COUNT(*) FROM events WHERE kind = 'answer'")

        by_lang = self.db.execute(
            "SELECT lang, COUNT(DISTINCT user_id) AS learners FROM events "
            "WHERE lang IS NOT NULL GROUP BY lang"
        ).fetchall()
        by_channel = self.db.execute(
            "SELECT channel, COUNT(DISTINCT user_id) AS learners FROM events GROUP BY channel"
        ).fetchall()
        recent = self.db.execute(
            "SELECT user_id, channel, kind, lang, detail, ts FROM events "
            "ORDER BY id DESC LIMIT 20"
        ).fetchall()

        return {
            "learners": count("SELECT COUNT(DISTINCT user_id) FROM events"),
            "sessions": count("SELECT COUNT(*) FROM events WHERE kind = 'call_start'"),
            "lessons_started": count("SELECT COUNT(*) FROM events WHERE kind = 'lesson_start'"),
            "lessons_completed": count("SELECT COUNT(*) FROM events WHERE kind = 'lesson_done'"),
            "questions_asked": count("SELECT COUNT(*) FROM events WHERE kind = 'question'"),
            "quiz_accuracy": round(100 * right / answers) if answers else None,
            "by_language": {r["lang"]: r["learners"] for r in by_lang},
            "by_channel": {r["channel"]: r["learners"] for r in by_channel},
            "recent": [dict(r) for r in recent],
        }
