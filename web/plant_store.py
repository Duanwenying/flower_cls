"""SQLite storage for the local plant archive and watering reminders."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "plants.db"
DB_PATH = Path(
    os.getenv("PLANTS_DB_PATH", str(DEFAULT_DB_PATH))
).expanduser()


def utc_now():
    """Return the current UTC time without sub-second noise."""
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(value):
    """Serialize a datetime as a UTC ISO-8601 string."""
    return value.astimezone(timezone.utc).isoformat()


def parse_datetime(value):
    """Parse an ISO datetime; naive input is interpreted as local time."""
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed.astimezone(timezone.utc).replace(microsecond=0)


def get_connection():
    """Create a new SQLite connection for the current request."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def database_connection():
    """Commit or roll back a connection and always close it."""
    connection = get_connection()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def ensure_column(connection, table_name, column_name, definition):
    """Add a missing column so existing local databases migrate in place."""
    columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table_name})")
    }
    if column_name not in columns:
        connection.execute(
            f"ALTER TABLE {table_name} ADD COLUMN "
            f"{column_name} {definition}"
        )


def initialize_database():
    """Create the plant and watering-history tables when absent."""
    with database_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS plants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flower_name TEXT NOT NULL,
                nickname TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                added_at TEXT NOT NULL,
                last_watering_at TEXT NOT NULL,
                watering_cycle_days INTEGER NOT NULL
                    CHECK (watering_cycle_days BETWEEN 1 AND 365),
                image BLOB,
                image_mime TEXT NOT NULL DEFAULT 'image/jpeg',
                culture_type TEXT NOT NULL DEFAULT 'soil'
                    CHECK (culture_type IN ('soil', 'hydroponic')),
                remind_time TEXT NOT NULL DEFAULT '08:00',
                status TEXT NOT NULL DEFAULT 'alive'
                    CHECK (status IN ('alive', 'archived'))
            );

            CREATE TABLE IF NOT EXISTS watering_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plant_id INTEGER NOT NULL,
                watered_at TEXT NOT NULL,
                care_type TEXT NOT NULL DEFAULT 'watering',
                note TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (plant_id)
                    REFERENCES plants(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS growth_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plant_id INTEGER NOT NULL,
                recorded_at TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                image BLOB,
                image_mime TEXT NOT NULL DEFAULT 'image/jpeg',
                FOREIGN KEY (plant_id)
                    REFERENCES plants(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_plants_status
                ON plants(status);
            CREATE INDEX IF NOT EXISTS idx_watering_logs_plant
                ON watering_logs(plant_id, watered_at DESC);
            CREATE INDEX IF NOT EXISTS idx_growth_records_plant
                ON growth_records(plant_id, recorded_at DESC);
            """
        )
        ensure_column(
            connection,
            "plants",
            "culture_type",
            "TEXT NOT NULL DEFAULT 'soil'",
        )
        ensure_column(
            connection,
            "plants",
            "remind_time",
            "TEXT NOT NULL DEFAULT '08:00'",
        )
        ensure_column(
            connection,
            "watering_logs",
            "care_type",
            "TEXT NOT NULL DEFAULT 'watering'",
        )


def serialize_plant(row, now=None):
    """Convert a database row into API data with reminder metadata."""
    now = now or utc_now()
    last_watering = parse_datetime(row["last_watering_at"])
    next_watering = last_watering + timedelta(
        days=int(row["watering_cycle_days"])
    )
    seconds_left = (next_watering - now).total_seconds()
    days_left = seconds_left / 86400

    if seconds_left <= 0:
        reminder_state = "overdue"
    elif days_left <= 3:
        reminder_state = "due_soon"
    else:
        reminder_state = "healthy"

    return {
        "id": row["id"],
        "flower_name": row["flower_name"],
        "nickname": row["nickname"],
        "location": row["location"],
        "added_at": row["added_at"],
        "last_watering_at": row["last_watering_at"],
        "watering_cycle_days": int(row["watering_cycle_days"]),
        "culture_type": row["culture_type"],
        "remind_time": row["remind_time"],
        "care_action": (
            "换水"
            if row["culture_type"] == "hydroponic"
            else "浇水"
        ),
        "status": row["status"],
        "has_image": bool(row["has_image"]),
        "image_url": (
            f"/plants/{row['id']}/image"
            if row["has_image"]
            else None
        ),
        "next_watering_at": to_iso(next_watering),
        "days_until_watering": round(days_left, 2),
        "reminder_state": reminder_state,
    }


PLANT_SELECT = """
    SELECT
        id,
        flower_name,
        nickname,
        location,
        added_at,
        last_watering_at,
        watering_cycle_days,
        culture_type,
        remind_time,
        status,
        CASE WHEN image IS NOT NULL THEN 1 ELSE 0 END AS has_image
    FROM plants
"""


def list_plants(status=None):
    """Return plants ordered by newest addition first."""
    query = PLANT_SELECT
    params = ()
    if status:
        query += " WHERE status = ?"
        params = (status,)
    query += " ORDER BY added_at DESC, id DESC"

    now = utc_now()
    with database_connection() as connection:
        rows = connection.execute(query, params).fetchall()
    return [serialize_plant(row, now) for row in rows]


def get_plant(plant_id):
    """Return one plant without loading its image BLOB."""
    with database_connection() as connection:
        row = connection.execute(
            f"{PLANT_SELECT} WHERE id = ?",
            (plant_id,),
        ).fetchone()
    return serialize_plant(row) if row else None


def create_plant(
    flower_name,
    nickname,
    location,
    last_watering_at,
    watering_cycle_days,
    image_bytes=None,
    image_mime="image/jpeg",
    culture_type="soil",
    remind_time="08:00",
):
    """Insert one plant and its initial watering record."""
    now = utc_now()
    last_watering = last_watering_at or now
    added_at = to_iso(now)
    watered_at = to_iso(last_watering)

    with database_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO plants (
                flower_name,
                nickname,
                location,
                added_at,
                last_watering_at,
                watering_cycle_days,
                image,
                image_mime,
                culture_type,
                remind_time,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'alive')
            """,
            (
                flower_name,
                nickname,
                location,
                added_at,
                watered_at,
                watering_cycle_days,
                image_bytes,
                image_mime,
                culture_type,
                remind_time,
            ),
        )
        plant_id = cursor.lastrowid
        initial_care_type = (
            "change_water"
            if culture_type == "hydroponic"
            else "watering"
        )
        connection.execute(
            """
            INSERT INTO watering_logs (
                plant_id,
                watered_at,
                care_type,
                note
            )
            VALUES (?, ?, ?, ?)
            """,
            (plant_id, watered_at, initial_care_type, "初始记录"),
        )
    return get_plant(plant_id)


def get_plant_image(plant_id):
    """Return image bytes and MIME type for one plant."""
    with database_connection() as connection:
        row = connection.execute(
            "SELECT image, image_mime FROM plants WHERE id = ?",
            (plant_id,),
        ).fetchone()
    if not row or row["image"] is None:
        return None, None
    return bytes(row["image"]), row["image_mime"]


def get_watering_logs(plant_id):
    """Return watering history for one plant, newest first."""
    with database_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, plant_id, watered_at, care_type, note
            FROM watering_logs
            WHERE plant_id = ?
            ORDER BY watered_at DESC, id DESC
            """,
            (plant_id,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "plant_id": row["plant_id"],
            "watered_at": row["watered_at"],
            "care_type": row["care_type"],
            "note": row["note"],
        }
        for row in rows
    ]


def record_care(
    plant_id,
    care_type="watering",
    note="",
    cared_at=None,
):
    """Append a care record; water-related actions refresh reminders."""
    cared_at = cared_at or utc_now()
    cared_iso = to_iso(cared_at)
    refreshes_reminder = care_type in ("watering", "change_water")
    with database_connection() as connection:
        exists = connection.execute(
            "SELECT 1 FROM plants WHERE id = ?",
            (plant_id,),
        ).fetchone()
        if not exists:
            return None
        if refreshes_reminder:
            connection.execute(
                """
                UPDATE plants
                SET last_watering_at = ?
                WHERE id = ?
                """,
                (cared_iso, plant_id),
            )
        connection.execute(
            """
            INSERT INTO watering_logs (
                plant_id,
                watered_at,
                care_type,
                note
            )
            VALUES (?, ?, ?, ?)
            """,
            (plant_id, cared_iso, care_type, note),
        )
    return get_plant(plant_id)


def record_watering(plant_id, note="", watered_at=None):
    """Backward-compatible watering check-in."""
    plant = get_plant(plant_id)
    if not plant:
        return None
    care_type = (
        "change_water"
        if plant["culture_type"] == "hydroponic"
        else "watering"
    )
    return record_care(
        plant_id,
        care_type=care_type,
        note=note,
        cared_at=watered_at,
    )


def get_growth_records(plant_id):
    """Return growth diary entries without loading image BLOBs."""
    with database_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                plant_id,
                recorded_at,
                note,
                CASE WHEN image IS NOT NULL THEN 1 ELSE 0 END
                    AS has_image
            FROM growth_records
            WHERE plant_id = ?
            ORDER BY recorded_at DESC, id DESC
            """,
            (plant_id,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "plant_id": row["plant_id"],
            "recorded_at": row["recorded_at"],
            "note": row["note"],
            "has_image": bool(row["has_image"]),
            "image_url": (
                f"/plants/{plant_id}/growth/{row['id']}/image"
                if row["has_image"]
                else None
            ),
        }
        for row in rows
    ]


