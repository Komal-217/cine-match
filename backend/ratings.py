"""
Ratings given by visitors of our own site.

They are saved in SQLite: a real SQL database that lives in one file
(ratings.db) and comes with Python, so there is nothing to install.
There are no accounts yet. Each browser makes up a random visitor id,
so one browser = one vote per title.
"""

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent.parent

# On your computer the file sits in the project folder.
# Online (Vercel) the project folder is read-only, so we use the temporary
# folder instead. Files there get wiped now and then, so online ratings are
# not kept for good. A real online database would fix that later.
if os.access(PROJECT_FOLDER, os.W_OK):
    DATABASE = PROJECT_FOLDER / "ratings.db"
else:
    DATABASE = Path(tempfile.gettempdir()) / "ratings.db"


def connect():
    connection = sqlite3.connect(DATABASE)
    # PRIMARY KEY = this combination can exist only once.
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            visitor  TEXT    NOT NULL,
            kind     TEXT    NOT NULL,
            title_id INTEGER NOT NULL,
            score    INTEGER NOT NULL CHECK (score BETWEEN 1 AND 10),
            PRIMARY KEY (visitor, kind, title_id)
        )
    """)
    return connection


# Always use "?" for values in SQL. Never build the text with f"...{value}":
# that is how "SQL injection" attacks happen.

def save_rating(visitor, kind, title_id, score):
    with closing(connect()) as connection, connection:   # the second one saves (commits)
        connection.execute(
            """INSERT INTO ratings VALUES (?, ?, ?, ?)
               ON CONFLICT DO UPDATE SET score = excluded.score""",
            (visitor, kind, title_id, score),
        )


def read_rating(visitor, kind, title_id):
    with closing(connect()) as connection:
        average, count = connection.execute(
            "SELECT AVG(score), COUNT(*) FROM ratings WHERE kind = ? AND title_id = ?",
            (kind, title_id),
        ).fetchone()
        mine = connection.execute(
            "SELECT score FROM ratings WHERE visitor = ? AND kind = ? AND title_id = ?",
            (visitor, kind, title_id),
        ).fetchone()
    return {"average": average, "count": count, "mine": mine[0] if mine else None}
