import os
import sqlite3
from pathlib import Path

XP_PER_LEVEL = 500  # Matches dashboard; change to 10 if you want fast level-ups


def get_db_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base_dir = Path(local_app_data) / "CodeG"
    else:
        base_dir = Path.home() / ".codeg"
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir / "codeg.db"


DB_PATH = get_db_path()

AVATARS = [
    {"key": "king", "label": "King", "symbol": "👑"},
    {"key": "eagle", "label": "Eagle", "symbol": "🦅"},
    {"key": "owl", "label": "Owl", "symbol": "🦉"},
    {"key": "phoenix", "label": "Phoenix", "symbol": "🔥"},
    {"key": "wolf", "label": "Wolf", "symbol": "🐺"},
    {"key": "shield", "label": "Shield", "symbol": "🛡️"},
]


def get_avatar_symbol(avatar_key: str) -> str:
    for item in AVATARS:
        if item["key"] == avatar_key:
            return item["symbol"]
    return "👑"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def compute_level(xp: int) -> int:
    return max(1, (max(0, xp) // XP_PER_LEVEL) + 1)


def compute_rank(level: int) -> str:
    if level < 5:
        return "Noob"
    if level < 15:
        return "Intermediate"
    return "Pro"


def _normalize_name(name: str | None) -> str:
    cleaned = (name or "").strip()
    if not cleaned:
        raise ValueError("Player name is required.")
    return cleaned


def init_db(default_player: str | None = None, default_avatar: str = "king"):
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                avatar TEXT NOT NULL DEFAULT 'king',
                xp INTEGER NOT NULL DEFAULT 0,
                missions_solved INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(players)").fetchall()]
        if "avatar" not in cols:
            conn.execute("ALTER TABLE players ADD COLUMN avatar TEXT NOT NULL DEFAULT 'king'")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS solved_missions (
                player_name TEXT NOT NULL,
                mission_id TEXT NOT NULL,
                PRIMARY KEY (player_name, mission_id)
            )
            """
        )

        if default_player and default_player.strip():
            conn.execute(
                """
                INSERT OR IGNORE INTO players (name, avatar, xp, missions_solved)
                VALUES (?, ?, 0, 0)
                """,
                (default_player.strip(), default_avatar),
            )
        conn.commit()


def set_player_avatar(name: str, avatar_key: str):
    clean_name = _normalize_name(name)
    init_db(clean_name, avatar_key)
    with get_connection() as conn:
        conn.execute(
            "UPDATE players SET avatar = ? WHERE name = ?",
            (avatar_key, clean_name),
        )
        conn.commit()


def get_player_stats(name: str) -> dict:
    clean_name = _normalize_name(name)
    init_db(clean_name)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT name, avatar, xp, missions_solved FROM players WHERE name = ?",
            (clean_name,),
        ).fetchone()
        solved_rows = conn.execute(
            "SELECT mission_id FROM solved_missions WHERE player_name = ?",
            (clean_name,),
        ).fetchall()

    if row is None:
        xp = 0
        solved = 0
        avatar = "king"
        display_name = clean_name
    else:
        xp = int(row["xp"])
        solved = int(row["missions_solved"])
        avatar = row["avatar"] or "king"
        display_name = row["name"]

    level = compute_level(xp)
    rank = compute_rank(level)

    return {
        "name": display_name,
        "avatar": avatar,
        "avatar_symbol": get_avatar_symbol(avatar),
        "xp": xp,
        "missions_solved": solved,
        "level": level,
        "rank": rank,
        "xp_into_level": xp % XP_PER_LEVEL,
        "xp_per_level": XP_PER_LEVEL,
        "solved_ids": {r["mission_id"] for r in solved_rows},
    }


def record_mission_solve(name: str, mission_id: str, xp_reward: int = 10) -> dict:
    clean_name = _normalize_name(name)
    init_db(clean_name)
    reward = 10 if xp_reward is None else max(1, int(xp_reward))

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO solved_missions (player_name, mission_id)
            VALUES (?, ?)
            """,
            (clean_name, mission_id),
        )
        first_time_solve = cur.rowcount > 0

        if first_time_solve:
            conn.execute(
                """
                UPDATE players
                SET xp = xp + ?, missions_solved = missions_solved + 1
                WHERE name = ?
                """,
                (reward, clean_name),
            )
            xp_added = reward
        else:
            xp_added = 0
        conn.commit()

    stats = get_player_stats(clean_name)
    stats["first_time_solve"] = first_time_solve
    stats["xp_added"] = xp_added
    return stats