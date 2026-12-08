import os
import csv
import io
import hmac
import json
import uuid
import html
import hashlib
import sqlite3
import threading
import traceback
from datetime import datetime, timezone, timedelta
from urllib.parse import parse_qs, quote
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "5000"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("ORDERS_DB_PATH", os.path.join(BASE_DIR, "orders.db"))
BACKUP_JSONL_PATH = os.environ.get(
    "ORDERS_BACKUP_PATH",
    os.path.join(os.path.dirname(DB_PATH) or BASE_DIR, "orders_backup.jsonl"),
)

DEFAULT_STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "coffee1234")
STAFF_TOKEN_SECRET = os.environ.get("STAFF_TOKEN_SECRET", uuid.uuid4().hex)

DEFAULT_SETTINGS = {
    "shop_name": "ROBO COFFEE",
    "shop_address": "123 Coffee Rd., Barista Subdistrict Caffeine District, Bangkok 10110",
    "shop_phone": "02-999-8888",
    "promptpay_id": "0812345678",
    "bank_name": "กสิกรไทย",
    "bank_account_number": "1234567890",
    "bank_account_name": "ROBO COFFEE",
    "table_count": 20,
    "temp_hot_add": 0,
    "temp_iced_add": 5,
    "temp_frappe_add": 15,
    "calendar_era": "BE",
    "time_format": "24h",
    "tz_offset_minutes": 420,
    "menu": [
        {"name": "Espresso", "price": 45, "active": True},
        {"name": "Americano", "price": 50, "active": True},
        {"name": "Latte", "price": 60, "active": True},
        {"name": "Cappuccino", "price": 60, "active": True},
        {"name": "Mocha", "price": 65, "active": True},
        {"name": "Caramel Macchiato", "price": 70, "active": True},
        {"name": "Flat White", "price": 65, "active": True},
        {"name": "Dirty Coffee", "price": 75, "active": True},
    ],
}

SWEET_OPTIONS = [
    "หวานปกติ",
    "หวานน้อย",
    "ไม่หวาน",
]

TEMP_EN_MAP = {
    "ร้อน": "Hot",
    "เย็น": "Iced",
    "ปั่น": "Frappe",
    "Hot": "Hot",
    "Iced": "Iced",
    "Frappe": "Frappe",
}

SWEET_EN_MAP = {
    "หวานปกติ": "Normal Sweet",
    "หวานน้อย": "Less Sweet",
    "ไม่หวาน": "Unsweetened",
    "Normal Sweet": "Normal Sweet",
    "Less Sweet": "Less Sweet",
    "Unsweetened": "Unsweetened",
}

TEMP_TH_MAP = {
    "Hot": "ร้อน",
    "Iced": "เย็น",
    "Frappe": "ปั่น",
    "ร้อน": "ร้อน",
    "เย็น": "เย็น",
    "ปั่น": "ปั่น",
}

SWEET_TH_MAP = {
    "Normal Sweet": "หวานปกติ",
    "Less Sweet": "หวานน้อย",
    "Unsweetened": "ไม่หวาน",
    "หวานปกติ": "หวานปกติ",
    "หวานน้อย": "หวานน้อย",
    "ไม่หวาน": "ไม่หวาน",
}

DB_LOCK = threading.Lock()

COFFEE_BEANS_BG_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140" viewBox="0 0 140 140">'
    '<g opacity="0.16" fill="#6f4e37">'
    '<g transform="translate(32,34) rotate(-28)">'
    '<ellipse cx="0" cy="0" rx="14" ry="20"/>'
    '<path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    '</g>'
    '<g transform="translate(102,42) rotate(32)">'
    '<ellipse cx="0" cy="0" rx="13" ry="19" fill="#5c3d28"/>'
    '<path d="M0 -17 C-3.5 -6, 3.5 6, 0 17" stroke="#fffaf5" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
    '</g>'
    '<g transform="translate(68,96) rotate(-14)">'
    '<ellipse cx="0" cy="0" rx="14" ry="20" fill="#7f5539"/>'
    '<path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    '</g>'
    '<g transform="translate(116,112) rotate(48)">'
    '<ellipse cx="0" cy="0" rx="11" ry="16" fill="#432818"/>'
    '<path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/>'
    '</g>'
    '<g transform="translate(18,116) rotate(22)">'
    '<ellipse cx="0" cy="0" rx="11" ry="16" fill="#6f4e37"/>'
    '<path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/>'
    '</g>'
    '</g>'
    '</svg>'
)
COFFEE_BEANS_BG_DATA_URI = f"data:image/svg+xml;utf8,{quote(COFFEE_BEANS_BG_SVG)}"

BANNER_COFFEE_SVG = """
<svg viewBox="0 0 460 112" width="100%" height="106" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Robotic Coffee Bar Banner">
  <defs>
    <linearGradient id="coffeeBannerBg" x1="0" y1="0" x2="460" y2="112" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f3e5d8"/>
      <stop offset="55%" stop-color="#e6ccb2"/>
      <stop offset="100%" stop-color="#ddb892"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="460" height="112" rx="12" fill="url(#coffeeBannerBg)"/>
  <circle cx="54" cy="24" r="24" fill="#b08968" fill-opacity="0.25"/>
  <circle cx="406" cy="86" r="30" fill="#7f5539" fill-opacity="0.22"/>
  <rect x="18" y="92" width="424" height="6" rx="3" fill="#432818" fill-opacity="0.22"/>
  <path d="M24 94 H436" stroke="#432818" stroke-width="2.5" stroke-linecap="round"/>

  <rect x="74" y="26" width="66" height="66" rx="10" fill="#fffaf5" stroke="#432818" stroke-width="2.2"/>
  <rect x="81" y="33" width="52" height="12" rx="4" fill="#ede0d4" stroke="#7f5539" stroke-width="1.4"/>
  <circle cx="92" cy="39" r="2.8" fill="#6f4e37"/>
  <circle cx="105" cy="39" r="2.8" fill="#432818"/>
  <rect x="116" y="36.5" width="8" height="5" rx="1.2" fill="#b08968"/>
  <rect x="95" y="53" width="24" height="5" rx="2" fill="#432818"/>
  <path d="M107 58 V70" stroke="#7f5539" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M97 74 H117 L114.5 92 H99.5 Z" fill="#ede0d4" stroke="#432818" stroke-width="1.8"/>

  <line x1="258" y1="8" x2="258" y2="18" stroke="#432818" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="258" cy="8" r="4.2" fill="#9c6644" stroke="#432818" stroke-width="1.8"/>
  <rect x="227" y="18" width="62" height="35" rx="10" fill="#fffaf5" stroke="#432818" stroke-width="2.5"/>
  <rect x="234" y="24" width="48" height="22" rx="6" fill="#f5ebe0" stroke="#b08968" stroke-width="1.3"/>
  <circle cx="247" cy="34" r="4" fill="#432818"/>
  <circle cx="269" cy="34" r="4" fill="#432818"/>
  <circle cx="248.2" cy="32.8" r="1.3" fill="#fffaf5"/>
  <circle cx="270.2" cy="32.8" r="1.3" fill="#fffaf5"/>
  <path d="M251 41 Q258 45.5 265 41" stroke="#432818" stroke-width="2" stroke-linecap="round" fill="none"/>

  <rect x="233" y="55" width="50" height="35" rx="8" fill="#fffaf5" stroke="#432818" stroke-width="2.2"/>
  <rect x="244" y="62" width="28" height="10" rx="3.5" fill="#e6ccb2" stroke="#7f5539" stroke-width="1.3"/>
  <path d="M283 62 L316 51" stroke="#432818" stroke-width="3.5" stroke-linecap="round"/>
  <circle cx="318" cy="50.5" r="4" fill="#9c6644" stroke="#432818" stroke-width="1.8"/>
  <path d="M314 45 L331 45 L328.5 57 L316.5 57 Z" fill="#ede0d4" stroke="#432818" stroke-width="1.8"/>
  <path d="M331 47.5 C335.5 47.5, 335.5 53.5, 331 53.5" stroke="#432818" stroke-width="1.8" fill="none"/>
  <path d="M313 51 C307 54.5, 307 62, 311 68" stroke="#7f5539" stroke-width="2" stroke-linecap="round" fill="none"/>
  <path d="M233 63 L214 71" stroke="#432818" stroke-width="3" stroke-linecap="round"/>

  <path d="M302 71 H322 L319.5 92 H304.5 Z" fill="#fffaf5" stroke="#432818" stroke-width="2"/>
  <path d="M322 75 C326.5 75, 326.5 85, 322 85" stroke="#432818" stroke-width="1.8" fill="none"/>
  <path d="M308 65 C306.5 61, 309.5 59, 308 55" stroke="#6f4e37" stroke-width="1.6" stroke-linecap="round" fill="none"/>
  <path d="M315 65 C313.5 61, 316.5 59, 315 55" stroke="#6f4e37" stroke-width="1.6" stroke-linecap="round" fill="none"/>
</svg>
"""


def _get_shop_tz(cfg: dict) -> timezone:
    try:
        mins = int(cfg.get("tz_offset_minutes", 420))
    except Exception:
        mins = 420
    mins = max(-840, min(840, mins))
    return timezone(timedelta(minutes=mins))


def _now_shop_dt(cfg: dict = None) -> datetime:
    tz = _get_shop_tz(cfg or {})
    return datetime.now(tz)


def _format_dt_by_cfg(dt_obj: datetime, cfg: dict) -> str:
    era = str(cfg.get("calendar_era", "BE") or "BE").upper()
    t_fmt = str(cfg.get("time_format", "24h") or "24h").lower()
    year_val = dt_obj.year + 543 if era == "BE" else dt_obj.year
    date_part = f"{year_val:04d}-{dt_obj.month:02d}-{dt_obj.day:02d}"
    if t_fmt == "24h":
        time_part = dt_obj.strftime("%H:%M:%S")
    else:
        time_part = dt_obj.strftime("%I:%M:%S %p")
    return f"{date_part} {time_part}"


def _now_shop_str(cfg: dict) -> str:
    return _format_dt_by_cfg(_now_shop_dt(cfg), cfg)


def _today_shop_str(cfg: dict) -> str:
    return _now_shop_dt(cfg).strftime("%Y-%m-%d")


def _strip_hyphens(val: str) -> str:
    return (val or "").replace("-", "").strip()


