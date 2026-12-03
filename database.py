"""
database.py - SQLite Database Layer for FoodWise

Handles database initialization, schema creation, input validation,
CRUD operations for food tracking and surplus donations, automatic
expiry synchronization, and demo/sample dataset management.
"""

from __future__ import annotations

from contextlib import contextmanager
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator, Optional

import pandas as pd

# Paths and constants
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "foodwise.db"

FOOD_CATEGORIES = ["Rice", "Vegetables", "Bread", "Dairy", "Other"]

STORAGE_CONDITIONS = [
    "Hot Holding (>60°C)",
    "Refrigerated (0–4°C)",
    "Room Temperature (Cool & Dry)",
    "Frozen (-18°C)",
]

DONATION_STATUSES = ["Available", "Claimed", "Completed", "Expired"]

DATETIME_FORMAT = "%Y-%m-%d %H:%M"
DATE_FORMAT = "%Y-%m-%d"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with Row factory enabled and close it on exit."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create database tables if they do not exist and seed initial demo data once."""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS food_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                food_name TEXT NOT NULL,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                prepared_quantity REAL NOT NULL,
                consumed_quantity REAL NOT NULL,
                wasted_quantity REAL NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                food_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                category TEXT NOT NULL,
                provider_name TEXT NOT NULL,
                pickup_location TEXT NOT NULL,
                preparation_datetime TEXT NOT NULL,
                pickup_deadline TEXT NOT NULL,
                storage_condition TEXT NOT NULL,
                allergen_information TEXT NOT NULL,
                contact_person TEXT,
                contact_mobile TEXT,
                status TEXT NOT NULL DEFAULT 'Available',
                recipient_name TEXT,
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                claimed_at TEXT
            )
            """
        )

        # Safe schema migration for existing databases without touching existing records
        existing_donation_cols = {
            r["name"]
            for r in cursor.execute("PRAGMA table_info(donations)").fetchall()
        }
        if "contact_person" not in existing_donation_cols:
            cursor.execute("ALTER TABLE donations ADD COLUMN contact_person TEXT")
        if "contact_mobile" not in existing_donation_cols:
            cursor.execute("ALTER TABLE donations ADD COLUMN contact_mobile TEXT")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS app_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )

        # Seed demo data only on first initialization
        row = cursor.execute(
            "SELECT value FROM app_metadata WHERE key = 'demo_seeded'"
        ).fetchone()

        if row is None:
            _insert_demo_data(conn)
            cursor.execute(
                "INSERT OR REPLACE INTO app_metadata (key, value) VALUES ('demo_seeded', '1')"
            )
        else:
            # Backfill sample contact info ONLY on preloaded demo rows if missing after upgrade
            _backfill_demo_contacts(conn)
        conn.commit()


def _insert_demo_data(conn: sqlite3.Connection) -> None:
    """
    Insert clearly labeled sample/demo records into SQLite.

    Note: All preloaded records carry is_demo = 1.
    No fake donation claims or completed claims are generated.
    """
    now = datetime.now()
    today = now.date()
    created_ts = now.strftime("%Y-%m-%d %H:%M:%S")

    # 12 distinct days of realistic hostel/canteen food records (20 entries)
    # Spanning 3 weeks/2 months edge where applicable, giving >7 days for SMA prediction
    sample_food_rows = [
        # (days_ago, food_name, category, prepared_kg, consumed_kg, wasted_kg)
        (28, "Steamed Basmati Rice", "Rice", 42.0, 36.5, 2.5),
        (26, "Mixed Vegetable Curry", "Vegetables", 30.0, 26.0, 2.0),
        (24, "Whole Wheat Roti", "Bread", 25.0, 22.5, 1.5),
        (21, "Curd & Buttermilk", "Dairy", 18.0, 15.0, 1.5),
        (18, "Vegetable Pulao", "Rice", 45.0, 38.0, 3.0),
        (14, "Steamed Basmati Rice", "Rice", 50.0, 42.0, 3.5),
        (13, "Aloo Gobhi Sabzi", "Vegetables", 32.0, 27.5, 2.0),
        (12, "Whole Wheat Roti", "Bread", 28.0, 24.5, 1.8),
        (11, "Paneer Butter Masala", "Dairy", 24.0, 21.0, 1.2),
        (10, "Dal Tadka", "Other", 35.0, 30.0, 2.2),
        (9, "Jeera Rice", "Rice", 46.0, 39.5, 2.8),
        (8, "Mixed Vegetable Curry", "Vegetables", 34.0, 29.0, 2.5),
        (7, "Sandwich Bread Loaves", "Bread", 20.0, 16.5, 1.5),
        (6, "Steamed Basmati Rice", "Rice", 48.0, 41.0, 3.2),
        (5, "Palak Paneer", "Dairy", 22.0, 19.0, 1.0),
        (4, "Boiled Chickpea Salad", "Vegetables", 18.0, 14.5, 1.5),
        (3, "Whole Wheat Roti", "Bread", 30.0, 26.0, 1.8),
        (2, "Vegetable Biryani", "Rice", 52.0, 44.0, 3.6),
        (1, "Dal Fry", "Other", 36.0, 31.5, 1.9),
        (1, "Curd Rice", "Dairy", 20.0, 17.0, 1.2),
    ]

    cursor = conn.cursor()
    for days_ago, name, cat, prep, cons, waste in sample_food_rows:
        record_date = (today - timedelta(days=days_ago)).strftime(DATE_FORMAT)
        cursor.execute(
            """
            INSERT INTO food_records (
                food_name, date, category, prepared_quantity,
                consumed_quantity, wasted_quantity, is_demo, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (name, record_date, cat, prep, cons, waste, created_ts),
        )

    # Sample donations: strictly Available (or 1 Expired to test expiry logic).
    # Zero fake Claimed or Completed records.
    sample_donations = [
        (
            "Vegetable Biryani (Surplus Batch)",
            8.5,
            "Rice",
            "North Campus Hostel Mess",
            "Block B Dining Hall, Main Campus",
            (now - timedelta(hours=1)).strftime(DATETIME_FORMAT),
            (now + timedelta(hours=5)).strftime(DATETIME_FORMAT),
            "Hot Holding (>60°C)",
            "Contains trace nuts (cashews); prepared in facility handling dairy",
            "Ramesh Sharma",
            "+91 9876543210",
            "Available",
        ),
        (
            "Fresh Whole Wheat Rotis",
            5.0,
            "Bread",
            "Central University Canteen",
            "Student Activity Center, Gate 2",
            (now - timedelta(hours=2)).strftime(DATETIME_FORMAT),
            (now + timedelta(hours=4)).strftime(DATETIME_FORMAT),
            "Room Temperature (Cool & Dry)",
            "Contains Gluten (Wheat)",
            "Anita Verma",
            "+91 9811223344",
            "Available",
        ),
        (
            "Mixed Seasonal Vegetable Curry",
            6.5,
            "Vegetables",
            "GreenLeaf Campus Bistro",
            "Tech Park Cafeteria, Ground Floor",
            (now - timedelta(minutes=45)).strftime(DATETIME_FORMAT),
            (now + timedelta(hours=6)).strftime(DATETIME_FORMAT),
            "Hot Holding (>60°C)",
            "None declared (cooked in sunflower oil)",
            "Vikram Patel",
            "+91 9822334455",
            "Available",
        ),
        (
            "Sealed Plain Curd Packs",
            4.0,
            "Dairy",
            "Sunrise Mess & Catering",
            "Hostel 4 Kitchen Counter",
            (now - timedelta(hours=3)).strftime(DATETIME_FORMAT),
            (now + timedelta(hours=10)).strftime(DATETIME_FORMAT),
            "Refrigerated (0–4°C)",
            "Contains Milk / Dairy",
            "Sunita Nair",
            "+91 9833445566",
            "Available",
        ),
        (
            "Morning Idli & Sambar Batch",
            3.5,
            "Other",
            "South Wing Canteen",
            "Academic Block C, Pantry 1",
            (now - timedelta(hours=10)).strftime(DATETIME_FORMAT),
            (now - timedelta(hours=2)).strftime(DATETIME_FORMAT),
            "Room Temperature (Cool & Dry)",
            "Contains Mustard Seeds",
            "Karthik Iyer",
            "+91 9844556677",
            "Expired",
        ),
    ]

    for (
        food_name,
        qty,
        cat,
        provider,
        location,
        prep_dt,
        deadline_dt,
        storage,
        allergens,
        contact_person,
        contact_mobile,
        status,
    ) in sample_donations:
        cursor.execute(
            """
            INSERT INTO donations (
                food_name, quantity, category, provider_name, pickup_location,
                preparation_datetime, pickup_deadline, storage_condition,
                allergen_information, contact_person, contact_mobile,
                status, recipient_name, is_demo, created_at, claimed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 1, ?, NULL)
            """,
            (
                food_name,
                qty,
                cat,
                provider,
                location,
                prep_dt,
                deadline_dt,
                storage,
                allergens,
                contact_person,
                contact_mobile,
                status,
                created_ts,
            ),
        )


