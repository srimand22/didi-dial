import json
import os
import sqlite3
import threading
import time
from pathlib import Path

DB_PATH = os.getenv("DIDI_DB", str(Path(__file__).parent / "didi.db"))


def mask_id(user_id):
    """Never show a full phone number outside the database."""
    if user_id.startswith("phone:"):
        return "phone ••••" + user_id[-4:]
    return "web ••" + user_id[-4:]


class Store:
    def __init__(self, path=DB_PATH):
        # FastAPI runs requests in several threads, so one lock guards the connection
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS learners (
                user_id TEXT PRIMARY KEY,
                state   TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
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
        with self.lock:
            row = self.db.execute(
                "SELECT state FROM learners WHERE user_id = ?", (user_id,)
            ).fetchone()
        return json.loads(row["state"]) if row else None

    def save_state(self, user_id, state):
        with self.lock:
            self.db.execute(
                "INSERT OR REPLACE INTO learners (user_id, state) VALUES (?, ?)",
                (user_id, json.dumps(state)),
            )
            self.db.commit()

    def log(self, user_id, channel, kind, lang=None, detail=""):
        with self.lock:
            self.db.execute(
                "INSERT INTO events (user_id, channel, kind, lang, detail, ts) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, channel, kind, lang, detail, time.time()),
            )
            self.db.commit()

    def get_setting(self, key, default=""):
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        with self.lock:
            self.db.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value)
            )
            self.db.commit()

    def learners(self, limit=50):
        """Latest learners with their progress, phone numbers masked."""
        with self.lock:
            rows = self.db.execute(
                "SELECT l.user_id, l.state, MAX(e.ts) AS last_seen "
                "FROM learners l LEFT JOIN events e ON e.user_id = l.user_id "
                "GROUP BY l.user_id ORDER BY last_seen DESC LIMIT ?",
                (limit,),
            ).fetchall()
        result = []
        for row in rows:
            state = json.loads(row["state"])
            result.append({
                "learner": mask_id(row["user_id"]),
                "channel": state.get("channel"),
                "lang": state.get("lang"),
                "lesson": state.get("lesson"),
                "step": state.get("step", 0),
                "in_progress": state.get("unfinished", False),
                "done": state.get("done", []),
                "last_seen": row["last_seen"],
            })
        return result

    def stats(self):
        with self.lock:
            return self._stats()

    def _stats(self):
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

        by_lesson = {}
        for kind in ("lesson_start", "lesson_done"):
            rows = self.db.execute(
                "SELECT detail, COUNT(*) AS n FROM events WHERE kind = ? AND detail != '' "
                "GROUP BY detail", (kind,)
            ).fetchall()
            for r in rows:
                by_lesson.setdefault(r["detail"], {"started": 0, "completed": 0})
                by_lesson[r["detail"]]["started" if kind == "lesson_start" else "completed"] = r["n"]

        recent = [dict(r) for r in recent]
        for r in recent:
            r["user_id"] = mask_id(r["user_id"])

        return {
            "learners": count("SELECT COUNT(DISTINCT user_id) FROM events"),
            "sessions": count("SELECT COUNT(*) FROM events WHERE kind = 'call_start'"),
            "lessons_started": count("SELECT COUNT(*) FROM events WHERE kind = 'lesson_start'"),
            "lessons_completed": count("SELECT COUNT(*) FROM events WHERE kind = 'lesson_done'"),
            "questions_asked": count("SELECT COUNT(*) FROM events WHERE kind = 'question'"),
            "chats": count("SELECT COUNT(*) FROM events WHERE kind = 'chat'"),
            "business_questions": count("SELECT COUNT(*) FROM events WHERE kind = 'business'"),
            "by_lesson": by_lesson,
            "quiz_accuracy": round(100 * right / answers) if answers else None,
            "by_language": {r["lang"]: r["learners"] for r in by_lang},
            "by_channel": {r["channel"]: r["learners"] for r in by_channel},
            "recent": recent,
        }