def create_growth_record(
    plant_id,
    recorded_at,
    note="",
    image_bytes=None,
    image_mime="image/jpeg",
):
    """Insert one photo/text growth diary entry."""
    with database_connection() as connection:
        exists = connection.execute(
            "SELECT 1 FROM plants WHERE id = ?",
            (plant_id,),
        ).fetchone()
        if not exists:
            return None
        cursor = connection.execute(
            """
            INSERT INTO growth_records (
                plant_id,
                recorded_at,
                note,
                image,
                image_mime
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                plant_id,
                to_iso(recorded_at),
                note,
                image_bytes,
                image_mime,
            ),
        )
        record_id = cursor.lastrowid
    return next(
        (
            item
            for item in get_growth_records(plant_id)
            if item["id"] == record_id
        ),
        None,
    )


def get_growth_image(record_id):
    """Return stored growth photo bytes and MIME type."""
    with database_connection() as connection:
        row = connection.execute(
            """
            SELECT image, image_mime
            FROM growth_records
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()
    if not row or row["image"] is None:
        return None, None
    return bytes(row["image"]), row["image_mime"]


def update_plant_settings(
    plant_id,
    nickname,
    location,
    watering_cycle_days,
    culture_type,
    remind_time,
):
    """Update editable plant profile and reminder settings."""
    with database_connection() as connection:
        updated = connection.execute(
            """
            UPDATE plants
            SET
                nickname = ?,
                location = ?,
                watering_cycle_days = ?,
                culture_type = ?,
                remind_time = ?
            WHERE id = ?
            """,
            (
                nickname,
                location,
                watering_cycle_days,
                culture_type,
                remind_time,
                plant_id,
            ),
        )
        if updated.rowcount == 0:
            return None
    return get_plant(plant_id)


def set_plant_status(plant_id, status):
    """Move a plant between alive and archived state."""
    with database_connection() as connection:
        updated = connection.execute(
            "UPDATE plants SET status = ? WHERE id = ?",
            (status, plant_id),
        )
        if updated.rowcount == 0:
            return None
    return get_plant(plant_id)


def get_reminders(within_days=3):
    """Return overdue plants and plants due within the requested window."""
    now = utc_now()
    with database_connection() as connection:
        rows = connection.execute(
            f"{PLANT_SELECT} WHERE status = 'alive'"
        ).fetchall()
    plants = [serialize_plant(row, now) for row in rows]
    overdue = [
        plant for plant in plants
        if plant["reminder_state"] == "overdue"
    ]
    within_days_seconds = within_days * 86400
    due_soon = [
        plant for plant in plants
        if 0
        < (
            parse_datetime(plant["next_watering_at"]) - now
        ).total_seconds()
        <= within_days_seconds
    ]
    overdue.sort(key=lambda item: item["next_watering_at"])
    due_soon.sort(key=lambda item: item["next_watering_at"])
    return {
        "generated_at": to_iso(now),
        "within_days": within_days,
        "overdue": overdue,
        "due_soon": due_soon,
    }


initialize_database()