def _backfill_demo_contacts(conn: sqlite3.Connection) -> None:
    """Populate sample contact details on existing demo donations if null."""
    demo_contacts = {
        "North Campus Hostel Mess": ("Ramesh Sharma", "+91 9876543210"),
        "Central University Canteen": ("Anita Verma", "+91 9811223344"),
        "GreenLeaf Campus Bistro": ("Vikram Patel", "+91 9822334455"),
        "Sunrise Mess & Catering": ("Sunita Nair", "+91 9833445566"),
        "South Wing Canteen": ("Karthik Iyer", "+91 9844556677"),
    }
    cursor = conn.cursor()
    for provider, (person, mobile) in demo_contacts.items():
        cursor.execute(
            """
            UPDATE donations
            SET contact_person = ?, contact_mobile = ?
            WHERE is_demo = 1 AND provider_name = ?
              AND (contact_person IS NULL OR contact_mobile IS NULL)
            """,
            (person, mobile, provider),
        )


def reset_demo_data() -> None:
    """
    Reset ONLY sample/demo records (is_demo = 1) back to the clean initial sample state.
    All user-entered real records (is_demo = 0) are preserved untouched.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM food_records WHERE is_demo = 1")
        cursor.execute("DELETE FROM donations WHERE is_demo = 1")
        _insert_demo_data(conn)
        cursor.execute(
            "INSERT OR REPLACE INTO app_metadata (key, value) VALUES ('demo_seeded', '1')"
        )
        conn.commit()


def clear_demo_data() -> None:
    """Remove all sample/demo records (is_demo = 1) while preserving real records."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM food_records WHERE is_demo = 1")
        cursor.execute("DELETE FROM donations WHERE is_demo = 1")
        conn.commit()


