import sqlite3
from typing import Any, Iterable, List, Optional, Sequence, Tuple

class DB_Manager:
    """
    Simple SQLite helper for the game.db schema.

    Table: games
      - title (TEXT)
      - console (TEXT)
      - genre (TEXT)
      - publisher (TEXT)
      - developer (TEXT)
      - critic_score (REAL)
      - total_sales (REAL)
      - na_sales, jp_sales, pal_sales, other_sales (REAL)
      - release_date (TEXT)
      - last_update (TEXT)
    """

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _like(term: str) -> str:
        # If user already uses wildcard, respect it; otherwise do a contains-match.
        if any(ch in term for ch in ("%","_")):
            return term
        return f"%{term}%"

    def select(self, sql: str, params: Sequence[Any] = ()) -> List[sqlite3.Row]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            return cur.fetchall()

    # --- Core lookups ---
    def games_by_dev(self, developer: str):
        return self.select(
            "SELECT title FROM games WHERE developer LIKE ? COLLATE NOCASE ORDER BY title",
            (self._like(developer),)
        )

    def games_by_genre(self, genre: str):
        return self.select(
            "SELECT title FROM games WHERE genre LIKE ? COLLATE NOCASE ORDER BY title",
            (self._like(genre),)
        )

    def games_by_console(self, console: str):
        return self.select(
            "SELECT title FROM games WHERE console LIKE ? COLLATE NOCASE ORDER BY title",
            (self._like(console),)
        )

    def games_by_publisher(self, publisher: str):
        return self.select(
            "SELECT title FROM games WHERE publisher LIKE ? COLLATE NOCASE ORDER BY title",
            (self._like(publisher),)
        )

    # --- Counts / stats ---
    def count_by_field(self, field: str, value: str) -> Optional[int]:
        if field not in {"genre", "publisher", "developer", "console"}:
            return None
        row = self.select(
            f"SELECT COUNT(*) AS c FROM games WHERE {field} LIKE ? COLLATE NOCASE",
            (self._like(value),)
        )
        return int(row[0]["c"]) if row else 0

    def games_above_score(self, threshold: float = 8.0):
        return self.select(
            "SELECT title, critic_score FROM games WHERE critic_score > ? ORDER BY critic_score DESC, title",
            (threshold,)
        )

    def top_rated(self, limit: int = 5):
        return self.select(
            "SELECT title, critic_score FROM games WHERE critic_score IS NOT NULL "
            "ORDER BY critic_score DESC, title LIMIT ?",
            (limit,)
        )

    def worst_rated(self, limit: int = 5):
        return self.select(
            "SELECT title, critic_score FROM games WHERE critic_score IS NOT NULL "
            "ORDER BY critic_score ASC, title LIMIT ?",
            (limit,)
        )

    def avg_score_by_publisher(self, publisher: str) -> Optional[float]:
        row = self.select(
            "SELECT AVG(critic_score) AS a FROM games WHERE publisher LIKE ? COLLATE NOCASE",
            (self._like(publisher),)
        )
        return row[0]["a"] if row and row[0]["a"] is not None else None

    def best_by_genre(self, genre: str):
        return self.select(
            "SELECT title, critic_score FROM games WHERE genre LIKE ? COLLATE NOCASE "
            "AND critic_score IS NOT NULL ORDER BY critic_score DESC, title LIMIT 1",
            (self._like(genre),)
        )

    def recommend_by_genre(self, genre: str):
        # Prefer higher scored titles if score exists, otherwise random.
        rows = self.select(
            "SELECT title FROM games WHERE genre LIKE ? COLLATE NOCASE AND critic_score IS NOT NULL "
            "ORDER BY critic_score DESC, RANDOM() LIMIT 1",
            (self._like(genre),)
        )
        if rows:
            return rows
        return self.select(
            "SELECT title FROM games WHERE genre LIKE ? COLLATE NOCASE ORDER BY RANDOM() LIMIT 1",
            (self._like(genre),)
        )

    # --- Random / lists ---
    def random_game(self):
        return self.select("SELECT title FROM games ORDER BY RANDOM() LIMIT 1")

    def random_by_publisher(self, publisher: str):
        return self.select(
            "SELECT title FROM games WHERE publisher LIKE ? COLLATE NOCASE ORDER BY RANDOM() LIMIT 1",
            (self._like(publisher),)
        )

    def publisher_list(self, limit: int = 50):
        return self.select(
            "SELECT DISTINCT publisher FROM games WHERE publisher IS NOT NULL ORDER BY publisher LIMIT ?",
            (limit,)
        )

    def console_list(self, limit: int = 50):
        return self.select(
            "SELECT DISTINCT console FROM games WHERE console IS NOT NULL ORDER BY console LIMIT ?",
            (limit,)
        )

    def genre_list(self, limit: int = 50):
        return self.select(
            "SELECT DISTINCT genre FROM games WHERE genre IS NOT NULL ORDER BY genre LIMIT ?",
            (limit,)
        )

    # --- Sales ---
    def top_sales(self, limit: int = 5):
        return self.select(
            "SELECT title, total_sales FROM games WHERE total_sales IS NOT NULL "
            "ORDER BY total_sales DESC, title LIMIT ?",
            (limit,)
        )

    def sales_by_console(self, console: str, limit: int = 10):
        return self.select(
            "SELECT title, total_sales FROM games WHERE console LIKE ? COLLATE NOCASE "
            "AND total_sales IS NOT NULL ORDER BY total_sales DESC, title LIMIT ?",
            (self._like(console), limit)
        )