def _get_db_conn() -> sqlite3.Connection:
    parent = os.path.dirname(DB_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_sequences (
            order_date TEXT PRIMARY KEY,
            last_seq INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_date TEXT NOT NULL,
            seq_num INTEGER NOT NULL,
            order_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            contact_phone TEXT NOT NULL,
            table_no TEXT NOT NULL,
            items_json TEXT NOT NULL,
            total INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            cleared_at TEXT NOT NULL DEFAULT '',
            UNIQUE(order_date, seq_num)
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders_archive (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_order_id_pk INTEGER,
            order_date TEXT NOT NULL,
            seq_num INTEGER NOT NULL,
            order_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            contact_phone TEXT NOT NULL,
            table_no TEXT NOT NULL,
            items_json TEXT NOT NULL,
            total INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            cleared_at TEXT NOT NULL DEFAULT '',
            event_type TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS shop_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL
        );
        """
    )
    cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(orders);").fetchall()}
    if "status" not in cols:
        conn.execute("ALTER TABLE orders ADD COLUMN status TEXT NOT NULL DEFAULT 'active';")
    if "cleared_at" not in cols:
        conn.execute("ALTER TABLE orders ADD COLUMN cleared_at TEXT NOT NULL DEFAULT '';")
    return conn


def _append_backup_jsonl(record: dict) -> None:
    try:
        parent = os.path.dirname(BACKUP_JSONL_PATH)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(BACKUP_JSONL_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        traceback.print_exc()


def _init_db() -> None:
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            conn.commit()
        finally:
            conn.close()


def _load_settings() -> dict:
    cfg = {
        "shop_name": DEFAULT_SETTINGS["shop_name"],
        "shop_address": DEFAULT_SETTINGS["shop_address"],
        "shop_phone": DEFAULT_SETTINGS["shop_phone"],
        "promptpay_id": DEFAULT_SETTINGS["promptpay_id"],
        "bank_name": DEFAULT_SETTINGS["bank_name"],
        "bank_account_number": DEFAULT_SETTINGS["bank_account_number"],
        "bank_account_name": DEFAULT_SETTINGS["bank_account_name"],
        "table_count": DEFAULT_SETTINGS["table_count"],
        "temp_hot_add": DEFAULT_SETTINGS["temp_hot_add"],
        "temp_iced_add": DEFAULT_SETTINGS["temp_iced_add"],
        "temp_frappe_add": DEFAULT_SETTINGS["temp_frappe_add"],
        "calendar_era": DEFAULT_SETTINGS["calendar_era"],
        "time_format": DEFAULT_SETTINGS["time_format"],
        "tz_offset_minutes": DEFAULT_SETTINGS["tz_offset_minutes"],
        "menu": [dict(m) for m in DEFAULT_SETTINGS["menu"]],
        "staff_password": DEFAULT_STAFF_PASSWORD,
        "prev_settings_json": "",
    }
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            rows = conn.execute("SELECT setting_key, setting_value FROM shop_settings;").fetchall()
        finally:
            conn.close()

    raw_map = {str(r["setting_key"]): str(r["setting_value"]) for r in rows}
    for text_key in (
        "shop_name",
        "shop_address",
        "shop_phone",
        "promptpay_id",
        "bank_name",
        "bank_account_number",
        "bank_account_name",
        "staff_password",
        "prev_settings_json",
    ):
        val = raw_map.get(text_key, "").strip()
        if val:
            cfg[text_key] = val

    era_val = raw_map.get("calendar_era", "").strip().upper()
    if era_val in ("AD", "BE"):
        cfg["calendar_era"] = era_val

    tf_val = raw_map.get("time_format", "").strip().lower()
    if tf_val in ("12h", "24h"):
        cfg["time_format"] = tf_val

    if "tz_offset_minutes" in raw_map:
        try:
            tz_m = int(raw_map["tz_offset_minutes"])
            if -840 <= tz_m <= 840:
                cfg["tz_offset_minutes"] = tz_m
        except ValueError:
            pass

    for int_key, min_v, max_v in (
        ("table_count", 1, 200),
        ("temp_hot_add", 0, 500),
        ("temp_iced_add", 0, 500),
        ("temp_frappe_add", 0, 500),
    ):
        if int_key in raw_map:
            try:
                parsed_int = int(raw_map[int_key])
                if min_v <= parsed_int <= max_v:
                    cfg[int_key] = parsed_int
            except ValueError:
                pass

    if "menu_json" in raw_map:
        try:
            parsed_menu = json.loads(raw_map["menu_json"])
            cleaned_menu = []
            if isinstance(parsed_menu, list):
                for item in parsed_menu:
                    if not isinstance(item, dict):
                        continue
                    m_name = str(item.get("name", "")).strip()
                    m_price = int(item.get("price", 0))
                    m_active = bool(item.get("active", True))
                    if m_name and m_price > 0:
                        cleaned_menu.append({"name": m_name, "price": m_price, "active": m_active})
            if cleaned_menu:
                cfg["menu"] = cleaned_menu
        except Exception:
            pass

    return cfg


def _export_settings_text(cfg: dict) -> str:
    export_obj = {
        "shop_name": cfg.get("shop_name"),
        "shop_phone": cfg.get("shop_phone"),
        "shop_address": cfg.get("shop_address"),
        "calendar_era": cfg.get("calendar_era"),
        "time_format": cfg.get("time_format"),
        "tz_offset_minutes": cfg.get("tz_offset_minutes"),
        "promptpay_id": cfg.get("promptpay_id"),
        "bank_name": cfg.get("bank_name"),
        "bank_account_number": cfg.get("bank_account_number"),
        "bank_account_name": cfg.get("bank_account_name"),
        "table_count": cfg.get("table_count"),
        "temp_hot_add": cfg.get("temp_hot_add"),
        "temp_iced_add": cfg.get("temp_iced_add"),
        "temp_frappe_add": cfg.get("temp_frappe_add"),
        "menu": cfg.get("menu"),
    }
    return json.dumps(export_obj, ensure_ascii=False, indent=2)


def _snapshot_for_undo(cfg: dict) -> str:
    snap = {
        "shop_name": cfg.get("shop_name"),
        "shop_address": cfg.get("shop_address"),
        "shop_phone": cfg.get("shop_phone"),
        "promptpay_id": cfg.get("promptpay_id"),
        "bank_name": cfg.get("bank_name"),
        "bank_account_number": cfg.get("bank_account_number"),
        "bank_account_name": cfg.get("bank_account_name"),
        "table_count": cfg.get("table_count"),
        "temp_hot_add": cfg.get("temp_hot_add"),
        "temp_iced_add": cfg.get("temp_iced_add"),
        "temp_frappe_add": cfg.get("temp_frappe_add"),
        "calendar_era": cfg.get("calendar_era"),
        "time_format": cfg.get("time_format"),
        "tz_offset_minutes": cfg.get("tz_offset_minutes"),
        "menu": cfg.get("menu"),
    }
    return json.dumps(snap, ensure_ascii=False)


def _save_settings(
    updates: dict,
    new_menu: list = None,
    new_password: str = "",
    prev_snapshot_json: str = "",
) -> None:
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            if prev_snapshot_json:
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES ('prev_settings_json', ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (prev_snapshot_json,),
                )
            for k, v in updates.items():
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES (?, ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (str(k), str(v)),
                )
            if new_menu is not None:
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES ('menu_json', ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (json.dumps(new_menu, ensure_ascii=False),),
                )
            if new_password:
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES ('staff_password', ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (new_password,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _undo_last_settings(current_cfg: dict) -> bool:
    raw_prev = current_cfg.get("prev_settings_json", "").strip()
    if not raw_prev:
        return False
    try:
        prev = json.loads(raw_prev)
    except Exception:
        return False
    if not isinstance(prev, dict):
        return False

    updates = {}
    for k in (
        "shop_name",
        "shop_address",
        "shop_phone",
        "promptpay_id",
        "bank_name",
        "bank_account_number",
        "bank_account_name",
        "table_count",
        "temp_hot_add",
        "temp_iced_add",
        "temp_frappe_add",
        "calendar_era",
        "time_format",
        "tz_offset_minutes",
    ):
        if k in prev:
            updates[k] = prev[k]

    restored_menu = prev.get("menu") if isinstance(prev.get("menu"), list) else None
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            for k, v in updates.items():
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES (?, ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (str(k), str(v)),
                )
            if restored_menu is not None:
                conn.execute(
                    """
                    INSERT INTO shop_settings (setting_key, setting_value)
                    VALUES ('menu_json', ?)
                    ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;
                    """,
                    (json.dumps(restored_menu, ensure_ascii=False),),
                )
            conn.execute("DELETE FROM shop_settings WHERE setting_key = 'prev_settings_json';")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    return True


def _get_table_numbers(cfg: dict) -> list:
    cnt = int(cfg.get("table_count", 20))
    return [str(i) for i in range(1, cnt + 1)]


def _get_temp_options(cfg: dict) -> list:
    return [
        ("ร้อน", int(cfg.get("temp_hot_add", 0))),
        ("เย็น", int(cfg.get("temp_iced_add", 5))),
        ("ปั่น", int(cfg.get("temp_frappe_add", 15))),
    ]


def _get_active_menu(cfg: dict) -> list:
    result = []
    for item in cfg.get("menu", []):
        if item.get("active", True):
            result.append((str(item["name"]), int(item["price"])))
    return result


def _create_order_atomic(
    cfg: dict, contact_phone: str, table_no: str, selected_items: list, total: int
) -> dict:
    today_str = _today_shop_str(cfg)
    created_at = _now_shop_str(cfg)
    items_json = json.dumps(selected_items, ensure_ascii=False)
    clean_phone = (contact_phone or "").strip() or "-"
    clean_table = (table_no or "").strip() or "-"

    with DB_LOCK:
        conn = _get_db_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT last_seq FROM daily_sequences WHERE order_date = ?;",
                (today_str,),
            ).fetchone()
            max_order_row = conn.execute(
                "SELECT COALESCE(MAX(seq_num), 0) AS max_seq FROM orders WHERE order_date = ?;",
                (today_str,),
            ).fetchone()

            current_seq = int(row["last_seq"]) if row else 0
            max_existing_seq = int(max_order_row["max_seq"]) if max_order_row else 0
            base_seq = max(current_seq, max_existing_seq)
            next_seq = base_seq + 1

            order_id = f"{next_seq:05d}" if next_seq <= 99999 else str(next_seq)

            conn.execute(
                """
                INSERT INTO daily_sequences (order_date, last_seq)
                VALUES (?, ?)
                ON CONFLICT(order_date) DO UPDATE SET last_seq = excluded.last_seq;
                """,
                (today_str, next_seq),
            )
            cur = conn.execute(
                """
                INSERT INTO orders (
                    order_date, seq_num, order_id, created_at,
                    contact_phone, table_no, items_json, total, status, cleared_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', '');
                """,
                (
                    today_str,
                    next_seq,
                    order_id,
                    created_at,
                    clean_phone,
                    clean_table,
                    items_json,
                    total,
                ),
            )
            pk_id = cur.lastrowid
            conn.execute(
                """
                INSERT INTO orders_archive (
                    source_order_id_pk, order_date, seq_num, order_id, created_at,
                    contact_phone, table_no, items_json, total, status, cleared_at,
                    event_type, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', '', 'created', ?);
                """,
                (
                    pk_id,
                    today_str,
                    next_seq,
                    order_id,
                    created_at,
                    clean_phone,
                    clean_table,
                    items_json,
                    total,
                    created_at,
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    backup_payload = {
        "event": "created",
        "pk_id": pk_id,
        "order_id": order_id,
        "order_date": today_str,
        "seq_num": next_seq,
        "created_at": created_at,
        "contact_phone": clean_phone,
        "table_no": clean_table,
        "items": selected_items,
        "total": total,
        "status": "active",
        "cleared_at": "",
    }
    _append_backup_jsonl(backup_payload)

    return {
        "pk_id": pk_id,
        "order_id": order_id,
        "order_date": today_str,
        "seq_num": next_seq,
        "created_at": created_at,
        "contact_phone": clean_phone,
        "table_no": clean_table,
        "items": selected_items,
        "total": total,
        "status": "active",
        "cleared_at": "",
    }


def _row_to_order_dict(row: sqlite3.Row) -> dict:
    try:
        items = json.loads(row["items_json"])
    except Exception:
        items = []
    phone_val = str(row["contact_phone"] or "").strip() or "-"
    table_val = str(row["table_no"] or "").strip() or "-"
    keys = set(row.keys())
    return {
        "pk_id": int(row["id"]) if "id" in keys and row["id"] is not None else 0,
        "order_id": str(row["order_id"]),
        "order_date": str(row["order_date"]),
        "seq_num": int(row["seq_num"]),
        "created_at": str(row["created_at"]),
        "contact_phone": phone_val,
        "table_no": table_val,
        "items": items,
        "total": int(row["total"]),
        "status": str(row["status"] or "active") if "status" in keys else "active",
        "cleared_at": str(row["cleared_at"] or "") if "cleared_at" in keys else "",
    }


def _load_active_orders_list() -> list:
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            rows = conn.execute(
                "SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, "
                "items_json, total, status, cleared_at "
                "FROM orders WHERE COALESCE(status, 'active') = 'active' ORDER BY id ASC;"
            ).fetchall()
            return [_row_to_order_dict(r) for r in rows]
        finally:
            conn.close()


def _load_all_orders_for_report() -> list:
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            rows = conn.execute(
                "SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, "
                "items_json, total, status, cleared_at "
                "FROM orders ORDER BY id DESC;"
            ).fetchall()
            return [_row_to_order_dict(r) for r in rows]
        finally:
            conn.close()


def _clear_order_atomic(pk_id: int, cfg: dict):
    cleared_at = _now_shop_str(cfg)
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute(
                "SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, "
                "items_json, total, status, cleared_at FROM orders WHERE id = ? LIMIT 1;",
                (pk_id,),
            ).fetchone()
            if not row:
                conn.rollback()
                return None

            conn.execute(
                "UPDATE orders SET status = 'completed', cleared_at = ? WHERE id = ?;",
                (cleared_at, pk_id),
            )
            conn.execute(
                """
                INSERT INTO orders_archive (
                    source_order_id_pk, order_date, seq_num, order_id, created_at,
                    contact_phone, table_no, items_json, total, status, cleared_at,
                    event_type, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?, 'cleared_completed', ?);
                """,
                (
                    int(row["id"]),
                    str(row["order_date"]),
                    int(row["seq_num"]),
                    str(row["order_id"]),
                    str(row["created_at"]),
                    str(row["contact_phone"]),
                    str(row["table_no"]),
                    str(row["items_json"]),
                    int(row["total"]),
                    cleared_at,
                    cleared_at,
                ),
            )
            conn.commit()
            order_dict = _row_to_order_dict(row)
            order_dict["status"] = "completed"
            order_dict["cleared_at"] = cleared_at
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    _append_backup_jsonl(
        {
            "event": "cleared_completed",
            "pk_id": order_dict["pk_id"],
            "order_id": order_dict["order_id"],
            "order_date": order_dict["order_date"],
            "seq_num": order_dict["seq_num"],
            "created_at": order_dict["created_at"],
            "contact_phone": order_dict["contact_phone"],
            "table_no": order_dict["table_no"],
            "items": order_dict["items"],
            "total": order_dict["total"],
            "status": "completed",
            "cleared_at": cleared_at,
        }
    )
    return order_dict


def _get_active_orders_signature() -> dict:
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(MAX(id), 0) AS max_id "
                "FROM orders WHERE COALESCE(status, 'active') = 'active';"
            ).fetchone()
            cnt = int(row["cnt"]) if row else 0
            max_id = int(row["max_id"]) if row else 0
            latest_id = ""
            if max_id > 0:
                latest_row = conn.execute(
                    "SELECT order_id FROM orders WHERE id = ? LIMIT 1;",
                    (max_id,),
                ).fetchone()
                if latest_row:
                    latest_id = str(latest_row["order_id"])
            return {"count": cnt, "max_id": max_id, "latest_order_id": latest_id}
        finally:
            conn.close()


def _find_order_by_id(oid: str):
    clean_id = (oid or "").strip().upper()
    if not clean_id:
        return None
    with DB_LOCK:
        conn = _get_db_conn()
        try:
            row = conn.execute(
                "SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, "
                "items_json, total, status, cleared_at "
                "FROM orders WHERE UPPER(order_id) = ? ORDER BY id DESC LIMIT 1;",
                (clean_id,),
            ).fetchone()
            return _row_to_order_dict(row) if row else None
        finally:
            conn.close()


def _build_sales_csv_bytes(orders_list: list) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "order_id",
            "order_date",
            "created_at",
            "status",
            "cleared_at",
            "table_no",
            "contact_phone",
            "items_summary",
            "total_thb",
        ]
    )
    for o in orders_list:
        parts = []
        for n, t, sw, q, u, s in o.get("items", []):
            parts.append(f"{n} ({_temp_th(t)}, {_sweet_th(sw)}) x{q} @{u}={s}")
        writer.writerow(
            [
                o.get("order_id", ""),
                o.get("order_date", ""),
                o.get("created_at", ""),
                "เสร็จสิ้นแล้ว" if o.get("status") == "completed" else "รอจัดเตรียม",
                o.get("cleared_at", ""),
                o.get("table_no", ""),
                o.get("contact_phone", ""),
                " | ".join(parts),
                int(o.get("total", 0)),
            ]
        )
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def _to_ascii_en(val: str, fallback: str = "-") -> str:
    cleaned = "".join(ch for ch in (val or "").strip() if 32 <= ord(ch) < 127)
    return cleaned if cleaned else fallback


def _temp_en(temp_label: str) -> str:
    return TEMP_EN_MAP.get(temp_label, _to_ascii_en(temp_label, "Iced"))


def _sweet_en(sweet_label: str) -> str:
    return SWEET_EN_MAP.get(sweet_label, _to_ascii_en(sweet_label, "Normal Sweet"))


def _temp_th(temp_label: str) -> str:
    clean = (temp_label or "").strip()
    return TEMP_TH_MAP.get(clean, clean or "เย็น")


def _sweet_th(sweet_label: str) -> str:
    clean = (sweet_label or "").strip()
    return SWEET_TH_MAP.get(clean, clean or "หวานปกติ")


def _pdf_escape(text: str) -> str:
    safe = _to_ascii_en(text, "")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _make_staff_cookie_value(staff_password: str) -> str:
    sig = hashlib.sha256(f"{STAFF_TOKEN_SECRET}:{staff_password}".encode("utf-8")).hexdigest()
    return f"staff_ok.{sig}"


def _is_staff_authenticated(cookie_header: str, staff_password: str) -> bool:
    if not cookie_header:
        return False
    expected = _make_staff_cookie_value(staff_password)
    for chunk in cookie_header.split(";"):
        part = chunk.strip()
        if part.startswith("robo_staff="):
            token = part[len("robo_staff="):].strip()
            if hmac.compare_digest(token, expected):
                return True
    return False


def _make_edit_unlock_cookie_value(staff_password: str) -> str:
    sig = hashlib.sha256(f"{STAFF_TOKEN_SECRET}:unlock:{staff_password}".encode("utf-8")).hexdigest()
    return f"edit_ok.{sig}"


def _is_edit_unlocked(cookie_header: str, staff_password: str) -> bool:
    if not cookie_header:
        return False
    expected = _make_edit_unlock_cookie_value(staff_password)
    for chunk in cookie_header.split(";"):
        part = chunk.strip()
        if part.startswith("robo_edit="):
            token = part[len("robo_edit="):].strip()
            if hmac.compare_digest(token, expected):
                return True
    return False


def _build_pdf_beans_pattern_ops(page_w: float, page_h: float) -> str:
    ops = [
        "q\n",
        "0.996 0.988 0.976 rg\n",
        f"0 0 {page_w:.2f} {page_h:.2f} re f\n",
        "0.91 0.85 0.79 rg\n",
        "0.996 0.988 0.976 RG\n",
        "1.4 w\n",
        "1 J\n",
    ]
    step_x = 118.0
    step_y = 112.0
    row = 0
    y = 46.0
    while y < page_h - 30.0:
        offset_x = 58.0 if (row % 2 == 1) else 0.0
        x = 46.0 + offset_x
        while x < page_w - 30.0:
            rx = 11.5
            ry = 17.0
            kx = rx * 0.5523
            ky = ry * 0.5523
            ops.append(f"{x:.2f} {y + ry:.2f} m\n")
            ops.append(f"{x + kx:.2f} {y + ry:.2f} {x + rx:.2f} {y + ky:.2f} {x + rx:.2f} {y:.2f} c\n")
            ops.append(f"{x + rx:.2f} {y - ky:.2f} {x + kx:.2f} {y - ry:.2f} {x:.2f} {y - ry:.2f} c\n")
            ops.append(f"{x - kx:.2f} {y - ry:.2f} {x - rx:.2f} {y - ky:.2f} {x - rx:.2f} {y:.2f} c\n")
            ops.append(f"{x - rx:.2f} {y + ky:.2f} {x - kx:.2f} {y + ry:.2f} {x:.2f} {y + ry:.2f} c\n")
            ops.append("f\n")
            ops.append(f"{x:.2f} {y + ry - 2.5:.2f} m\n")
            ops.append(
                f"{x - 3.5:.2f} {y + 5.0:.2f} {x + 3.5:.2f} {y - 5.0:.2f} {x:.2f} {y - ry + 2.5:.2f} c\n"
            )
            ops.append("S\n")
            x += step_x
        y += step_y
        row += 1
    ops.append("Q\n")
    return "".join(ops)


def build_pdf_bytes(order: dict, cfg: dict) -> bytes:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])
    shop_address = cfg.get("shop_address", DEFAULT_SETTINGS["shop_address"])
    shop_phone = cfg.get("shop_phone", DEFAULT_SETTINGS["shop_phone"])

    phone_en = _to_ascii_en(order.get("contact_phone", ""), "-")
    table_en = _to_ascii_en(order.get("table_no", ""), "-")
    created_en = _to_ascii_en(order.get("created_at", ""), "-")
    oid_en = _to_ascii_en(order.get("order_id", ""), "00001")

    lines = [
        ("F2", 18, f"{shop_name} - E-RECEIPT #{oid_en}"),
        ("F1", 10, shop_address),
        ("F1", 10, f"Tel: {shop_phone}"),
        ("F1", 11, f"Date/Time: {created_en}   |   Tel: {phone_en}   |   Table: {table_en}"),
        ("F1", 10, "-------------------------------------------------------------------------"),
    ]

    for name, temp_label, sweet_label, qty, unit_price, subtotal in order.get("items", []):
        name_en = _to_ascii_en(name, "Coffee")
        t_en = _temp_en(temp_label)
        s_en = _sweet_en(sweet_label)
        lines.append(
            ("F1", 11, f"{name_en} [{t_en}, {s_en}] x{qty} @{unit_price} THB = {subtotal} THB")
        )

    lines.extend([
        ("F1", 10, "-------------------------------------------------------------------------"),
        ("F2", 14, f"Total Amount: {order.get('total', 0)} THB"),
    ])

    page_w = 595.0
    page_h = 842.0
    y = page_h - 54.0
    stream_parts = [
        _build_pdf_beans_pattern_ops(page_w, page_h),
        "0.17 0.09 0.06 rg\n",
        "BT\n",
    ]
    for font_key, font_size, text_line in lines:
        if y < 50.0:
            break
        stream_parts.append(f"/{font_key} {font_size} Tf\n")
        stream_parts.append(f"42 {y:.2f} Td\n")
        stream_parts.append(f"({_pdf_escape(text_line)}) Tj\n")
        stream_parts.append(f"-42 {-y:.2f} Td\n")
        step = font_size + 11.0
        y -= step
    stream_parts.append("ET\n")
    content_stream = "".join(stream_parts).encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w:.2f} {page_h:.2f}] "
            f"/Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>\nendobj\n"
        ).encode("ascii"),
        (
            f"4 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("ascii")
            + content_stream
            + b"endstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"6 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def _render_receipt_html(order: dict, cfg: dict, include_actions: bool = True) -> str:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])
    shop_address = cfg.get("shop_address", DEFAULT_SETTINGS["shop_address"])
    shop_phone = cfg.get("shop_phone", DEFAULT_SETTINGS["shop_phone"])

    phone_en = _to_ascii_en(order.get("contact_phone", ""), "-")
    table_en = _to_ascii_en(order.get("table_no", ""), "-")

    items_html = "".join(
        f"<tr>"
        f"<td><span class='item-name'>{html.escape(_to_ascii_en(name, 'Coffee'))}</span> "
        f"<span class='item-temp'>{html.escape(_temp_en(temp_label))}</span> "
        f"<span class='item-sweet'>{html.escape(_sweet_en(sweet_label))}</span> "
        f"<span class='item-qty'>x{qty}</span> "
        f"<span class='item-unit'>@{unit_price} THB</span></td>"
        f"<td class='item-price'>{subtotal} THB</td>"
        f"</tr>"
        for name, temp_label, sweet_label, qty, unit_price, subtotal in order["items"]
    )

    pdf_url = f"/download-pdf/{html.escape(order['order_id'])}"
    actions_html = (
        f"""
        <div class="action-group">
          <a class="btn-print" href="javascript:window.print()">Print Receipt</a>
          <a class="btn-save-pdf" href="{pdf_url}">Download PDF Receipt</a>
        </div>
        """
        if include_actions
        else ""
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>E-Receipt #{html.escape(order['order_id'])}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: Arial, Helvetica, sans-serif;
      max-width: 430px;
      margin: 18px auto;
      padding: 14px;
      background: #f5ebe0;
      color: #2b1810;
    }}
    .receipt-sheet {{
      background-color: #fffaf5;
      background-image: url("{COFFEE_BEANS_BG_DATA_URI}");
      background-repeat: repeat;
      background-size: 140px 140px;
      border: 2px solid #432818;
      border-radius: 12px;
      padding: 16px;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .hdr {{
      background: rgba(255, 250, 245, 0.88);
      border: 1.5px solid #432818;
      padding: 12px 14px;
      border-radius: 10px;
      margin-bottom: 12px;
    }}
    .hdr-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
    }}
    .brand-tag {{
      background: #432818;
      color: #fffaf5;
      font-size: 11px;
      font-weight: bold;
      padding: 3px 8px;
      border-radius: 999px;
    }}
    .order-pill {{
      background: #fffaf5;
      border: 1px solid #432818;
      color: #2b1810;
      font-size: 12px;
      font-weight: bold;
      padding: 3px 8px;
      border-radius: 999px;
    }}
    .shop-promo-title {{
      margin: 0 0 6px 0;
      font-size: 26px;
      font-weight: 900;
      letter-spacing: 0.5px;
      color: #2b1810;
      line-height: 1.15;
    }}
    .hdr-sub-line {{
      margin: 2px 0;
      font-size: 12.5px;
      color: #2b1810;
      line-height: 1.4;
    }}
    .meta-box {{
      background: rgba(255, 250, 245, 0.88);
      border: 1px solid #6f4e37;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 10px;
      font-size: 12.5px;
      color: #2b1810;
    }}
    .meta-box p {{
      margin: 3px 0;
      color: #2b1810;
      line-height: 1.4;
    }}
    .table-line {{
      margin-top: 4px;
      font-weight: bold;
      color: #2b1810;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 8px 0 12px 0;
      background: rgba(255, 250, 245, 0.82);
      border-radius: 8px;
    }}
    td {{
      padding: 8px 6px;
      border-bottom: 1px dashed #6f4e37;
      color: #2b1810;
      font-size: 12.5px;
      line-height: 1.35;
    }}
    .item-name {{ font-weight: bold; color: #2b1810; }}
    .item-temp, .item-sweet, .item-qty {{
      background: #fffaf5;
      border: 1px solid #6f4e37;
      padding: 1px 6px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: bold;
      color: #2b1810;
    }}
    .item-unit {{ font-size: 11px; color: #432818; }}
    .item-price {{
      text-align: right;
      font-weight: bold;
      white-space: nowrap;
      color: #2b1810;
    }}
    .total-box {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: rgba(255, 250, 245, 0.92);
      border: 1.5px solid #432818;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 4px;
      color: #2b1810;
    }}
    .total-label {{ font-size: 14px; font-weight: bold; color: #2b1810; }}
    .total-val {{ font-size: 18px; font-weight: bold; color: #2b1810; }}
    .action-group {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 12px;
    }}
    .btn-print {{
      display: block;
      text-align: center;
      padding: 10px 14px;
      background: #432818;
      color: #fffaf5;
      text-decoration: none;
      border-radius: 8px;
      font-weight: bold;
      font-size: 14px;
      border: 1px solid #432818;
    }}
    .btn-save-pdf {{
      display: block;
      text-align: center;
      padding: 10px 14px;
      background: #fffaf5;
      color: #432818;
      text-decoration: none;
      border-radius: 8px;
      font-weight: bold;
      font-size: 14px;
      border: 1.5px solid #432818;
    }}
    @media print {{
      .action-group {{ display: none; }}
      body {{ background: #ffffff; margin: 0; padding: 0; max-width: 100%; }}
      .receipt-sheet {{
        border: 1.5px solid #432818;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
      }}
    }}
  </style>
</head>
<body>
  <div class="receipt-sheet">
    <div class="hdr">
      <div class="hdr-top">
        <span class="brand-tag">E-RECEIPT</span>
        <span class="order-pill">#{html.escape(order['order_id'])}</span>
      </div>
      <h1 class="shop-promo-title">{html.escape(shop_name)}</h1>
      <p class="hdr-sub-line">{html.escape(shop_address)}</p>
      <p class="hdr-sub-line">Tel: {html.escape(shop_phone)}</p>
    </div>
    <div class="meta-box">
      <p><strong>Date/Time:</strong> {html.escape(_to_ascii_en(order.get('created_at', ''), '-'))}</p>
      <p><strong>Customer Tel:</strong> {html.escape(phone_en)}</p>
      <p class="table-line">Table: {html.escape(table_en)}</p>
    </div>
    <table>{items_html}</table>
    <div class="total-box">
      <span class="total-label">Total Amount</span>
      <span class="total-val">{order['total']} THB</span>
    </div>
    {actions_html}
  </div>
</body>
</html>"""


def render_main_page(cfg: dict, message: str = "", latest_order: dict = None) -> str:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])
    shop_address = cfg.get("shop_address", DEFAULT_SETTINGS["shop_address"])
    shop_phone = cfg.get("shop_phone", DEFAULT_SETTINGS["shop_phone"])

    pp_clean = _strip_hyphens(cfg.get("promptpay_id", DEFAULT_SETTINGS["promptpay_id"]))
    bank_name = cfg.get("bank_name", DEFAULT_SETTINGS["bank_name"])
    bank_clean = _strip_hyphens(cfg.get("bank_account_number", DEFAULT_SETTINGS["bank_account_number"]))
    bank_acct_name = cfg.get("bank_account_name", DEFAULT_SETTINGS["bank_account_name"])

    temp_options = _get_temp_options(cfg)
    active_menu = _get_active_menu(cfg)
    table_numbers = _get_table_numbers(cfg)

    default_add = temp_options[1][1] if len(temp_options) > 1 else 0
    menu_cards = ""
    for idx, (name, price) in enumerate(active_menu):
        temp_buttons = "".join(
            f"<label class='temp-opt'>"
            f"<input type='radio' name='temp_{idx}' value='{html.escape(t_label)}' data-add='{t_add}'"
            f"{' checked' if t_idx == 1 else ''} onchange='updateSummary()'>"
            f"<span>{html.escape(t_label)} <small>{f'+{t_add}฿' if t_add > 0 else 'ปกติ'}</small></span>"
            f"</label>"
            for t_idx, (t_label, t_add) in enumerate(temp_options)
        )
        sweet_buttons = "".join(
            f"<label class='sweet-opt-item'>"
            f"<input type='radio' name='sweet_{idx}' value='{html.escape(s_label)}'"
            f"{' checked' if s_idx == 0 else ''}>"
            f"<span>{html.escape(s_label)}</span>"
            f"</label>"
            for s_idx, s_label in enumerate(SWEET_OPTIONS)
        )
        menu_cards += f"""
        <div class="menu-card" id="card_{idx}">
          <div class="menu-top">
            <span class="menu-title">{html.escape(name)}</span>
            <span class="menu-price" id="unit_price_{idx}">{price + default_add}฿</span>
          </div>
          <div class="temp-row">{temp_buttons}</div>
          <div class="sweet-row">{sweet_buttons}</div>
          <div class="qty-bar">
            <button type="button" class="step-btn" onclick="stepQty('qty_{idx}', -1)" aria-label="ลดจำนวน">-</button>
            <input type="number" id="qty_{idx}" name="qty_{idx}" min="0" value="0" inputmode="numeric" onchange="cleanQty(this)">
            <button type="button" class="step-btn" onclick="stepQty('qty_{idx}', 1)" aria-label="เพิ่มจำนวน">+</button>
          </div>
        </div>
        """

    table_options_html = "<option value='' disabled selected>เลือกเลขโต๊ะ</option>" + "".join(
        f"<option value='{html.escape(t_num)}'>{html.escape(t_num)}</option>"
        for t_num in table_numbers
    )

    if latest_order:
        phone_en = _to_ascii_en(latest_order.get("contact_phone", ""), "-")
        table_en = _to_ascii_en(latest_order.get("table_no", ""), "-")
        rows_html = "".join(
            f"<tr>"
            f"<td><strong>{html.escape(_to_ascii_en(item_name, 'Coffee'))}</strong> "
            f"[{html.escape(_temp_en(item_temp))}, {html.escape(_sweet_en(item_sweet))}] x{item_qty}</td>"
            f"<td style='text-align:right;'><strong>{item_sub} THB</strong></td>"
            f"</tr>"
            for item_name, item_temp, item_sweet, item_qty, _unit_p, item_sub in latest_order["items"]
        )
        pdf_url = f"/download-pdf/{html.escape(latest_order['order_id'])}"
        customer_receipt_html = f"""
        <div class="my-receipt-card">
          <div class="my-receipt-hdr">
            <span class="my-badge">E-RECEIPT</span>
            <span class="order-code">#{html.escape(latest_order['order_id'])}</span>
          </div>
          <div class="my-receipt-shop-head">
            <div class="my-shop-promo">{html.escape(shop_name)}</div>
            <div>{html.escape(shop_address)}</div>
            <div>Tel: {html.escape(shop_phone)}</div>
          </div>
          <div class="my-receipt-meta">
            <strong>Customer Tel:</strong> {html.escape(phone_en)}<br>
            <strong>Table:</strong> {html.escape(table_en)}<br>
            <strong>Date/Time:</strong> {html.escape(_to_ascii_en(latest_order.get('created_at', ''), '-'))}
          </div>
          <table class="mini-table">{rows_html}</table>
          <div class="my-receipt-total">
            <span>Total</span>
            <span>{latest_order['total']} THB</span>
          </div>
          <div class="order-links" style="margin-top:8px;">
            <a href="/receipt/{html.escape(latest_order['order_id'])}" target="_blank">Print Receipt</a>
            <a href="{pdf_url}">Download PDF</a>
          </div>
        </div>
        """
    else:
        customer_receipt_html = (
            "<div class='empty-orders'>"
            "ระบบแสดงเฉพาะใบเสร็จของออเดอร์ที่คุณสั่งเองเท่านั้นครับ<br>"
            "กรอกเบอร์โทรติดต่อ 10 ตัวเลข เลือกโต๊ะที่ เมนูกาแฟ รูปแบบ และระดับความหวาน แล้วกดยืนยันออเดอร์"
            "</div>"
        )

    msg_box = f"<div class='msg' role='status'>{html.escape(message)}</div>" if message else ""

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(shop_name)} — สั่งกาแฟผ่าน QR Code</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      width: 100%;
      max-width: 1080px;
      margin: 0 auto;
      padding: 10px 12px 26px 12px;
      background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 52%, #e6ccb2 100%);
      color: #2b1810;
      min-height: 100vh;
    }}
    .card {{
      background: #fffaf5;
      padding: 12px 14px;
      border-radius: 16px;
      margin-bottom: 12px;
      border: 2px solid #432818;
      box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    }}
    .top-bar {{
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 10px;
      background: linear-gradient(135deg, #f7efe6 0%, #ede0d4 100%);
      border: 1.5px solid #b08968;
      border-radius: 14px;
      padding: 8px;
    }}
    .banner-box {{
      flex: 1;
      min-width: 0;
      border: 1.5px solid #6f4e37;
      border-radius: 11px;
      overflow: hidden;
      background: #e6ccb2;
    }}
    .brand-side {{
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 4px;
      padding-right: 4px;
      flex-shrink: 0;
    }}
    .table-badge {{
      display: inline-block;
      align-self: flex-start;
      background: #432818;
      color: #fffaf5;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: bold;
    }}
    .brand-title {{
      margin: 0;
      font-size: 17px;
      font-weight: bold;
      color: #2b1810;
      line-height: 1.15;
    }}
    .brand-sub {{
      margin: 0;
      font-size: 11px;
      color: #432818;
      line-height: 1.25;
    }}
    .staff-link-pill {{
      display: inline-block;
      align-self: flex-start;
      background: #fffaf5;
      border: 1px solid #6f4e37;
      color: #432818;
      text-decoration: none;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: bold;
    }}
    .info-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      background: #f7efe6;
      border: 1.5px solid #b08968;
      border-radius: 12px;
      padding: 10px;
      margin-bottom: 10px;
    }}
    label {{
      font-size: 12px;
      font-weight: bold;
      color: #2b1810;
      display: block;
    }}
    input[type="text"], input[type="tel"], select.table-select {{
      width: 100%;
      padding: 7px 9px;
      margin-top: 4px;
      border: 1.5px solid #7f5539;
      border-radius: 8px;
      background: #ffffff;
      color: #2b1810;
      font-size: 13px;
    }}
    .section-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin: 8px 0 6px 0;
    }}
    .section-title {{
      font-size: 13px;
      font-weight: bold;
      color: #2b1810;
      margin: 0;
    }}
    .live-total-pill {{
      background: #e6ccb2;
      border: 1.5px solid #6f4e37;
      color: #2b1810;
      font-size: 12px;
      font-weight: bold;
      padding: 3px 10px;
      border-radius: 999px;
    }}
    .menu-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px;
    }}
    .menu-card {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 11px;
      padding: 8px 9px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 6px;
    }}
    .menu-card.selected {{
      background: #f7efe6;
      border-color: #432818;
      box-shadow: 0 3px 10px rgba(67, 40, 24, 0.15);
    }}
    .menu-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 6px;
    }}
    .menu-title {{
      font-size: 12.5px;
      font-weight: bold;
      color: #2b1810;
      line-height: 1.25;
    }}
    .menu-price {{
      font-size: 12px;
      font-weight: bold;
      color: #2b1810;
      background: #ede0d4;
      border: 1px solid #b08968;
      padding: 2px 6px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .temp-row, .sweet-row {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 4px;
    }}
    .temp-opt, .sweet-opt-item {{ position: relative; }}
    .temp-opt input, .sweet-opt-item input {{ position: absolute; opacity: 0; pointer-events: none; }}
    .temp-opt span {{
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 4px 2px;
      font-size: 11px;
      font-weight: bold;
      border: 1px solid #b08968;
      border-radius: 7px;
      background: #fffaf5;
      color: #2b1810;
      cursor: pointer;
      line-height: 1.15;
    }}
    .temp-opt span small {{
      font-size: 9.5px;
      font-weight: normal;
      color: #6f4e37;
    }}
    .temp-opt input:checked + span {{
      background: #6f4e37;
      color: #fffaf5;
      border-color: #432818;
    }}
    .temp-opt input:checked + span small {{ color: #f5ebe0; }}
    .sweet-opt-item span {{
      display: block;
      text-align: center;
      padding: 4px 2px;
      font-size: 10.5px;
      font-weight: bold;
      border: 1px solid #ddb892;
      border-radius: 7px;
      background: #fffaf5;
      color: #432818;
      cursor: pointer;
      line-height: 1.2;
    }}
    .sweet-opt-item input:checked + span {{
      background: #432818;
      color: #fffaf5;
      border-color: #432818;
    }}
    .qty-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 5px;
    }}
    .step-btn {{
      width: 28px;
      height: 28px;
      background: #6f4e37;
      color: #fffaf5;
      border: none;
      border-radius: 7px;
      font-size: 16px;
      font-weight: bold;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }}
    input[type="number"] {{
      width: 100%;
      min-width: 0;
      height: 28px;
      padding: 0 3px;
      text-align: center;
      border: 1.5px solid #7f5539;
      border-radius: 7px;
      background: #ffffff;
      color: #2b1810;
      font-weight: bold;
      font-size: 13px;
    }}
    .pay-box {{
      background: #f7efe6;
      padding: 10px 12px;
      border-radius: 12px;
      font-size: 12px;
      border: 1.5px solid #7f5539;
      color: #2b1810;
      margin-top: 10px;
    }}
    .pay-title {{ font-size: 13px; font-weight: bold; color: #2b1810; }}
    .pay-list {{ display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }}
    .pay-item {{
      background: #fffaf5;
      border: 1px solid #b08968;
      border-radius: 9px;
      padding: 7px 9px;
      color: #2b1810;
    }}
    .pay-meta {{ font-size: 11px; color: #432818; line-height: 1.25; }}
    .copy-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      margin-top: 4px;
    }}
    .copy-val {{ font-size: 12.5px; font-weight: bold; color: #2b1810; word-break: break-all; }}
    .copy-btn {{
      padding: 4px 10px;
      background: #7f5539;
      color: #fffaf5;
      border: none;
      border-radius: 6px;
      font-size: 11px;
      font-weight: bold;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    button.submit-btn {{
      width: 100%;
      padding: 11px 14px;
      background: linear-gradient(135deg, #432818 0%, #6f4e37 100%);
      color: #fffaf5;
      border: none;
      border-radius: 11px;
      font-size: 14px;
      font-weight: bold;
      margin-top: 10px;
      cursor: pointer;
      box-shadow: 0 4px 12px rgba(67, 40, 24, 0.25);
    }}
    .my-receipt-card {{
      border: 1.5px solid #432818;
      background-color: #fffaf5;
      background-image: url("{COFFEE_BEANS_BG_DATA_URI}");
      background-repeat: repeat;
      background-size: 140px 140px;
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 12px;
      color: #2b1810;
      font-family: Arial, Helvetica, sans-serif;
    }}
    .my-receipt-hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
    .my-badge {{
      background: #432818;
      color: #fffaf5;
      font-size: 11px;
      font-weight: bold;
      padding: 2px 8px;
      border-radius: 999px;
    }}
    .order-code {{ font-weight: bold; color: #2b1810; }}
    .my-receipt-shop-head {{
      border-bottom: 1px solid #6f4e37;
      padding-bottom: 6px;
      margin-bottom: 6px;
      font-size: 11.5px;
      line-height: 1.35;
      color: #2b1810;
      background: rgba(255, 250, 245, 0.85);
      padding: 6px 8px;
      border-radius: 6px;
    }}
    .my-shop-promo {{ font-size: 20px; font-weight: 900; color: #2b1810; line-height: 1.15; margin-bottom: 2px; }}
    .my-receipt-meta {{
      font-size: 11.5px;
      color: #2b1810;
      line-height: 1.4;
      margin-bottom: 6px;
      background: rgba(255, 250, 245, 0.85);
      padding: 6px 8px;
      border-radius: 6px;
    }}
    .mini-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 6px 0;
      font-size: 12px;
      background: rgba(255, 250, 245, 0.85);
    }}
    .mini-table td {{ padding: 4px 4px; border-bottom: 1px dashed #6f4e37; color: #2b1810; }}
    .my-receipt-total {{
      display: flex;
      justify-content: space-between;
      font-weight: bold;
      font-size: 13px;
      background: rgba(255, 250, 245, 0.92);
      border: 1.5px solid #432818;
      padding: 6px 8px;
      border-radius: 8px;
      color: #2b1810;
    }}
    .order-links {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .order-links a {{
      background: #fffaf5;
      border: 1px solid #432818;
      color: #2b1810;
      font-weight: bold;
      text-decoration: none;
      padding: 4px 9px;
      border-radius: 6px;
      font-size: 11px;
    }}
    .empty-orders {{
      background: #f7efe6;
      border: 1px dashed #b08968;
      border-radius: 10px;
      padding: 12px;
      font-size: 12px;
      color: #2b1810;
      text-align: center;
      line-height: 1.45;
    }}
    .msg {{
      background: #ede0d4;
      color: #2b1810;
      border: 1.5px solid #432818;
      padding: 8px 11px;
      border-radius: 10px;
      margin-bottom: 10px;
      font-weight: bold;
      font-size: 12.5px;
    }}
    @media (min-width: 600px) {{
      body {{ padding: 14px 18px 28px 18px; }}
      .menu-grid {{ grid-template-columns: repeat(4, 1fr); gap: 9px; }}
      .pay-list {{ flex-direction: row; gap: 8px; }}
      .pay-item {{ flex: 1; }}
    }}
    @media (min-width: 900px) {{
      .layout-desktop {{ display: grid; grid-template-columns: 1.55fr 1fr; gap: 14px; align-items: start; }}
      .layout-desktop .card {{ margin-bottom: 0; }}
    }}
  </style>
</head>
<body>
  <div class="layout-desktop">
    <div class="card">
      <div class="top-bar">
        <div class="banner-box">{BANNER_COFFEE_SVG}</div>
        <div class="brand-side">
          <div class="table-badge">QR ORDER</div>
          <h1 class="brand-title">{html.escape(shop_name)}</h1>
          <p class="brand-sub">{html.escape(shop_phone)}</p>
          <a class="staff-link-pill" href="/staff">พนักงาน / ตั้งค่าระบบ</a>
        </div>
      </div>

      {msg_box}

      <form method="POST" action="/order" enctype="multipart/form-data" onsubmit="return validatePhoneForm()">
        <div class="info-grid">
          <div>
            <label for="contact_phone_inp">เบอร์โทรติดต่อ (ตัวเลข 10 ตัว)</label>
            <input type="tel" id="contact_phone_inp" name="contact_phone" required placeholder="เช่น 0812345678" inputmode="numeric" maxlength="10" pattern="[0-9]{{10}}" oninput="cleanPhoneInput(this)">
          </div>
          <div>
            <label for="table_no_sel">โต๊ะที่</label>
            <select id="table_no_sel" class="table-select" name="table_no" required>
              {table_options_html}
            </select>
          </div>
        </div>

        <div class="section-row">
          <span class="section-title">เลือกเมนู รูปแบบ และความหวานของแต่ละแก้ว</span>
          <span class="live-total-pill" id="live_total">รวม 0 บาท</span>
        </div>
        <div class="menu-grid">{menu_cards}</div>

        <div class="pay-box">
          <div class="pay-title">ข้อมูลการโอนเงิน (คัดลอกเฉพาะเลขบัญชีหรือพร้อมเพย์)</div>
          <div class="pay-list">
            <div class="pay-item">
              <div class="pay-meta">พร้อมเพย์</div>
              <div class="copy-row">
                <span class="copy-val" id="pp_num">{html.escape(pp_clean)}</span>
                <button type="button" class="copy-btn" onclick="copyText('pp_num', this)">คัดลอก</button>
              </div>
            </div>
            <div class="pay-item">
              <div class="pay-meta">{html.escape(bank_name)} • {html.escape(bank_acct_name)}</div>
              <div class="copy-row">
                <span class="copy-val" id="bank_acc">{html.escape(bank_clean)}</span>
                <button type="button" class="copy-btn" onclick="copyText('bank_acc', this)">คัดลอก</button>
              </div>
            </div>
          </div>
        </div>

        <button type="submit" class="submit-btn">ยืนยันออเดอร์และสร้างใบเสร็จ</button>
      </form>
    </div>

    <div class="card">
      <div class="section-row" style="margin-top:0;">
        <span class="section-title">ใบเสร็จของฉัน</span>
      </div>
      {customer_receipt_html}
    </div>
  </div>

  <script>
    var MENU_PRICES = {[price for _, price in active_menu]};

    function cleanPhoneInput(input) {{
      if (!input) return;
      var digitsOnly = input.value.replace(/[^0-9]/g, "").slice(0, 10);
      if (input.value !== digitsOnly) {{
        input.value = digitsOnly;
      }}
    }}

    function validatePhoneForm() {{
      var inp = document.getElementById("contact_phone_inp");
      if (!inp) return true;
      cleanPhoneInput(inp);
      if (!/^[0-9]{{10}}$/.test(inp.value)) {{
        alert("กรุณากรอกเบอร์โทรติดต่อเป็นตัวเลข 10 ตัวเท่านั้นครับ");
        inp.focus();
        return false;
      }}
      return true;
    }}

    function getSelectedTempAdd(idx) {{
      var radios = document.getElementsByName("temp_" + idx);
      for (var r = 0; r < radios.length; r++) {{
        if (radios[r].checked) {{
          var v = parseInt(radios[r].getAttribute("data-add"), 10);
          return isNaN(v) ? 0 : v;
        }}
      }}
      return 0;
    }}

    function updateSummary() {{
      var sum = 0;
      for (var i = 0; i < MENU_PRICES.length; i++) {{
        var inp = document.getElementById("qty_" + i);
        var card = document.getElementById("card_" + i);
        var priceTag = document.getElementById("unit_price_" + i);
        var unitPrice = MENU_PRICES[i] + getSelectedTempAdd(i);
        if (priceTag) priceTag.innerText = unitPrice + "฿";
        if (!inp) continue;
        var q = parseInt(inp.value, 10);
        if (isNaN(q) || q < 0) q = 0;
        sum += q * unitPrice;
        if (card) {{
          if (q > 0) card.classList.add("selected");
          else card.classList.remove("selected");
        }}
      }}
      var badge = document.getElementById("live_total");
      if (badge) badge.innerText = "รวม " + sum + " บาท";
    }}

    function cleanQty(input) {{
      var val = parseInt(input.value, 10);
      input.value = (isNaN(val) || val < 0) ? 0 : val;
      updateSummary();
    }}

    function stepQty(inputId, delta) {{
      var input = document.getElementById(inputId);
      if (!input) return;
      var current = parseInt(input.value, 10);
      if (isNaN(current) || current < 0) current = 0;
      var next = current + delta;
      if (next < 0) next = 0;
      input.value = next;
      updateSummary();
    }}

    function copyText(elId, btn) {{
      var raw = document.getElementById(elId).innerText.trim();
      var text = raw.replace(/-/g, "");
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(text).then(function() {{
          var old = btn.innerText;
          btn.innerText = "คัดลอกแล้ว";
          setTimeout(function() {{ btn.innerText = old; }}, 1500);
        }});
      }} else {{
        var ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        var old = btn.innerText;
        btn.innerText = "คัดลอกแล้ว";
        setTimeout(function() {{ btn.innerText = old; }}, 1500);
      }}
    }}

    updateSummary();
  </script>
</body>
</html>"""


def _render_staff_login_page(shop_name: str, error_msg: str = "") -> str:
    err_box = f"<div class='msg'>{html.escape(error_msg)}</div>" if error_msg else ""
    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(shop_name)} — เข้าสู่ระบบพนักงาน / ผู้ดูแล</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 420px;
      margin: 36px auto;
      padding: 14px;
      background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
      color: #2b1810;
    }}
    .card {{
      background: #fffaf5;
      border: 2px solid #432818;
      border-radius: 16px;
      padding: 16px;
      box-shadow: 0 8px 24px rgba(67, 40, 24, 0.16);
    }}
    h2 {{ margin: 0 0 6px 0; font-size: 18px; color: #2b1810; }}
    p {{ margin: 0 0 12px 0; font-size: 12.5px; color: #432818; }}
    label {{ font-size: 12px; font-weight: bold; color: #2b1810; display: block; }}
    input[type="password"] {{
      width: 100%;
      padding: 8px 10px;
      margin-top: 5px;
      border: 1.5px solid #7f5539;
      border-radius: 8px;
      font-size: 13px;
      color: #2b1810;
      background: #ffffff;
    }}
    button {{
      width: 100%;
      margin-top: 12px;
      padding: 10px 12px;
      background: #432818;
      color: #fffaf5;
      border: none;
      border-radius: 10px;
      font-weight: bold;
      font-size: 14px;
      cursor: pointer;
    }}
    .back-link {{
      display: inline-block;
      margin-top: 12px;
      font-size: 12px;
      font-weight: bold;
      color: #6f4e37;
      text-decoration: none;
    }}
    .msg {{
      background: #ede0d4;
      border: 1.5px solid #432818;
      color: #2b1810;
      padding: 8px 10px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
      margin-bottom: 10px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h2>เข้าสู่ระบบพนักงาน / ผู้ดูแล</h2>
    <p>สำหรับดูรายการออเดอร์และตั้งค่าระบบร้านโดยไม่ต้องแก้โค้ด</p>
    {err_box}
    <form method="POST" action="/staff/login">
      <label>รหัสผ่านพนักงาน / ผู้ดูแล</label>
      <input type="password" name="password" required placeholder="กรอกรหัสผ่าน">
      <button type="submit">เข้าสู่ระบบ</button>
    </form>
    <a class="back-link" href="/">← กลับไปหน้าสั่งกาแฟ</a>
  </div>
</body>
</html>"""


def _render_orders_list_only_html(stored_orders: list) -> str:
    if not stored_orders:
        return "<div class='empty-box'>ไม่มีออเดอร์ค้างจัดเตรียมครับ (ออเดอร์ที่เคลียร์แล้วถูกเก็บสำรองไว้ในรายงานยอดขายแล้วครับ)</div>"

    cards = []
    for o in reversed(stored_orders):
        phone_th = str(o.get("contact_phone", "")).strip() or "-"
        table_th = str(o.get("table_no", "")).strip() or "-"
        created_th = str(o.get("created_at", "")).strip() or "-"
        pk_id = int(o.get("pk_id", 0))
        items_badges_html = "".join(
            f"<div class='staff-item-line'>"
            f"<span class='staff-menu-name'>{html.escape(str(n or 'กาแฟ'))}</span> "
            f"<span class='staff-tag'>{html.escape(_temp_th(t))}</span> "
            f"<span class='staff-tag sweet'>{html.escape(_sweet_th(sw))}</span> "
            f"<span class='staff-qty'>จำนวน {int(q)} แก้ว</span> "
            f"<span class='staff-sub'>({int(s)} บาท)</span>"
            f"</div>"
            for n, t, sw, q, _u, s in o["items"]
        )
        cards.append(
            f"""
            <div class="staff-order-card">
              <div class="staff-order-top">
                <strong>เลขออเดอร์ #{html.escape(str(o['order_id']))} • โต๊ะที่ {html.escape(table_th)} • เบอร์โทร {html.escape(phone_th)}</strong>
                <span class="sum-pill">รวม {int(o['total'])} บาท</span>
              </div>
              <div class="staff-order-sub">วันและเวลาที่สั่ง: {html.escape(created_th)}</div>
              <div class="staff-order-items">
                <div class="staff-items-head">รายการที่ต้องจัด:</div>
                {items_badges_html}
              </div>
              <div class="staff-order-actions">
                <a href="/receipt/{html.escape(str(o['order_id']))}" target="_blank">เปิดใบเสร็จลูกค้า</a>
                <a href="/download-pdf/{html.escape(str(o['order_id']))}">ดาวน์โหลดใบเสร็จ PDF</a>
                <form method="POST" action="/staff/orders/clear" style="display:inline;margin:0;">
                  <input type="hidden" name="order_pk_id" value="{pk_id}">
                  <button type="submit" class="clear-order-btn">จัด/เสิร์ฟเสร็จแล้ว (เคลียร์ออก)</button>
                </form>
              </div>
            </div>
            """
        )
    return "".join(cards)


def render_staff_orders_page(
    cfg: dict, authenticated: bool, error_msg: str = "", info_msg: str = ""
) -> str:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])
    if not authenticated:
        return _render_staff_login_page(shop_name, error_msg=error_msg)

    stored_orders = _load_active_orders_list()
    sig = _get_active_orders_signature()
    orders_cards = _render_orders_list_only_html(stored_orders)
    info_box = f"<div class='msg'>{html.escape(info_msg)}</div>" if info_msg else ""

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(shop_name)} — รายการออเดอร์สำหรับพนักงาน</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 920px;
      margin: 0 auto;
      padding: 14px 14px 32px 14px;
      background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
      color: #2b1810;
    }}
    .card {{
      background: #fffaf5;
      border: 2px solid #432818;
      border-radius: 16px;
      padding: 14px 16px;
      box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    }}
    .top-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 10px;
      padding-bottom: 10px;
      border-bottom: 1.5px solid #ddb892;
    }}
    h2 {{ margin: 0; font-size: 18px; color: #2b1810; }}
    .nav-links {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .nav-btn {{
      background: #432818;
      color: #fffaf5;
      text-decoration: none;
      padding: 6px 11px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
      border: none;
      cursor: pointer;
    }}
    .nav-btn.sec {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
    }}
    .msg {{
      background: #ede0d4;
      border: 1.5px solid #432818;
      color: #2b1810;
      padding: 8px 12px;
      border-radius: 10px;
      font-size: 12.5px;
      font-weight: bold;
      margin-bottom: 10px;
    }}
    .live-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      background: #f7efe6;
      border: 1px solid #b08968;
      border-radius: 10px;
      padding: 7px 11px;
      margin-bottom: 10px;
      font-size: 12px;
      color: #432818;
      font-weight: bold;
    }}
    .new-order-alert {{
      display: none;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      background: #2f5d3a;
      color: #ffffff;
      border: 2px solid #1e3d26;
      border-radius: 11px;
      padding: 9px 12px;
      margin-bottom: 12px;
      font-size: 13px;
      font-weight: bold;
    }}
    .new-order-alert.show {{
      display: flex;
    }}
    .dismiss-btn {{
      background: #ffffff;
      color: #1e3d26;
      border: none;
      border-radius: 7px;
      padding: 4px 10px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .staff-order-card {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 12px;
      padding: 10px 12px;
      margin-bottom: 10px;
      font-size: 12.5px;
      color: #2b1810;
    }}
    .staff-order-top {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }}
    .sum-pill {{
      background: #e6ccb2;
      border: 1px solid #7f5539;
      padding: 2px 9px;
      border-radius: 999px;
      font-weight: bold;
      color: #2b1810;
    }}
    .staff-order-sub {{ font-size: 12px; color: #432818; margin-top: 4px; }}
    .staff-order-items {{
      margin-top: 7px;
      padding: 8px 10px;
      background: #fffaf5;
      border: 1px solid #e6ccb2;
      border-radius: 9px;
    }}
    .staff-items-head {{
      font-size: 12px;
      font-weight: bold;
      color: #432818;
      margin-bottom: 5px;
    }}
    .staff-item-line {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      padding: 4px 0;
      border-bottom: 1px dashed #e6ccb2;
      font-size: 12.5px;
    }}
    .staff-item-line:last-child {{ border-bottom: none; }}
    .staff-menu-name {{ font-weight: bold; color: #2b1810; }}
    .staff-tag {{
      background: #ede0d4;
      border: 1px solid #b08968;
      color: #2b1810;
      padding: 1px 7px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: bold;
    }}
    .staff-tag.sweet {{
      background: #f7efe6;
      border-color: #7f5539;
      color: #432818;
    }}
    .staff-qty {{
      background: #432818;
      color: #fffaf5;
      padding: 1px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: bold;
    }}
    .staff-sub {{ font-size: 12px; color: #432818; font-weight: bold; }}
    .staff-order-actions {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; }}
    .staff-order-actions a {{
      background: #fffaf5;
      border: 1px solid #7f5539;
      color: #432818;
      text-decoration: none;
      padding: 4px 10px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: bold;
    }}
    .clear-order-btn {{
      background: #2f5d3a;
      color: #ffffff;
      border: none;
      border-radius: 6px;
      padding: 5px 11px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .empty-box {{
      background: #f7efe6;
      border: 1px dashed #b08968;
      border-radius: 10px;
      padding: 14px;
      text-align: center;
      font-size: 12.5px;
      color: #2b1810;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2 id="orders_title">รายการออเดอร์ที่รอจัดเตรียม ({len(stored_orders)} ออเดอร์)</h2>
      <div class="nav-links">
        <a class="nav-btn sec" href="/staff/orders/archive">ประวัติสำรอง / รายงานยอดขาย</a>
        <button type="button" class="nav-btn sec" id="sound_toggle_btn" onclick="toggleAlertSound()">เสียงแจ้งเตือน: เปิด</button>
        <a class="nav-btn" href="/staff">ตั้งค่าระบบร้าน</a>
        <a class="nav-btn sec" href="/">ไปหน้าสั่งกาแฟ</a>
        <a class="nav-btn sec" href="/staff/logout">ออกจากระบบ</a>
      </div>
    </div>

    {info_box}

    <div class="live-bar">
      <span>โหมดเด้งออเดอร์อัตโนมัติทำงานอยู่ (ตรวจสอบทุก 3 วินาที)</span>
      <span id="last_sync_lbl">อัปเดตล่าสุด: ทันที</span>
    </div>

    <div class="new-order-alert" id="new_order_alert">
      <span id="new_order_alert_text">มีออเดอร์ใหม่เข้ามาแล้วครับ</span>
      <button type="button" class="dismiss-btn" onclick="hideNewOrderAlert()">รับทราบ</button>
    </div>

    <div id="orders_container">
      {orders_cards}
    </div>
  </div>

  <script>
    var currentMaxId = {sig["max_id"]};
    var soundEnabled = true;

    function playChime() {{
      if (!soundEnabled) return;
      try {{
        var AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        var ctx = new AudioCtx();
        var osc = ctx.createOscillator();
        var gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(880, ctx.currentTime);
        osc.frequency.setValueAtTime(1174.66, ctx.currentTime + 0.12);
        gain.gain.setValueAtTime(0.12, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.35);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.36);
      }} catch (e) {{}}
    }}

    function toggleAlertSound() {{
      soundEnabled = !soundEnabled;
      var btn = document.getElementById("sound_toggle_btn");
      if (btn) btn.innerText = soundEnabled ? "เสียงแจ้งเตือน: เปิด" : "เสียงแจ้งเตือน: ปิด";
    }}

    function hideNewOrderAlert() {{
      var box = document.getElementById("new_order_alert");
      if (box) box.classList.remove("show");
    }}

    function refreshOrdersNow(newOrderId) {{
      fetch("/staff/orders?fragment=1", {{ cache: "no-store" }})
        .then(function(res) {{
          if (!res.ok) return null;
          return res.json();
        }})
        .then(function(data) {{
          if (!data) return;
          var container = document.getElementById("orders_container");
          var titleEl = document.getElementById("orders_title");
          if (container && typeof data.html === "string") {{
            container.innerHTML = data.html;
          }}
          if (titleEl && typeof data.count === "number") {{
            titleEl.innerText = "รายการออเดอร์ที่รอจัดเตรียม (" + data.count + " ออเดอร์)";
          }}
          if (newOrderId) {{
            var alertBox = document.getElementById("new_order_alert");
            var alertText = document.getElementById("new_order_alert_text");
            if (alertText) {{
              alertText.innerText = "มีออเดอร์ใหม่เข้ามาแล้วครับ — เลขออเดอร์ #" + newOrderId;
            }}
            if (alertBox) alertBox.classList.add("show");
            playChime();
          }}
        }})
        .catch(function() {{}});
    }}

    function pollOrders() {{
      fetch("/api/orders-status", {{ cache: "no-store" }})
        .then(function(res) {{
          if (!res.ok) return null;
          return res.json();
        }})
        .then(function(st) {{
          if (!st) return;
          var syncLbl = document.getElementById("last_sync_lbl");
          if (syncLbl) {{
            var now = new Date();
            syncLbl.innerText = "เช็กล่าสุด: " + now.toLocaleTimeString();
          }}
          if (typeof st.max_id === "number" && st.max_id !== currentMaxId) {{
            var isNewer = st.max_id > currentMaxId;
            currentMaxId = st.max_id;
            refreshOrdersNow(isNewer ? st.latest_order_id : "");
          }}
        }})
        .catch(function() {{}});
    }}

    setInterval(pollOrders, 3000);
  </script>
</body>
</html>"""


def render_staff_archive_page(cfg: dict, authenticated: bool, error_msg: str = "") -> str:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])
    if not authenticated:
        return _render_staff_login_page(shop_name, error_msg=error_msg)

    all_orders = _load_all_orders_for_report()
    total_revenue = sum(int(o.get("total", 0)) for o in all_orders)
    completed_count = sum(1 for o in all_orders if o.get("status") == "completed")

    if all_orders:
        cards_html = "".join(
            f"""
            <div class="staff-order-card">
              <div class="staff-order-top">
                <strong>เลขออเดอร์ #{html.escape(str(o['order_id']))} • โต๊ะที่ {html.escape(str(o['table_no']))} • เบอร์โทร {html.escape(str(o['contact_phone']))}</strong>
                <span class="sum-pill">รวม {int(o['total'])} บาท</span>
              </div>
              <div class="staff-order-sub">
                เวลาสั่ง: {html.escape(str(o['created_at']))} •
                สถานะ: {'เคลียร์/เสร็จสิ้นแล้ว' if o.get('status') == 'completed' else 'รอจัดเตรียม'}
                {f" • เคลียร์เมื่อ: {html.escape(str(o['cleared_at']))}" if o.get('cleared_at') else ""}
              </div>
              <div class="staff-order-actions">
                <a href="/receipt/{html.escape(str(o['order_id']))}" target="_blank">เปิดใบเสร็จลูกค้า</a>
                <a href="/download-pdf/{html.escape(str(o['order_id']))}">ดาวน์โหลดใบเสร็จ PDF</a>
              </div>
            </div>
            """
            for o in all_orders
        )
    else:
        cards_html = "<div class='empty-box'>ยังไม่มีข้อมูลออเดอร์สำรองในระบบครับ</div>"

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(shop_name)} — ประวัติสำรองออเดอร์และรายงานยอดขาย</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 920px;
      margin: 0 auto;
      padding: 14px 14px 32px 14px;
      background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
      color: #2b1810;
    }}
    .card {{
      background: #fffaf5;
      border: 2px solid #432818;
      border-radius: 16px;
      padding: 14px 16px;
      box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    }}
    .top-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1.5px solid #ddb892;
    }}
    h2 {{ margin: 0; font-size: 18px; color: #2b1810; }}
    .nav-links {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .nav-btn {{
      background: #432818;
      color: #fffaf5;
      text-decoration: none;
      padding: 6px 11px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
    }}
    .nav-btn.sec {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
    }}
    .summary-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-bottom: 12px;
    }}
    .stat-box {{
      background: #f7efe6;
      border: 1.5px solid #b08968;
      border-radius: 10px;
      padding: 10px;
      font-size: 12px;
      font-weight: bold;
    }}
    .stat-val {{ font-size: 16px; color: #432818; margin-top: 2px; }}
    .staff-order-card {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 12px;
      padding: 10px 12px;
      margin-bottom: 10px;
      font-size: 12.5px;
      color: #2b1810;
    }}
    .staff-order-top {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }}
    .sum-pill {{
      background: #e6ccb2;
      border: 1px solid #7f5539;
      padding: 2px 9px;
      border-radius: 999px;
      font-weight: bold;
      color: #2b1810;
    }}
    .staff-order-sub {{ font-size: 12px; color: #432818; margin-top: 4px; }}
    .staff-order-actions {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    .staff-order-actions a {{
      background: #fffaf5;
      border: 1px solid #7f5539;
      color: #432818;
      text-decoration: none;
      padding: 4px 10px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: bold;
    }}
    .empty-box {{
      background: #f7efe6;
      border: 1px dashed #b08968;
      border-radius: 10px;
      padding: 14px;
      text-align: center;
      font-size: 12.5px;
      color: #2b1810;
    }}
    @media (max-width: 640px) {{
      .summary-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>ข้อมูลสำรองออเดอร์ทั้งหมดและรายงานยอดขาย</h2>
      <div class="nav-links">
        <a class="nav-btn" href="/staff/orders/report.csv">ดาวน์โหลดรายงานยอดขาย (CSV)</a>
        <a class="nav-btn sec" href="/staff/orders">กลับหน้าคิวออเดอร์</a>
        <a class="nav-btn sec" href="/staff">ตั้งค่าระบบร้าน</a>
      </div>
    </div>

    <div class="summary-grid">
      <div class="stat-box">
        <div>ออเดอร์ทั้งหมดที่สำรองไว้</div>
        <div class="stat-val">{len(all_orders)} รายการ</div>
      </div>
      <div class="stat-box">
        <div>เคลียร์/เสิร์ฟเสร็จแล้ว</div>
        <div class="stat-val">{completed_count} รายการ</div>
      </div>
      <div class="stat-box">
        <div>ยอดขายรวมสะสม</div>
        <div class="stat-val">{total_revenue} บาท</div>
      </div>
    </div>

    {cards_html}
  </div>
</body>
</html>"""


def render_staff_page(
    cfg: dict,
    authenticated: bool,
    edit_unlocked: bool = False,
    error_msg: str = "",
    info_msg: str = "",
) -> str:
    shop_name = cfg.get("shop_name", DEFAULT_SETTINGS["shop_name"])

    if not authenticated:
        return _render_staff_login_page(shop_name, error_msg=error_msg)

    dis_attr = "" if edit_unlocked else " disabled"
    menu_rows_html = ""
    for idx, m_item in enumerate(cfg.get("menu", [])):
        m_name = html.escape(str(m_item.get("name", "")))
        m_price = int(m_item.get("price", 0))
        m_checked = " checked" if m_item.get("active", True) else ""
        menu_rows_html += f"""
        <div class="menu-cfg-row" id="menu_row_{idx}">
          <label class="active-chk">
            <input type="checkbox" name="menu_active_{idx}" value="1"{m_checked}{dis_attr}>
            <span>เปิดขาย</span>
          </label>
          <input type="text" name="menu_name_{idx}" value="{m_name}" placeholder="ชื่อเมนู" required{dis_attr}>
          <input type="number" name="menu_price_{idx}" value="{m_price}" min="1" max="5000" required{dis_attr}>
          <button type="button" class="del-menu-btn" onclick="removeMenuRow('menu_row_{idx}')"{dis_attr}>ลบ</button>
        </div>
        """

    cur_era = str(cfg.get("calendar_era", "BE") or "BE").upper()
    cur_tf = str(cfg.get("time_format", "24h") or "24h").lower()
    cur_tz_min = int(cfg.get("tz_offset_minutes", 420))
    now_preview = _now_shop_str(cfg)
    has_undo = bool(cfg.get("prev_settings_json", "").strip())
    exported_json = html.escape(_export_settings_text(cfg))

    info_box = f"<div class='msg'>{html.escape(info_msg)}</div>" if info_msg else ""
    err_box = f"<div class='msg err'>{html.escape(error_msg)}</div>" if error_msg else ""
    undo_btn_html = (
        '<button type="submit" class="undo-btn">ย้อนกลับการตั้งค่าล่าสุด (Undo)</button>'
        if has_undo
        else '<button type="button" class="undo-btn disabled" disabled>ไม่มีประวัติให้ย้อนกลับ (Undo)</button>'
    )

    if edit_unlocked:
        unlock_panel_html = """
        <form method="POST" action="/staff/unlock" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0;">
          <input type="hidden" name="action_mode" value="lock">
          <button type="submit" class="unlock-btn unlocked">ล็อกช่องแก้ไขกลับ</button>
        </form>
        """
        lock_status_txt = "สถานะ: ปลดล็อกด้วยรหัสพนักงานแล้ว — ตรวจสอบข้อมูลก่อนบันทึก"
    else:
        unlock_panel_html = """
        <form method="POST" action="/staff/unlock" style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:0;">
          <input type="hidden" name="action_mode" value="unlock">
          <input type="password" name="unlock_password" placeholder="รหัสพนักงานเพื่อปลดล็อก" required class="unlock-pass-inp">
          <button type="submit" class="unlock-btn">ปลดล็อกโดยรหัสพนักงาน</button>
        </form>
        """
        lock_status_txt = "สถานะ: ล็อกช่องแก้ไขอยู่ (ต้องกรอกรหัสพนักงานเพื่อปลดล็อก)"

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(shop_name)} — ตั้งค่าระบบร้าน</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 920px;
      margin: 0 auto;
      padding: 14px 14px 32px 14px;
      background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
      color: #2b1810;
    }}
    .card {{
      background: #fffaf5;
      border: 2px solid #432818;
      border-radius: 16px;
      padding: 14px 16px;
      margin-bottom: 14px;
      box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    }}
    .top-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1.5px solid #ddb892;
    }}
    h2 {{ margin: 0; font-size: 18px; color: #2b1810; }}
    h3 {{ margin: 14px 0 8px 0; font-size: 14px; color: #432818; border-left: 4px solid #6f4e37; padding-left: 8px; }}
    .nav-links {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .nav-btn {{
      background: #432818;
      color: #fffaf5;
      text-decoration: none;
      padding: 6px 11px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
    }}
    .nav-btn.sec {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
    }}
    .msg {{
      background: #ede0d4;
      border: 1.5px solid #432818;
      color: #2b1810;
      padding: 8px 12px;
      border-radius: 10px;
      font-size: 12.5px;
      font-weight: bold;
      margin-bottom: 12px;
    }}
    .msg.err {{
      background: #f8e3dc;
      border-color: #7c2d12;
      color: #7c2d12;
    }}
    .guard-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      background: #f7efe6;
      border: 1.5px solid #7f5539;
      border-radius: 12px;
      padding: 10px 12px;
      margin-bottom: 12px;
    }}
    .lock-status {{
      font-size: 12.5px;
      font-weight: bold;
      color: #2b1810;
    }}
    .guard-actions {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      align-items: center;
    }}
    .unlock-pass-inp {{
      width: 195px;
      padding: 6px 9px;
      margin-top: 0;
      border: 1.5px solid #7f5539;
      border-radius: 8px;
      background: #ffffff;
      color: #2b1810;
      font-size: 12.5px;
    }}
    .unlock-btn {{
      background: #6f4e37;
      color: #fffaf5;
      border: none;
      border-radius: 8px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .unlock-btn.unlocked {{
      background: #2f5d3a;
    }}
    .undo-btn {{
      background: #fffaf5;
      color: #432818;
      border: 1.5px solid #432818;
      border-radius: 8px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .undo-btn.disabled {{
      opacity: 0.45;
      cursor: not-allowed;
    }}
    .cfg-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px;
    }}
    .cfg-grid.three {{
      grid-template-columns: repeat(3, 1fr);
    }}
    .full-span {{ grid-column: 1 / -1; }}
    label.field-lbl {{
      display: block;
      font-size: 12px;
      font-weight: bold;
      color: #2b1810;
    }}
    input[type="text"], input[type="number"], input[type="password"], select.cfg-select {{
      width: 100%;
      padding: 7px 9px;
      margin-top: 4px;
      border: 1.5px solid #7f5539;
      border-radius: 8px;
      background: #ffffff;
      color: #2b1810;
      font-size: 13px;
    }}
    input:disabled, select:disabled, button:disabled {{
      background: #efe6dc;
      color: #5c493e;
      border-color: #b08968;
      cursor: not-allowed;
    }}
    .time-preview-box {{
      margin-top: 8px;
      padding: 8px 10px;
      background: #f7efe6;
      border: 1px solid #b08968;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
      color: #2b1810;
    }}
    .confirm-box {{
      margin-top: 14px;
      padding: 12px;
      background: #f7efe6;
      border: 1.5px solid #432818;
      border-radius: 12px;
    }}
    .menu-toolbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .add-menu-btn {{
      background: #2f5d3a;
      color: #fffaf5;
      border: none;
      border-radius: 8px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .del-menu-btn {{
      background: #7c2d12;
      color: #fffaf5;
      border: none;
      border-radius: 7px;
      padding: 6px 10px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
      white-space: nowrap;
    }}
    .menu-cfg-list {{
      display: flex;
      flex-direction: column;
      gap: 7px;
      background: #f7efe6;
      padding: 10px;
      border-radius: 10px;
      border: 1px solid #ddb892;
    }}
    .menu-cfg-row {{
      display: grid;
      grid-template-columns: 82px 1fr 90px 54px;
      gap: 8px;
      align-items: center;
    }}
    .menu-cfg-row input {{ margin-top: 0; }}
    .active-chk {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 12px;
      font-weight: bold;
      color: #2b1810;
      cursor: pointer;
    }}
    button.save-btn {{
      width: 100%;
      margin-top: 12px;
      padding: 11px 14px;
      background: linear-gradient(135deg, #432818 0%, #6f4e37 100%);
      color: #fffaf5;
      border: none;
      border-radius: 11px;
      font-size: 14px;
      font-weight: bold;
      cursor: pointer;
    }}
    button.save-btn:disabled {{
      opacity: 0.5;
      cursor: not-allowed;
    }}
    .export-box {{
      margin-top: 14px;
      padding: 12px;
      background: #f7efe6;
      border: 1.5px solid #7f5539;
      border-radius: 12px;
    }}
    .export-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 8px;
    }}
    .copy-cfg-btn {{
      background: #432818;
      color: #fffaf5;
      border: none;
      border-radius: 8px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    textarea.export-ta {{
      width: 100%;
      min-height: 150px;
      padding: 8px 10px;
      border: 1px solid #b08968;
      border-radius: 8px;
      background: #fffaf5;
      color: #2b1810;
      font-family: Consolas, monospace;
      font-size: 11.5px;
      line-height: 1.4;
    }}
    @media (max-width: 640px) {{
      .cfg-grid, .cfg-grid.three {{ grid-template-columns: 1fr; }}
      .menu-cfg-row {{ grid-template-columns: 76px 1fr 74px 48px; gap: 6px; }}
      .unlock-pass-inp {{ width: 100%; }}
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>แฟลตฟอร์มตั้งค่าระบบร้าน (ไม่ต้องแก้โค้ด)</h2>
      <div class="nav-links">
        <a class="nav-btn" href="/staff/orders">ดูรายการออเดอร์</a>
        <a class="nav-btn sec" href="/staff/orders/archive">รายงานยอดขาย</a>
        <a class="nav-btn sec" href="/">ไปหน้าสั่งกาแฟ</a>
        <a class="nav-btn sec" href="/staff/logout">ออกจากระบบ</a>
      </div>
    </div>

    {info_box}
    {err_box}

    <div class="guard-bar">
      <span class="lock-status">{lock_status_txt}</span>
      <div class="guard-actions">
        {unlock_panel_html}
        <form method="POST" action="/staff/settings/undo" style="display:inline;margin:0;">
          {undo_btn_html}
        </form>
      </div>
    </div>

    <form method="POST" action="/staff/settings" id="settings_form">
      <h3>1. ข้อมูลร้านและใบเสร็จ</h3>
      <div class="cfg-grid">
        <div>
          <label class="field-lbl">ชื่อร้าน</label>
          <input type="text" name="shop_name" value="{html.escape(str(cfg.get('shop_name', '')))}" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">เบอร์โทรร้าน</label>
          <input type="text" name="shop_phone" value="{html.escape(str(cfg.get('shop_phone', '')))}" required{dis_attr}>
        </div>
        <div class="full-span">
          <label class="field-lbl">ที่อยู่ร้านบนใบเสร็จ</label>
          <input type="text" name="shop_address" value="{html.escape(str(cfg.get('shop_address', '')))}" required{dis_attr}>
        </div>
      </div>

      <h3>2. วันที่ รูปแบบเวลา และการตั้งเวลา</h3>
      <div class="cfg-grid three">
        <div>
          <label class="field-lbl">ระบบปีปฏิทิน</label>
          <select name="calendar_era" class="cfg-select"{dis_attr}>
            <option value="AD"{' selected' if cur_era == 'AD' else ''}>ค.ศ. (สากล)</option>
            <option value="BE"{' selected' if cur_era == 'BE' else ''}>พ.ศ. (ไทย +543)</option>
          </select>
        </div>
        <div>
          <label class="field-lbl">รูปแบบเวลา</label>
          <select name="time_format" class="cfg-select"{dis_attr}>
            <option value="12h"{' selected' if cur_tf == '12h' else ''}>12 ชั่วโมง (AM/PM)</option>
            <option value="24h"{' selected' if cur_tf == '24h' else ''}>24 ชั่วโมง (00:00-23:59)</option>
          </select>
        </div>
        <div>
          <label class="field-lbl">ชดเชยเวลาจาก UTC (นาที เช่น 420 = +7 ชม.)</label>
          <input type="number" name="tz_offset_minutes" value="{cur_tz_min}" min="-840" max="840" required{dis_attr}>
        </div>
      </div>
      <div class="time-preview-box">
        ตัวอย่างวันและเวลาปัจจุบันตามการตั้งค่า: {html.escape(now_preview)}
      </div>

      <h3>3. ข้อมูลการรับโอนเงินและจำนวนโต๊ะ</h3>
      <div class="cfg-grid">
        <div>
          <label class="field-lbl">พร้อมเพย์</label>
          <input type="text" name="promptpay_id" value="{html.escape(str(cfg.get('promptpay_id', '')))}" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">ชื่อธนาคาร</label>
          <input type="text" name="bank_name" value="{html.escape(str(cfg.get('bank_name', '')))}" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">เลขที่บัญชี</label>
          <input type="text" name="bank_account_number" value="{html.escape(str(cfg.get('bank_account_number', '')))}" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">ชื่อบัญชี</label>
          <input type="text" name="bank_account_name" value="{html.escape(str(cfg.get('bank_account_name', '')))}" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">จำนวนโต๊ะทั้งหมด (1 - 200)</label>
          <input type="number" name="table_count" value="{int(cfg.get('table_count', 20))}" min="1" max="200" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">เปลี่ยนรหัสผ่านเข้าสู่ระบบ (เว้นว่างหากไม่เปลี่ยน)</label>
          <input type="password" name="new_staff_password" placeholder="กรอกรหัสผ่านใหม่"{dis_attr}>
        </div>
      </div>

      <h3>4. ส่วนเพิ่มราคาตามรูปแบบ (บาท)</h3>
      <div class="cfg-grid three">
        <div>
          <label class="field-lbl">ร้อน (+บาท)</label>
          <input type="number" name="temp_hot_add" value="{int(cfg.get('temp_hot_add', 0))}" min="0" max="500" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">เย็น (+บาท)</label>
          <input type="number" name="temp_iced_add" value="{int(cfg.get('temp_iced_add', 5))}" min="0" max="500" required{dis_attr}>
        </div>
        <div>
          <label class="field-lbl">ปั่น (+บาท)</label>
          <input type="number" name="temp_frappe_add" value="{int(cfg.get('temp_frappe_add', 15))}" min="0" max="500" required{dis_attr}>
        </div>
      </div>

      <div class="menu-toolbar">
        <h3 style="margin:0;">5. รายการเมนูและราคาฐาน (บาท)</h3>
        <button type="button" class="add-menu-btn" onclick="addMenuRow()"{dis_attr}>+ เพิ่มเมนู</button>
      </div>
      <div class="menu-cfg-list" id="menu_cfg_list">
        {menu_rows_html}
      </div>

      <div class="confirm-box">
        <label class="field-lbl">ยืนยันตัวตนก่อนบันทึก: กรอกรหัสผ่านพนักงานเพื่อดึงสติและยืนยันการบันทึกข้อมูล</label>
        <input type="password" name="confirm_password" id="confirm_password" placeholder="กรอกรหัสผ่านพนักงานเพื่อยืนยันการบันทึก" required{dis_attr}>
        <button type="submit" class="save-btn" id="save_settings_btn"{dis_attr}>ยืนยันรหัสผ่านและบันทึกการตั้งค่า</button>
      </div>
    </form>

    <div class="export-box">
      <div class="export-hdr">
        <label class="field-lbl" style="margin:0;">คัดลอกการตั้งค่าปัจจุบัน (สำหรับส่งให้ปรับโค้ดต่อโดยไม่ต้องพิมพ์เอง)</label>
        <button type="button" class="copy-cfg-btn" onclick="copySettingsExport(this)">คัดลอกการตั้งค่า</button>
      </div>
      <textarea class="export-ta" id="settings_export_ta" readonly>{exported_json}</textarea>
    </div>
  </div>

  <script>
    var nextMenuIdx = {len(cfg.get("menu", []))};
    var isUnlocked = {"true" if edit_unlocked else "false"};

    function reindexMenuRows() {{
      var list = document.getElementById("menu_cfg_list");
      if (!list) return;
      var rows = list.querySelectorAll(".menu-cfg-row");
      rows.forEach(function(row, i) {{
        var chk = row.querySelector("input[type='checkbox']");
        var nameInp = row.querySelector("input[type='text']");
        var priceInp = row.querySelector("input[type='number']");
        if (chk) chk.name = "menu_active_" + i;
        if (nameInp) nameInp.name = "menu_name_" + i;
        if (priceInp) priceInp.name = "menu_price_" + i;
      }});
    }}

    function addMenuRow() {{
      if (!isUnlocked) return;
      var list = document.getElementById("menu_cfg_list");
      if (!list) return;
      var rowId = "menu_row_new_" + (nextMenuIdx++);
      var div = document.createElement("div");
      div.className = "menu-cfg-row";
      div.id = rowId;
      div.innerHTML =
        '<label class="active-chk">' +
          '<input type="checkbox" name="menu_active_tmp" value="1" checked>' +
          '<span>เปิดขาย</span>' +
        '</label>' +
        '<input type="text" name="menu_name_tmp" value="" placeholder="ชื่อเมนูใหม่" required>' +
        '<input type="number" name="menu_price_tmp" value="55" min="1" max="5000" required>' +
        '<button type="button" class="del-menu-btn" onclick="removeMenuRow(\\'' + rowId + '\\')">ลบ</button>';
      list.appendChild(div);
      reindexMenuRows();
    }}

    function removeMenuRow(rowId) {{
      if (!isUnlocked) return;
      var list = document.getElementById("menu_cfg_list");
      if (!list) return;
      var rows = list.querySelectorAll(".menu-cfg-row");
      if (rows.length <= 1) return;
      var el = document.getElementById(rowId);
      if (el) el.remove();
      reindexMenuRows();
    }}

    function copySettingsExport(btn) {{
      var ta = document.getElementById("settings_export_ta");
      if (!ta) return;
      var text = ta.value;
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(text).then(function() {{
          var old = btn.innerText;
          btn.innerText = "คัดลอกแล้ว";
          setTimeout(function() {{ btn.innerText = old; }}, 1500);
        }});
      }} else {{
        ta.select();
        document.execCommand("copy");
        var old = btn.innerText;
        btn.innerText = "คัดลอกแล้ว";
        setTimeout(function() {{ btn.innerText = old; }}, 1500);
      }}
    }}
  </script>
</body>
</html>"""


def parse_multipart(body: bytes, content_type: str):
    fields = {}

    if "boundary=" not in content_type:
        return fields

    boundary = content_type.split("boundary=")[-1].strip()
    if boundary.startswith('"') and boundary.endswith('"'):
        boundary = boundary[1:-1]

    delimiter = ("--" + boundary).encode("utf-8")
    parts = body.split(delimiter)

    for part in parts[1:]:
        if part.startswith(b"--"):
            break
        part = part.lstrip(b"\r\n")
        if part.endswith(b"\r\n"):
            part = part[:-2]

        header_end = part.find(b"\r\n\r\n")
        if header_end == -1:
            continue

        raw_headers = part[:header_end].decode("utf-8", errors="ignore")
        content = part[header_end + 4:]

        name = None
        for line in raw_headers.split("\r\n"):
            if line.lower().startswith("content-disposition:"):
                for token in line.split(";"):
                    token = token.strip()
                    if token.startswith("name="):
                        name = token[5:].strip('"')

        if name:
            fields[name] = content.decode("utf-8", errors="ignore")

    return fields


def _extract_form_fields(body: bytes, content_type: str) -> dict:
    if "multipart/form-data" in content_type:
        return parse_multipart(body, content_type)
    parsed = parse_qs(body.decode("utf-8", errors="ignore"), keep_blank_values=True)
    return {k: v[-1] for k, v in parsed.items() if v}


class CoffeeHandler(BaseHTTPRequestHandler):
    def _send_html(self, html_str: str, status_code: int = 200, extra_headers: dict = None):
        data = html_str.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, payload: dict, status_code: int = 200):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location: str, extra_headers: dict = None):
        self.send_response(302)
        self.send_header("Location", location)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        cfg = _load_settings()
        raw_path = self.path
        path = raw_path.split("?")[0]
        cookie_hdr = self.headers.get("Cookie", "")
        is_staff = _is_staff_authenticated(cookie_hdr, cfg["staff_password"])
        edit_unlocked = is_staff and _is_edit_unlocked(cookie_hdr, cfg["staff_password"])

        if path == "/":
            latest_order = None
            if "?" in raw_path:
                qs = parse_qs(raw_path.split("?", 1)[1])
                oid = qs.get("order", [""])[0].strip().upper()
                if oid:
                    latest_order = _find_order_by_id(oid)
            self._send_html(render_main_page(cfg, latest_order=latest_order), 200)
            return

        if path == "/api/orders-status":
            if not is_staff:
                self._send_json({"ok": False, "error": "unauthorized"}, 401)
                return
            self._send_json({"ok": True, **_get_active_orders_signature()}, 200)
            return

        if path == "/staff/orders/archive":
            self._send_html(render_staff_archive_page(cfg, authenticated=is_staff), 200)
            return

        if path == "/staff/orders/report.csv":
            if not is_staff:
                self._send_html(_render_staff_login_page(cfg["shop_name"], "กรุณาเข้าสู่ระบบก่อนครับ"), 401)
                return
            csv_bytes = _build_sales_csv_bytes(_load_all_orders_for_report())
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="sales_report.csv"')
            self.send_header("Content-Length", str(len(csv_bytes)))
            self.end_headers()
            self.wfile.write(csv_bytes)
            return

        if path == "/staff/orders":
            qs = parse_qs(raw_path.split("?", 1)[1]) if "?" in raw_path else {}
            if qs.get("fragment", [""])[0] == "1":
                if not is_staff:
                    self._send_json({"ok": False, "error": "unauthorized"}, 401)
                    return
                orders_list = _load_active_orders_list()
                sig = _get_active_orders_signature()
                self._send_json(
                    {
                        "ok": True,
                        "count": len(orders_list),
                        "max_id": sig["max_id"],
                        "latest_order_id": sig["latest_order_id"],
                        "html": _render_orders_list_only_html(orders_list),
                    },
                    200,
                )
                return
            cleared_oid = qs.get("cleared", [""])[0].strip()
            info_msg = (
                f"เคลียร์ออเดอร์ #{cleared_oid} ออกจากหน้าคิวแล้ว และสำรองข้อมูลไว้ในรายงานยอดขายเรียบร้อยครับ"
                if cleared_oid
                else ""
            )
            self._send_html(
                render_staff_orders_page(cfg, authenticated=is_staff, info_msg=info_msg),
                200,
            )
            return

        if path == "/staff":
            qs = parse_qs(raw_path.split("?", 1)[1]) if "?" in raw_path else {}
            saved_flag = qs.get("saved", [""])[0]
            undone_flag = qs.get("undone", [""])[0]
            unlocked_flag = qs.get("unlocked", [""])[0]
            locked_flag = qs.get("locked", [""])[0]
            info_msg = ""
            if saved_flag == "1":
                info_msg = "ยืนยันรหัสผ่านและบันทึกการตั้งค่าระบบเรียบร้อยแล้วครับ"
            elif undone_flag == "1":
                info_msg = "ย้อนกลับการตั้งค่าล่าสุด (Undo) เรียบร้อยแล้วครับ"
            elif unlocked_flag == "1":
                info_msg = "ปลดล็อกช่องแก้ไขด้วยรหัสพนักงานเรียบร้อยแล้วครับ"
            elif locked_flag == "1":
                info_msg = "ล็อกช่องแก้ไขกลับเรียบร้อยแล้วครับ"
            self._send_html(
                render_staff_page(
                    cfg,
                    authenticated=is_staff,
                    edit_unlocked=edit_unlocked,
                    info_msg=info_msg,
                ),
                200,
            )
            return

        if path == "/staff/logout":
            self._redirect(
                "/staff",
                {
                    "Set-Cookie": "robo_staff=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax",
                },
            )
            return

        if path.startswith("/receipt/"):
            oid = os.path.basename(path[len("/receipt/"):])
            order_obj = _find_order_by_id(oid)
            if not order_obj:
                self.send_response(404)
                self.end_headers()
                return
            self._send_html(_render_receipt_html(order_obj, cfg, include_actions=True), 200)
            return

        if path.startswith("/download-pdf/"):
            oid = os.path.basename(path[len("/download-pdf/"):]).replace(".pdf", "")
            order_obj = _find_order_by_id(oid)
            if not order_obj:
                self._send_html(
                    "ไม่พบข้อมูลออเดอร์นี้ กรุณาสร้างออเดอร์ใหม่ครับ",
                    404,
                )
                return
            try:
                pdf_bytes = build_pdf_bytes(order_obj, cfg)
                out_name = f"receipt_{order_obj['order_id']}.pdf"
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", f'attachment; filename="{out_name}"')
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(pdf_bytes)))
                self.end_headers()
                self.wfile.write(pdf_bytes)
            except Exception as exc:
                traceback.print_exc()
                self._send_html(f"สร้างไฟล์ PDF ไม่สำเร็จ: {html.escape(str(exc))}", 500)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        cfg = _load_settings()
        path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "")

        if path == "/staff/login":
            fields = _extract_form_fields(body, content_type)
            password = fields.get("password", "")

            if hmac.compare_digest(password, cfg["staff_password"]):
                cookie_val = (
                    f"robo_staff={_make_staff_cookie_value(cfg['staff_password'])}; "
                    f"Path=/; HttpOnly; SameSite=Lax"
                )
                self._redirect("/staff", {"Set-Cookie": cookie_val})
            else:
                self._send_html(
                    _render_staff_login_page(cfg["shop_name"], error_msg="รหัสผ่านไม่ถูกต้องครับ"),
                    401,
                )
            return

        if path == "/staff/orders/clear":
            cookie_hdr = self.headers.get("Cookie", "")
            if not _is_staff_authenticated(cookie_hdr, cfg["staff_password"]):
                self._send_html(
                    _render_staff_login_page(cfg["shop_name"], error_msg="กรุณาเข้าสู่ระบบก่อนครับ"),
                    401,
                )
                return
            fields = _extract_form_fields(body, content_type)
            raw_pk = fields.get("order_pk_id", "0").strip()
            pk_id = int(raw_pk) if raw_pk.isdigit() else 0
            if pk_id > 0:
                cleared_obj = _clear_order_atomic(pk_id, cfg)
                if cleared_obj:
                    self._redirect(f"/staff/orders?cleared={quote(cleared_obj['order_id'])}")
                    return
            self._redirect("/staff/orders")
            return

        if path == "/staff/unlock":
            cookie_hdr = self.headers.get("Cookie", "")
            if not _is_staff_authenticated(cookie_hdr, cfg["staff_password"]):
                self._send_html(
                    _render_staff_login_page(cfg["shop_name"], error_msg="กรุณาเข้าสู่ระบบก่อนครับ"),
                    401,
                )
                return

            fields = _extract_form_fields(body, content_type)
            action_mode = fields.get("action_mode", "unlock").strip()
            if action_mode == "lock":
                self._redirect(
                    "/staff?locked=1",
                    {"Set-Cookie": "robo_edit=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"},
                )
                return

            unlock_pass = fields.get("unlock_password", "")
            if not hmac.compare_digest(unlock_pass, cfg["staff_password"]):
                self._send_html(
                    render_staff_page(
                        cfg,
                        authenticated=True,
                        edit_unlocked=False,
                        error_msg="รหัสพนักงานไม่ถูกต้อง — ยังคงล็อกช่องแก้ไขไว้ครับ",
                    ),
                    401,
                )
                return

            unlock_cookie = (
                f"robo_edit={_make_edit_unlock_cookie_value(cfg['staff_password'])}; "
                f"Path=/; HttpOnly; SameSite=Lax"
            )
            self._redirect("/staff?unlocked=1", {"Set-Cookie": unlock_cookie})
            return

        if path == "/staff/settings/undo":
            cookie_hdr = self.headers.get("Cookie", "")
            if not _is_staff_authenticated(cookie_hdr, cfg["staff_password"]):
                self._send_html(
                    _render_staff_login_page(cfg["shop_name"], error_msg="กรุณาเข้าสู่ระบบก่อนครับ"),
                    401,
                )
                return
            edit_unlocked = _is_edit_unlocked(cookie_hdr, cfg["staff_password"])
            try:
                ok = _undo_last_settings(cfg)
                if not ok:
                    self._send_html(
                        render_staff_page(
                            cfg,
                            authenticated=True,
                            edit_unlocked=edit_unlocked,
                            error_msg="ไม่มีประวัติการตั้งค่าก่อนหน้าให้ย้อนกลับครับ",
                        ),
                        400,
                    )
                    return
                self._redirect("/staff?undone=1")
            except Exception as exc:
                traceback.print_exc()
                self._send_html(
                    render_staff_page(
                        cfg,
                        authenticated=True,
                        edit_unlocked=edit_unlocked,
                        error_msg=f"ย้อนกลับการตั้งค่าไม่สำเร็จ: {exc}",
                    ),
                    500,
                )
            return

        if path == "/staff/settings":
            cookie_hdr = self.headers.get("Cookie", "")
            if not _is_staff_authenticated(cookie_hdr, cfg["staff_password"]):
                self._send_html(
                    _render_staff_login_page(cfg["shop_name"], error_msg="กรุณาเข้าสู่ระบบก่อนตั้งค่าครับ"),
                    401,
                )
                return

            if not _is_edit_unlocked(cookie_hdr, cfg["staff_password"]):
                self._send_html(
                    render_staff_page(
                        cfg,
                        authenticated=True,
                        edit_unlocked=False,
                        error_msg="กรุณาปลดล็อกโดยรหัสพนักงานก่อนแก้ไขและบันทึกครับ",
                    ),
                    403,
                )
                return

            try:
                fields = _extract_form_fields(body, content_type)
                confirm_pass = fields.get("confirm_password", "")
                if not hmac.compare_digest(confirm_pass, cfg["staff_password"]):
                    self._send_html(
                        render_staff_page(
                            cfg,
                            authenticated=True,
                            edit_unlocked=True,
                            error_msg="รหัสผ่านยืนยันไม่ถูกต้อง — ข้อมูลยังไม่ถูกบันทึกครับ",
                        ),
                        401,
                    )
                    return

                shop_name = fields.get("shop_name", "").strip()
                shop_address = fields.get("shop_address", "").strip()
                shop_phone = fields.get("shop_phone", "").strip()
                promptpay_id = fields.get("promptpay_id", "").strip()
                bank_name = fields.get("bank_name", "").strip()
                bank_account_number = fields.get("bank_account_number", "").strip()
                bank_account_name = fields.get("bank_account_name", "").strip()

                if not all([shop_name, shop_address, shop_phone, promptpay_id, bank_name, bank_account_number, bank_account_name]):
                    self._send_html(
                        render_staff_page(
                            cfg,
                            authenticated=True,
                            edit_unlocked=True,
                            error_msg="กรุณากรอกข้อมูลร้านและการโอนเงินให้ครบถ้วนครับ",
                        ),
                        400,
                    )
                    return

                era_raw = fields.get("calendar_era", "BE").strip().upper()
                calendar_era = era_raw if era_raw in ("AD", "BE") else "BE"

                tf_raw = fields.get("time_format", "24h").strip().lower()
                time_format = tf_raw if tf_raw in ("12h", "24h") else "24h"

                tz_offset_minutes = max(-840, min(840, int(fields.get("tz_offset_minutes", "420").strip() or "420")))
                table_count = max(1, min(200, int(fields.get("table_count", "20").strip() or "20")))
                temp_hot_add = max(0, min(500, int(fields.get("temp_hot_add", "0").strip() or "0")))
                temp_iced_add = max(0, min(500, int(fields.get("temp_iced_add", "5").strip() or "5")))
                temp_frappe_add = max(0, min(500, int(fields.get("temp_frappe_add", "15").strip() or "15")))

                updated_menu = []
                idx = 0
                while f"menu_name_{idx}" in fields:
                    m_name = fields.get(f"menu_name_{idx}", "").strip()
                    m_price_raw = fields.get(f"menu_price_{idx}", "0").strip()
                    m_price = int(m_price_raw) if m_price_raw.isdigit() else 0
                    m_active = fields.get(f"menu_active_{idx}") == "1"
                    if m_name and m_price > 0:
                        updated_menu.append({"name": m_name, "price": m_price, "active": m_active})
                    idx += 1

                if not any(m["active"] for m in updated_menu):
                    self._send_html(
                        render_staff_page(
                            cfg,
                            authenticated=True,
                            edit_unlocked=True,
                            error_msg="ต้องเปิดขายเมนูอย่างน้อย 1 รายการครับ",
                        ),
                        400,
                    )
                    return

                snap_before = _snapshot_for_undo(cfg)
                new_pass = fields.get("new_staff_password", "").strip()
                updates = {
                    "shop_name": shop_name,
                    "shop_address": shop_address,
                    "shop_phone": shop_phone,
                    "promptpay_id": promptpay_id,
                    "bank_name": bank_name,
                    "bank_account_number": bank_account_number,
                    "bank_account_name": bank_account_name,
                    "table_count": table_count,
                    "temp_hot_add": temp_hot_add,
                    "temp_iced_add": temp_iced_add,
                    "temp_frappe_add": temp_frappe_add,
                    "calendar_era": calendar_era,
                    "time_format": time_format,
                    "tz_offset_minutes": tz_offset_minutes,
                }
                _save_settings(
                    updates,
                    new_menu=updated_menu,
                    new_password=new_pass,
                    prev_snapshot_json=snap_before,
                )
                refreshed_cfg = _load_settings()

                extra_hdr = None
                if new_pass:
                    extra_hdr = {
                        "Set-Cookie": (
                            f"robo_staff={_make_staff_cookie_value(refreshed_cfg['staff_password'])}; "
                            f"Path=/; HttpOnly; SameSite=Lax"
                        )
                    }
                self._redirect("/staff?saved=1", extra_hdr)
            except Exception as exc:
                traceback.print_exc()
                self._send_html(
                    render_staff_page(
                        cfg,
                        authenticated=True,
                        edit_unlocked=True,
                        error_msg=f"บันทึกการตั้งค่าไม่สำเร็จ: {exc}",
                    ),
                    500,
                )
            return

        if path != "/order":
            self.send_response(404)
            self.end_headers()
            return

        try:
            fields = parse_multipart(body, content_type)
            contact_phone = fields.get("contact_phone", "").strip()
            if not (contact_phone.isdigit() and len(contact_phone) == 10):
                self._send_html(
                    render_main_page(cfg, "กรุณากรอกเบอร์โทรติดต่อเป็นตัวเลข 10 ตัวเท่านั้นครับ"),
                    400,
                )
                return

            raw_table_no = fields.get("table_no", "").strip()
            table_numbers = _get_table_numbers(cfg)
            table_no = raw_table_no if raw_table_no in table_numbers else ""

            if not table_no:
                self._send_html(
                    render_main_page(cfg, "กรุณาเลือกเลขโต๊ะจากรายการดร็อปดาวน์ก่อนครับ"),
                    400,
                )
                return

            temp_options = _get_temp_options(cfg)
            active_menu = _get_active_menu(cfg)
            temp_price_map = {label: add_price for label, add_price in temp_options}
            default_temp = temp_options[1][0] if len(temp_options) > 1 else temp_options[0][0]
            default_sweet = SWEET_OPTIONS[0] if SWEET_OPTIONS else "หวานปกติ"
            selected_items = []
            total = 0
            for idx, (name, base_price) in enumerate(active_menu):
                qty_str = fields.get(f"qty_{idx}", "0").strip()
                qty = int(qty_str) if qty_str.isdigit() else 0
                if qty > 0:
                    temp_label = fields.get(f"temp_{idx}", default_temp).strip()
                    if temp_label not in temp_price_map:
                        temp_label = default_temp
                    sweet_label = fields.get(f"sweet_{idx}", default_sweet).strip()
                    if sweet_label not in SWEET_OPTIONS:
                        sweet_label = default_sweet
                    unit_price = base_price + temp_price_map[temp_label]
                    subtotal = unit_price * qty
                    total += subtotal
                    selected_items.append((name, temp_label, sweet_label, qty, unit_price, subtotal))

            if not selected_items or total <= 0:
                self._send_html(render_main_page(cfg, "กรุณาเลือกเมนูกาแฟอย่างน้อย 1 แก้วครับ"), 400)
                return

            order = _create_order_atomic(cfg, contact_phone, table_no, selected_items, total)

            self._send_html(
                render_main_page(
                    cfg,
                    f"ยืนยันออเดอร์และสร้างใบเสร็จแล้ว (#{order['order_id']})",
                    latest_order=order,
                ),
                200,
            )
        except Exception as exc:
            traceback.print_exc()
            self._send_html(render_main_page(cfg, f"เกิดข้อผิดพลาดระหว่างสั่งซื้อ: {exc}"), 500)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    _init_db()
    server = HTTPServer(("0.0.0.0", PORT), CoffeeHandler)
    print(f"เปิดเว็บสำเร็จ! เข้าลิงก์นี้ในเบราว์เซอร์: http://127.0.0.1:{PORT}")
    print("กดปุ่ม Stop ในแอปเมื่อต้องการหยุดเซิร์ฟเวอร์")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