# ---------------------------------------------------------------------------
# Validation Helpers
# ---------------------------------------------------------------------------


def validate_food_record(
    food_name: str,
    prepared_qty: float,
    consumed_qty: float,
    wasted_qty: float,
) -> tuple[bool, str]:
    """Validate food preparation, consumption, and waste quantities."""
    if not food_name or not food_name.strip():
        return False, "Food item name cannot be empty."

    if prepared_qty < 0 or consumed_qty < 0 or wasted_qty < 0:
        return False, "Quantities cannot be negative."

    if prepared_qty == 0:
        return False, "Prepared quantity must be greater than 0 kg."

    if round(consumed_qty, 4) > round(prepared_qty, 4):
        return (
            False,
            f"Consumed quantity ({consumed_qty:.2f} kg) cannot exceed prepared quantity ({prepared_qty:.2f} kg).",
        )

    leftover_qty = round(prepared_qty - consumed_qty, 4)
    if round(wasted_qty, 4) > leftover_qty:
        return (
            False,
            f"Wasted quantity ({wasted_qty:.2f} kg) cannot exceed leftover quantity ({leftover_qty:.2f} kg).",
        )

    return True, ""


def validate_donation(
    food_name: str,
    quantity: float,
    provider_name: str,
    pickup_location: str,
    preparation_dt: datetime,
    pickup_deadline: datetime,
    allergen_info: str,
    safety_confirmed: bool,
    contact_person: str = "",
    contact_mobile: str = "",
) -> tuple[bool, str]:
    """Validate surplus food donation fields before publishing."""
    if not food_name or not food_name.strip():
        return False, "Food name is required."
    if quantity <= 0:
        return False, "Available quantity must be greater than 0 kg."
    if not provider_name or not provider_name.strip():
        return False, "Provider name is required."
    if not pickup_location or not pickup_location.strip():
        return False, "Pickup location is required."
    if not contact_person or not contact_person.strip():
        return False, "Contact person's name is required."
    cleaned_mobile = re.sub(r"[\s\-()]+", "", contact_mobile.strip()) if contact_mobile else ""
    digits_only = re.sub(r"\D", "", cleaned_mobile)
    if not cleaned_mobile or not re.fullmatch(r"\+?\d{7,15}", cleaned_mobile) or len(digits_only) < 7:
        return False, "Please enter a valid mobile number (7 to 15 digits, optional leading '+')."
    if not allergen_info or not allergen_info.strip():
        return False, "Please provide allergen information (enter 'None declared' if none)."
    if pickup_deadline <= preparation_dt:
        return False, "Pickup deadline must be later than the preparation date and time."
    if pickup_deadline <= datetime.now():
        return False, "Pickup deadline must be in the future."
    if not safety_confirmed:
        return (
            False,
            "You must confirm that the food has been checked and is suitable for donation.",
        )
    return True, ""


# ---------------------------------------------------------------------------
# Food Records CRUD
# ---------------------------------------------------------------------------


def add_food_record(
    food_name: str,
    record_date: str,
    category: str,
    prepared_qty: float,
    consumed_qty: float,
    wasted_qty: float,
    is_demo: bool = False,
) -> tuple[bool, str]:
    """Validate and insert a new food tracking record into SQLite."""
    valid, err = validate_food_record(food_name, prepared_qty, consumed_qty, wasted_qty)
    if not valid:
        return False, err

    created_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO food_records (
                food_name, date, category, prepared_quantity,
                consumed_quantity, wasted_quantity, is_demo, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                food_name.strip(),
                record_date,
                category,
                round(float(prepared_qty), 3),
                round(float(consumed_qty), 3),
                round(float(wasted_qty), 3),
                1 if is_demo else 0,
                created_ts,
            ),
        )
        conn.commit()
    return True, "Food record saved successfully."


def update_food_record(
    record_id: int,
    food_name: str,
    record_date: str,
    category: str,
    prepared_qty: float,
    consumed_qty: float,
    wasted_qty: float,
) -> tuple[bool, str]:
    """Validate and update an existing food tracking record."""
    valid, err = validate_food_record(food_name, prepared_qty, consumed_qty, wasted_qty)
    if not valid:
        return False, err

    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE food_records
            SET food_name = ?, date = ?, category = ?,
                prepared_quantity = ?, consumed_quantity = ?, wasted_quantity = ?
            WHERE id = ?
            """,
            (
                food_name.strip(),
                record_date,
                category,
                round(float(prepared_qty), 3),
                round(float(consumed_qty), 3),
                round(float(wasted_qty), 3),
                record_id,
            ),
        )
        conn.commit()
        if cur.rowcount == 0:
            return False, "Record not found."
    return True, "Food record updated successfully."


def delete_food_record(record_id: int) -> bool:
    """Delete a food record by ID."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM food_records WHERE id = ?", (record_id,))
        conn.commit()
        return cur.rowcount > 0


def get_food_records(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[list[str]] = None,
    data_scope: str = "all",
    search_query: str = "",
) -> pd.DataFrame:
    """
    Fetch food records as a Pandas DataFrame with calculated leftover_quantity
    and human-readable Record Type ('Sample (Demo)' or 'Real').

    data_scope: 'all' | 'real' | 'demo'
    """
    query = "SELECT * FROM food_records WHERE 1=1"
    params: list = []

    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    if categories:
        placeholders = ",".join("?" for _ in categories)
        query += f" AND category IN ({placeholders})"
        params.extend(categories)
    if data_scope == "real":
        query += " AND is_demo = 0"
    elif data_scope == "demo":
        query += " AND is_demo = 1"
    if search_query and search_query.strip():
        query += " AND LOWER(food_name) LIKE ?"
        params.append(f"%{search_query.strip().lower()}%")

    query += " ORDER BY date DESC, id DESC"

    with get_connection() as conn:
        df = pd.read_sql_query(query, conn, params=params)

    if df.empty:
        return pd.DataFrame(
            columns=[
                "id",
                "food_name",
                "date",
                "category",
                "prepared_quantity",
                "consumed_quantity",
                "leftover_quantity",
                "wasted_quantity",
                "is_demo",
                "record_type",
                "created_at",
            ]
        )

    df["leftover_quantity"] = (df["prepared_quantity"] - df["consumed_quantity"]).round(3)
    df["record_type"] = df["is_demo"].map({1: "Sample (Demo)", 0: "Real"})
    return df


# ---------------------------------------------------------------------------
# Donations CRUD & Expiry Management
# ---------------------------------------------------------------------------


def sync_expired_donations() -> int:
    """
    Automatically mark any 'Available' donation whose pickup_deadline has passed
    as 'Expired'. Returns the number of rows updated.
    """
    now_str = datetime.now().strftime(DATETIME_FORMAT)
    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE donations
            SET status = 'Expired'
            WHERE status = 'Available' AND pickup_deadline <= ?
            """,
            (now_str,),
        )
        conn.commit()
        return cur.rowcount


def add_donation(
    food_name: str,
    quantity: float,
    category: str,
    provider_name: str,
    pickup_location: str,
    preparation_dt: datetime,
    pickup_deadline: datetime,
    storage_condition: str,
    allergen_information: str,
    safety_confirmed: bool,
    contact_person: str = "",
    contact_mobile: str = "",
    is_demo: bool = False,
) -> tuple[bool, str]:
    """Validate and publish a new surplus food donation."""
    valid, err = validate_donation(
        food_name,
        quantity,
        provider_name,
        pickup_location,
        preparation_dt,
        pickup_deadline,
        allergen_information,
        safety_confirmed,
        contact_person=contact_person,
        contact_mobile=contact_mobile,
    )
    if not valid:
        return False, err

    created_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO donations (
                food_name, quantity, category, provider_name, pickup_location,
                preparation_datetime, pickup_deadline, storage_condition,
                allergen_information, contact_person, contact_mobile,
                status, recipient_name, is_demo, created_at, claimed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available', NULL, ?, ?, NULL)
            """,
            (
                food_name.strip(),
                round(float(quantity), 3),
                category,
                provider_name.strip(),
                pickup_location.strip(),
                preparation_dt.strftime(DATETIME_FORMAT),
                pickup_deadline.strftime(DATETIME_FORMAT),
                storage_condition,
                allergen_information.strip(),
                contact_person.strip(),
                contact_mobile.strip(),
                1 if is_demo else 0,
                created_ts,
            ),
        )
        conn.commit()
    return True, "Surplus food donation published successfully."


def get_donations(
    status_filter: Optional[list[str]] = None,
    categories: Optional[list[str]] = None,
    food_query: str = "",
    location_query: str = "",
    data_scope: str = "all",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    Synchronize expired donations first, then query donations with optional filters.
    data_scope: 'all' | 'real' | 'demo'
    """
    sync_expired_donations()

    query = "SELECT * FROM donations WHERE 1=1"
    params: list = []

    if status_filter:
        placeholders = ",".join("?" for _ in status_filter)
        query += f" AND status IN ({placeholders})"
        params.extend(status_filter)
    if categories:
        placeholders = ",".join("?" for _ in categories)
        query += f" AND category IN ({placeholders})"
        params.extend(categories)
    if food_query and food_query.strip():
        query += " AND LOWER(food_name) LIKE ?"
        params.append(f"%{food_query.strip().lower()}%")
    if location_query and location_query.strip():
        query += " AND LOWER(pickup_location) LIKE ?"
        params.append(f"%{location_query.strip().lower()}%")
    if data_scope == "real":
        query += " AND is_demo = 0"
    elif data_scope == "demo":
        query += " AND is_demo = 1"
    if start_date:
        query += " AND substr(preparation_datetime, 1, 10) >= ?"
        params.append(start_date)
    if end_date:
        query += " AND substr(preparation_datetime, 1, 10) <= ?"
        params.append(end_date)

    query += " ORDER BY id DESC"

    with get_connection() as conn:
        df = pd.read_sql_query(query, conn, params=params)

    if df.empty:
        return pd.DataFrame(
            columns=[
                "id",
                "food_name",
                "quantity",
                "category",
                "provider_name",
                "pickup_location",
                "preparation_datetime",
                "pickup_deadline",
                "storage_condition",
                "allergen_information",
                "contact_person",
                "contact_mobile",
                "status",
                "recipient_name",
                "is_demo",
                "record_type",
                "created_at",
                "claimed_at",
            ]
        )

    df["record_type"] = df["is_demo"].map({1: "Sample (Demo)", 0: "Real"})
    return df


def claim_donation(donation_id: int, recipient_name: str) -> tuple[bool, str]:
    """
    Atomically claim an available, non-expired donation.
    Ensures claimed or expired donations cannot be claimed.
    """
    if not recipient_name or not recipient_name.strip():
        return False, "Please enter your NGO or Recipient name before claiming."

    sync_expired_donations()
    now_str = datetime.now().strftime(DATETIME_FORMAT)
    claimed_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status, pickup_deadline FROM donations WHERE id = ?",
            (donation_id,),
        ).fetchone()

        if row is None:
            return False, "Donation record not found."
        if row["status"] == "Expired" or row["pickup_deadline"] <= now_str:
            return False, "This donation has expired and can no longer be claimed."
        if row["status"] != "Available":
            return False, f"This donation is already {row['status']} and cannot be claimed again."

        cur = conn.execute(
            """
            UPDATE donations
            SET status = 'Claimed', recipient_name = ?, claimed_at = ?
            WHERE id = ? AND status = 'Available' AND pickup_deadline > ?
            """,
            (recipient_name.strip(), claimed_ts, donation_id, now_str),
        )
        conn.commit()

        if cur.rowcount == 0:
            return False, "Donation could not be claimed (it may have just been claimed or expired)."

    return True, "Donation claimed successfully! Please coordinate pickup before the deadline."


def mark_donation_completed(donation_id: int) -> tuple[bool, str]:
    """Mark a 'Claimed' donation as 'Completed' after successful pickup."""
    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE donations
            SET status = 'Completed'
            WHERE id = ? AND status = 'Claimed'
            """,
            (donation_id,),
        )
        conn.commit()
        if cur.rowcount == 0:
            return False, "Only 'Claimed' donations can be marked as Completed."
    return True, "Donation marked as Completed!"


def get_data_counts() -> dict[str, int]:
    """Return counts of real vs demo records across both tables."""
    sync_expired_donations()
    with get_connection() as conn:
        food_real = conn.execute(
            "SELECT COUNT(*) FROM food_records WHERE is_demo = 0"
        ).fetchone()[0]
        food_demo = conn.execute(
            "SELECT COUNT(*) FROM food_records WHERE is_demo = 1"
        ).fetchone()[0]
        don_real = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE is_demo = 0"
        ).fetchone()[0]
        don_demo = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE is_demo = 1"
        ).fetchone()[0]

    return {
        "food_real": int(food_real),
        "food_demo": int(food_demo),
        "don_real": int(don_real),
        "don_demo": int(don_demo),
    }
