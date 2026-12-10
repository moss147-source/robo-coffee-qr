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
from urllib.parse import parse_qs, quote, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
    "shop_phone": "02-999-8888",
    "shop_address": "123 Coffee Rd., Barista Subdistrict Caffeine District, Bangkok 10110",
    "calendar_era": "BE",
    "time_format": "24h",
    "tz_offset_minutes": 420,
    "promptpay_id": "0812345678",
    "bank_name": "กสิกรไทย",
    "bank_account_number": "1234567890",
    "bank_account_name": "ROBO COFFEE",
    "table_count": 9,
    "temp_hot_add": 0,
    "temp_iced_add": 5,
    "temp_frappe_add": 15,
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

SWEET_OPTIONS = ["หวานปกติ", "หวานน้อย", "ไม่หวาน"]
TEMP_EN_MAP = {"ร้อน": "Hot", "เย็น": "Iced", "ปั่น": "Frappe", "Hot": "Hot", "Iced": "Iced", "Frappe": "Frappe"}
SWEET_EN_MAP = {
    "หวานปกติ": "Normal Sweet",
    "หวานน้อย": "Less Sweet",
    "ไม่หวาน": "Unsweetened",
    "Normal Sweet": "Normal Sweet",
    "Less Sweet": "Less Sweet",
    "Unsweetened": "Unsweetened",
}
TEMP_TH_MAP = {"Hot": "ร้อน", "Iced": "เย็น", "Frappe": "ปั่น", "ร้อน": "ร้อน", "เย็น": "เย็น", "ปั่น": "ปั่น"}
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
    '<g transform="translate(32,34) rotate(-28)"><ellipse cx="0" cy="0" rx="14" ry="20"/><path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(102,42) rotate(32)"><ellipse cx="0" cy="0" rx="13" ry="19" fill="#5c3d28"/><path d="M0 -17 C-3.5 -6, 3.5 6, 0 17" stroke="#fffaf5" stroke-width="2.2" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(68,96) rotate(-14)"><ellipse cx="0" cy="0" rx="14" ry="20" fill="#7f5539"/><path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(116,112) rotate(48)"><ellipse cx="0" cy="0" rx="11" ry="16" fill="#432818"/><path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(18,116) rotate(22)"><ellipse cx="0" cy="0" rx="11" ry="16" fill="#6f4e37"/><path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/></g>'
    "</g></svg>"
)
COFFEE_BEANS_BG_DATA_URI = f"data:image/svg+xml;utf8,{quote(COFFEE_BEANS_BG_SVG)}"

BANNER_COFFEE_SVG = """
<svg viewBox="0 0 460 112" width="100%" height="106" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Robotic Coffee Bar Banner">
  <defs><linearGradient id="coffeeBannerBg" x1="0" y1="0" x2="460" y2="112" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#f3e5d8"/><stop offset="55%" stop-color="#e6ccb2"/><stop offset="100%" stop-color="#ddb892"/></linearGradient></defs>
  <rect x="0" y="0" width="460" height="112" rx="12" fill="url(#coffeeBannerBg)"/>
  <circle cx="54" cy="24" r="24" fill="#b08968" fill-opacity="0.25"/><circle cx="406" cy="86" r="30" fill="#7f5539" fill-opacity="0.22"/>
  <rect x="18" y="92" width="424" height="6" rx="3" fill="#432818" fill-opacity="0.22"/><path d="M24 94 H436" stroke="#432818" stroke-width="2.5" stroke-linecap="round"/>
  <rect x="74" y="26" width="66" height="66" rx="10" fill="#fffaf5" stroke="#432818" stroke-width="2.2"/>
  <rect x="81" y="33" width="52" height="12" rx="4" fill="#ede0d4" stroke="#7f5539" stroke-width="1.4"/>
  <circle cx="92" cy="39" r="2.8" fill="#6f4e37"/><circle cx="105" cy="39" r="2.8" fill="#432818"/><rect x="116" y="36.5" width="8" height="5" rx="1.2" fill="#b08968"/>
  <rect x="95" y="53" width="24" height="5" rx="2" fill="#432818"/><path d="M107 58 V70" stroke="#7f5539" stroke-width="2.2" stroke-linecap="round"/><path d="M97 74 H117 L114.5 92 H99.5 Z" fill="#ede0d4" stroke="#432818" stroke-width="1.8"/>
  <line x1="258" y1="8" x2="258" y2="18" stroke="#432818" stroke-width="2.5" stroke-linecap="round"/><circle cx="258" cy="8" r="4.2" fill="#9c6644" stroke="#432818" stroke-width="1.8"/>
  <rect x="227" y="18" width="62" height="35" rx="10" fill="#fffaf5" stroke="#432818" stroke-width="2.5"/><rect x="234" y="24" width="48" height="22" rx="6" fill="#f5ebe0" stroke="#b08968" stroke-width="1.3"/>
  <circle cx="247" cy="34" r="4" fill="#432818"/><circle cx="269" cy="34" r="4" fill="#432818"/><circle cx="248.2" cy="32.8" r="1.3" fill="#fffaf5"/><circle cx="270.2" cy="32.8" r="1.3" fill="#fffaf5"/>
  <path d="M251 41 Q258 45.5 265 41" stroke="#432818" stroke-width="2" stroke-linecap="round" fill="none"/>
  <rect x="233" y="55" width="50" height="35" rx="8" fill="#fffaf5" stroke="#432818" stroke-width="2.2"/><rect x="244" y="62" width="28" height="10" rx="3.5" fill="#e6ccb2" stroke="#7f5539" stroke-width="1.3"/>
  <path d="M283 62 L316 51" stroke="#432818" stroke-width="3.5" stroke-linecap="round"/><circle cx="318" cy="50.5" r="4" fill="#9c6644" stroke="#432818" stroke-width="1.8"/>
  <path d="M314 45 L331 45 L328.5 57 L316.5 57 Z" fill="#ede0d4" stroke="#432818" stroke-width="1.8"/><path d="M331 47.5 C335.5 47.5, 335.5 53.5, 331 53.5" stroke="#432818" stroke-width="1.8" fill="none"/>
  <path d="M313 51 C307 54.5, 307 62, 311 68" stroke="#7f5539" stroke-width="2" stroke-linecap="round" fill="none"/><path d="M233 63 L214 71" stroke="#432818" stroke-width="3" stroke-linecap="round"/>
  <path d="M302 71 H322 L319.5 92 H304.5 Z" fill="#fffaf5" stroke="#432818" stroke-width="2"/><path d="M322 75 C326.5 75, 326.5 85, 322 85" stroke="#432818" stroke-width="1.8" fill="none"/>
  <path d="M308 65 C306.5 61, 309.5 59, 308 55" stroke="#6f4e37" stroke-width="1.6" stroke-linecap="round" fill="none"/><path d="M315 65 C313.5 61, 316.5 59, 315 55" stroke="#6f4e37" stroke-width="1.6" stroke-linecap="round" fill="none"/>
</svg>
"""

SHARED_STYLES = """
  * { box-sizing: border-box; }
  body { font-family: "Noto Sans Thai", "Tahoma", sans-serif; margin: 0 auto; padding: 14px 14px 32px 14px; background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%); color: #2b1810; }
  .card { background: #fffaf5; border: 2px solid #432818; border-radius: 16px; padding: 14px 16px; margin-bottom: 14px; box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14); }
  .top-hdr { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1.5px solid #ddb892; }
  h2 { margin: 0; font-size: 18px; color: #2b1810; }
  h3 { margin: 14px 0 8px 0; font-size: 14px; color: #432818; border-left: 4px solid #6f4e37; padding-left: 8px; }
  .nav-links { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .nav-btn { background: #432818; color: #fffaf5; text-decoration: none; padding: 6px 11px; border-radius: 8px; font-size: 12px; font-weight: bold; border: none; cursor: pointer; }
  .nav-btn.sec { background: #f7efe6; color: #432818; border: 1px solid #7f5539; }
  .msg { background: #ede0d4; border: 1.5px solid #432818; color: #2b1810; padding: 8px 12px; border-radius: 10px; font-size: 12.5px; font-weight: bold; margin-bottom: 12px; }
  .msg.err { background: #f8e3dc; border-color: #7c2d12; color: #7c2d12; }
  .staff-order-card { background: #fdf8f2; border: 1.5px solid #ddb892; border-radius: 12px; padding: 10px 12px; margin-bottom: 10px; font-size: 12.5px; color: #2b1810; }
  .staff-order-top { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
  .sum-pill { background: #e6ccb2; border: 1px solid #7f5539; padding: 2px 9px; border-radius: 999px; font-weight: bold; color: #2b1810; }
  .staff-order-sub { font-size: 12px; color: #432818; margin-top: 4px; }
  .empty-box { background: #f7efe6; border: 1px dashed #b08968; border-radius: 10px; padding: 14px; text-align: center; font-size: 12.5px; color: #2b1810; }
"""


def _clamp_int(val, lo: int, hi: int, default: int) -> int:
    try:
        v = int(str(val).strip())
        return max(lo, min(hi, v))
    except Exception:
        return default


def _get_shop_tz(cfg: dict) -> timezone:
    return timezone(timedelta(minutes=_clamp_int(cfg.get("tz_offset_minutes"), -840, 840, 420)))


def _now_shop_dt(cfg: dict = None) -> datetime:
    return datetime.now(_get_shop_tz(cfg or {}))


def _now_shop_str(cfg: dict) -> str:
    dt = _now_shop_dt(cfg)
    yr = dt.year + 543 if str(cfg.get("calendar_era", "BE")).upper() == "BE" else dt.year
    tp = dt.strftime("%H:%M:%S") if str(cfg.get("time_format", "24h")).lower() == "24h" else dt.strftime("%I:%M:%S %p")
    return f"{yr:04d}-{dt.month:02d}-{dt.day:02d} {tp}"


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
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS daily_sequences (order_date TEXT PRIMARY KEY, last_seq INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_date TEXT NOT NULL, seq_num INTEGER NOT NULL,
            order_id TEXT NOT NULL, created_at TEXT NOT NULL, contact_phone TEXT NOT NULL,
            table_no TEXT NOT NULL, items_json TEXT NOT NULL, total INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'active', cleared_at TEXT NOT NULL DEFAULT '', UNIQUE(order_date, seq_num)
        );
        CREATE TABLE IF NOT EXISTS orders_archive (
            id INTEGER PRIMARY KEY AUTOINCREMENT, source_order_id_pk INTEGER, order_date TEXT NOT NULL,
            seq_num INTEGER NOT NULL, order_id TEXT NOT NULL, created_at TEXT NOT NULL,
            contact_phone TEXT NOT NULL, table_no TEXT NOT NULL, items_json TEXT NOT NULL,
            total INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'active', cleared_at TEXT NOT NULL DEFAULT '',
            event_type TEXT NOT NULL, recorded_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS shop_settings (setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL);
        """
    )
    cols = {str(r["name"]) for r in conn.execute("PRAGMA table_info(orders);").fetchall()}
    for col, ddl in (("status", "TEXT NOT NULL DEFAULT 'active'"), ("cleared_at", "TEXT NOT NULL DEFAULT ''")):
        if col not in cols:
            conn.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl};")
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
        c = _get_db_conn()
        try:
            c.commit()
        finally:
            c.close()


def _upsert_settings_rows(conn: sqlite3.Connection, kv_items: list) -> None:
    conn.executemany(
        "INSERT INTO shop_settings (setting_key, setting_value) VALUES (?, ?) "
        "ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value;",
        [(str(k), str(v)) for k, v in kv_items],
    )


def _load_settings() -> dict:
    cfg = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULT_SETTINGS.items()}
    cfg["menu"] = [dict(m) for m in DEFAULT_SETTINGS["menu"]]
    cfg.update({"staff_password": DEFAULT_STAFF_PASSWORD, "prev_settings_json": ""})
    with DB_LOCK:
        c = _get_db_conn()
        try:
            rows = c.execute("SELECT setting_key, setting_value FROM shop_settings;").fetchall()
        finally:
            c.close()
    raw = {str(r["setting_key"]): str(r["setting_value"]) for r in rows}
    for k in (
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
        if raw.get(k, "").strip():
            cfg[k] = raw[k].strip()
    if raw.get("calendar_era", "").strip().upper() in ("AD", "BE"):
        cfg["calendar_era"] = raw["calendar_era"].strip().upper()
    if raw.get("time_format", "").strip().lower() in ("12h", "24h"):
        cfg["time_format"] = raw["time_format"].strip().lower()
    for k, lo, hi in (
        ("tz_offset_minutes", -840, 840),
        ("table_count", 1, 200),
        ("temp_hot_add", 0, 500),
        ("temp_iced_add", 0, 500),
        ("temp_frappe_add", 0, 500),
    ):
        if k in raw:
            cfg[k] = _clamp_int(raw[k], lo, hi, cfg[k])
    if "menu_json" in raw:
        try:
            parsed = json.loads(raw["menu_json"])
            cleaned = [
                {
                    "name": str(i.get("name", "")).strip(),
                    "price": int(i.get("price", 0)),
                    "active": bool(i.get("active", True)),
                }
                for i in parsed
                if isinstance(i, dict) and str(i.get("name", "")).strip() and int(i.get("price", 0)) > 0
            ]
            if cleaned:
                cfg["menu"] = cleaned
        except Exception:
            pass
    return cfg


def _cfg_payload(cfg: dict) -> dict:
    return {k: cfg.get(k) for k in DEFAULT_SETTINGS}


def _export_settings_text(cfg: dict) -> str:
    return json.dumps(_cfg_payload(cfg), ensure_ascii=False, indent=2)


def _save_settings(updates: dict, new_menu: list = None, new_password: str = "", prev_snapshot_json: str = "") -> None:
    with DB_LOCK:
        c = _get_db_conn()
        try:
            c.execute("BEGIN IMMEDIATE;")
            if prev_snapshot_json:
                _upsert_settings_rows(c, [("prev_settings_json", prev_snapshot_json)])
            _upsert_settings_rows(c, list(updates.items()))
            if new_menu is not None:
                _upsert_settings_rows(c, [("menu_json", json.dumps(new_menu, ensure_ascii=False))])
            if new_password:
                _upsert_settings_rows(c, [("staff_password", new_password)])
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()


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
    updates = {k: prev[k] for k in DEFAULT_SETTINGS if k != "menu" and k in prev}
    restored_menu = prev.get("menu") if isinstance(prev.get("menu"), list) else None
    with DB_LOCK:
        c = _get_db_conn()
        try:
            c.execute("BEGIN IMMEDIATE;")
            _upsert_settings_rows(c, list(updates.items()))
            if restored_menu is not None:
                _upsert_settings_rows(c, [("menu_json", json.dumps(restored_menu, ensure_ascii=False))])
            c.execute("DELETE FROM shop_settings WHERE setting_key = 'prev_settings_json';")
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    return True


def _get_table_numbers(cfg: dict) -> list:
    return [str(i) for i in range(1, int(cfg.get("table_count", 20)) + 1)]


def _get_temp_options(cfg: dict) -> list:
    return [
        ("ร้อน", int(cfg.get("temp_hot_add", 0))),
        ("เย็น", int(cfg.get("temp_iced_add", 5))),
        ("ปั่น", int(cfg.get("temp_frappe_add", 15))),
    ]


def _get_active_menu(cfg: dict) -> list:
    return [(str(m["name"]), int(m["price"])) for m in cfg.get("menu", []) if m.get("active", True)]


def _create_order_atomic(cfg: dict, contact_phone: str, table_no: str, selected_items: list, total: int) -> dict:
    today_str, created_at = _today_shop_str(cfg), _now_shop_str(cfg)
    items_json = json.dumps(selected_items, ensure_ascii=False)
    clean_phone = (contact_phone or "").strip() or "-"
    clean_table = (table_no or "").strip() or "-"
    with DB_LOCK:
        c = _get_db_conn()
        try:
            c.execute("BEGIN IMMEDIATE;")
            r1 = c.execute("SELECT last_seq FROM daily_sequences WHERE order_date = ?;", (today_str,)).fetchone()
            r2 = c.execute("SELECT COALESCE(MAX(seq_num), 0) AS max_seq FROM orders WHERE order_date = ?;", (today_str,)).fetchone()
            next_seq = max(int(r1["last_seq"]) if r1 else 0, int(r2["max_seq"]) if r2 else 0) + 1
            order_id = f"{next_seq:05d}" if next_seq <= 99999 else str(next_seq)
            c.execute(
                "INSERT INTO daily_sequences (order_date, last_seq) VALUES (?, ?) "
                "ON CONFLICT(order_date) DO UPDATE SET last_seq = excluded.last_seq;",
                (today_str, next_seq),
            )
            cur = c.execute(
                "INSERT INTO orders (order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', '');",
                (today_str, next_seq, order_id, created_at, clean_phone, clean_table, items_json, total),
            )
            pk_id = cur.lastrowid
            c.execute(
                "INSERT INTO orders_archive (source_order_id_pk, order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at, event_type, recorded_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', '', 'created', ?);",
                (pk_id, today_str, next_seq, order_id, created_at, clean_phone, clean_table, items_json, total, created_at),
            )
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    order = {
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
    }
    _append_backup_jsonl({"event": "created", **order})
    return order


def _list_orders(limit: int = 40) -> list:
    with DB_LOCK:
        c = _get_db_conn()
        try:
            rows = c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?;", (limit,)).fetchall()
        finally:
            c.close()
    result = []
    for r in rows:
        item = dict(r)
        try:
            item["items"] = json.loads(item.get("items_json") or "[]")
        except Exception:
            item["items"] = []
        result.append(item)
    return result


def _make_staff_token(password: str) -> str:
    return hmac.new(STAFF_TOKEN_SECRET.encode("utf-8"), password.encode("utf-8"), hashlib.sha256).hexdigest()


def _parse_cookies(cookie_hdr: str) -> dict:
    out = {}
    for part in (cookie_hdr or "").split(";"):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _is_staff_authed(headers, cfg: dict) -> bool:
    cookies = _parse_cookies(headers.get("Cookie", ""))
    expected = _make_staff_token(str(cfg.get("staff_password", DEFAULT_STAFF_PASSWORD)))
    return hmac.compare_digest(cookies.get("robo_staff", ""), expected)


def _render_customer_page(cfg: dict, last_order: dict = None, err_msg: str = "") -> str:
    shop_name = html.escape(str(cfg.get("shop_name", "ROBO COFFEE")))
    shop_phone = html.escape(str(cfg.get("shop_phone", "")))
    shop_address = html.escape(str(cfg.get("shop_address", "")))
    promptpay = html.escape(_strip_hyphens(str(cfg.get("promptpay_id", ""))))
    bank_name = html.escape(str(cfg.get("bank_name", "")))
    bank_acc = html.escape(_strip_hyphens(str(cfg.get("bank_account_number", ""))))
    bank_holder = html.escape(str(cfg.get("bank_account_name", "")))

    table_opts = ['<option value="">เลือกเลขโต๊ะ</option>'] + [
        f'<option value="{html.escape(t)}">โต๊ะที่ {html.escape(t)}</option>' for t in _get_table_numbers(cfg)
    ]
    tables_html = "\n".join(table_opts)

    menu_cards = []
    for idx, (m_name, m_price) in enumerate(_get_active_menu(cfg)):
        esc_name = html.escape(m_name)
        js_name = json.dumps(m_name, ensure_ascii=False)
        menu_cards.append(
            f"""
            <div class="menu-item-card" onclick="addMenuToCart({idx}, {js_name}, {int(m_price)})">
              <div class="m-name">{esc_name}</div>
              <div class="m-price">{int(m_price)} บาท</div>
              <button type="button" class="m-add-btn">+ เพิ่ม</button>
            </div>
            """
        )
    menu_html = "\n".join(menu_cards) if menu_cards else '<div class="empty-box">ยังไม่มีเมนูที่เปิดขาย</div>'

    temp_buttons = []
    for idx, (t_label, t_add) in enumerate(_get_temp_options(cfg)):
        chk = "checked" if idx == 0 else ""
        add_txt = f" (+{t_add})" if t_add > 0 else ""
        temp_buttons.append(
            f'<label class="choice-pill"><input type="radio" name="opt_temp" value="{html.escape(t_label)}" data-add="{t_add}" {chk} onchange="syncChoicePills()"> {html.escape(t_label)}{add_txt}</label>'
        )
    temp_html = "\n".join(temp_buttons)

    sweet_buttons = []
    for idx, s_label in enumerate(SWEET_OPTIONS):
        chk = "checked" if idx == 0 else ""
        sweet_buttons.append(
            f'<label class="choice-pill"><input type="radio" name="opt_sweet" value="{html.escape(s_label)}" {chk} onchange="syncChoicePills()"> {html.escape(s_label)}</label>'
        )
    sweet_html = "\n".join(sweet_buttons)

    receipt_html = ""
    if last_order:
        lines_html = []
        for it in last_order.get("items", []):
            name_txt = html.escape(str(it.get("name", "")))
            temp_txt = html.escape(str(it.get("temp", "")))
            sweet_txt = html.escape(str(it.get("sweet", "")))
            qty_val = _clamp_int(it.get("qty"), 1, 1000, 1)
            sub_val = _clamp_int(it.get("subtotal"), 0, 1000000, 0)
            lines_html.append(f"<li>{name_txt} ({temp_txt}, {sweet_txt}) x {qty_val} = {sub_val} บาท</li>")
        receipt_html = f"""
        <div class="receipt-box" style="background-image: url('{COFFEE_BEANS_BG_DATA_URI}');">
          <div class="rc-title">{shop_name}</div>
          <div class="rc-sub">{shop_address} | โทร {shop_phone}</div>
          <div class="rc-meta">คิวที่ #{html.escape(str(last_order.get('order_id', '')))} | โต๊ะที่ {html.escape(str(last_order.get('table_no', '')))} | เบอร์ {html.escape(str(last_order.get('contact_phone', '')))}</div>
          <div class="rc-meta">เวลา: {html.escape(str(last_order.get('created_at', '')))}</div>
          <ul class="rc-list">{''.join(lines_html)}</ul>
          <div class="rc-total">ยอดรวมทั้งหมด: {_clamp_int(last_order.get('total'), 0, 1000000, 0)} บาท</div>
        </div>
        """

    err_html = f'<div class="msg err">{html.escape(err_msg)}</div>' if err_msg else ""

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{shop_name}</title>
  <style>
    {SHARED_STYLES}
    body {{
      max-width: 1260px;
      width: 100%;
      padding: 12px 16px 28px 16px;
      background-image: url('{COFFEE_BEANS_BG_DATA_URI}'), linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
      overflow-x: hidden;
    }}
    .banner-box {{
      background: #fffaf5;
      border: 2px solid #432818;
      border-radius: 16px;
      padding: 10px 12px;
      margin-bottom: 12px;
      box-shadow: 0 6px 20px rgba(67, 40, 24, 0.14);
    }}
    .view-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
    }}
    .view-btns {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      align-items: center;
    }}
    .view-btn {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
      border-radius: 8px;
      padding: 5px 11px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .view-btn.active {{
      background: #432818;
      color: #fffaf5;
    }}
    .pc-layout {{
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(350px, 1fr);
      gap: 14px;
      align-items: start;
    }}
    .pc-left-col > .card + .card {{
      margin-top: 12px;
    }}
    .pc-right-col {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      position: sticky;
      top: 12px;
    }}
    .form-row-2 {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }}
    label {{
      display: block;
      font-size: 13px;
      font-weight: bold;
      color: #432818;
      margin-bottom: 4px;
    }}
    input[type="tel"], select {{
      width: 100%;
      padding: 9px 10px;
      border-radius: 9px;
      border: 1.5px solid #7f5539;
      background: #ffffff;
      color: #2b1810;
      font-size: 14px;
    }}
    .opt-group {{
      margin-bottom: 10px;
    }}
    .opt-row {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 6px;
    }}
    .choice-pill {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      padding: 7px 6px;
      border-radius: 8px;
      border: 1.5px solid #7f5539;
      background: #f7efe6;
      color: #2b1810;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
      margin: 0;
      text-align: center;
    }}
    .choice-pill input {{
      display: none;
    }}
    .choice-pill.selected {{
      background: #432818;
      color: #fffaf5;
    }}
    .menu-grid-pc {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
    }}
    .menu-item-card {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 12px;
      padding: 10px;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 6px;
    }}
    .menu-item-card:hover {{
      border-color: #432818;
      background: #f7efe6;
    }}
    .m-name {{
      font-weight: bold;
      font-size: 13.5px;
      color: #2b1810;
    }}
    .m-price {{
      font-size: 12.5px;
      font-weight: bold;
      color: #6f4e37;
    }}
    .m-add-btn {{
      background: #432818;
      color: #fffaf5;
      border: none;
      border-radius: 7px;
      padding: 5px 8px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
      width: 100%;
    }}
    .cart-box {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 10px;
      padding: 10px;
      min-height: 76px;
    }}
    .cart-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      padding: 6px 0;
      border-bottom: 1px dashed #ddb892;
      font-size: 12.5px;
    }}
    .cart-row:last-child {{
      border-bottom: none;
    }}
    .qty-mini-btn {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
      border-radius: 6px;
      padding: 2px 7px;
      font-size: 12px;
      font-weight: bold;
      cursor: pointer;
    }}
    .pay-box {{
      background: #fdf8f2;
      border: 1.5px solid #ddb892;
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 12.5px;
      line-height: 1.55;
    }}
    .submit-btn {{
      width: 100%;
      padding: 11px 14px;
      border-radius: 10px;
      border: none;
      background: #432818;
      color: #fffaf5;
      font-size: 14px;
      font-weight: bold;
      cursor: pointer;
      margin-top: 10px;
    }}
    .receipt-box {{
      margin-top: 12px;
      padding: 12px 14px;
      border-radius: 12px;
      border: 2px solid #432818;
      background-color: #fffaf5;
      font-size: 12.5px;
    }}
    .rc-title {{
      font-size: 15px;
      font-weight: bold;
      color: #2b1810;
    }}
    .rc-sub, .rc-meta {{
      font-size: 12px;
      color: #432818;
      margin-top: 3px;
    }}
    .rc-list {{
      margin: 8px 0;
      padding-left: 18px;
    }}
    .rc-total {{
      font-size: 14px;
      font-weight: bold;
      color: #2b1810;
      border-top: 1.5px dashed #7f5539;
      padding-top: 8px;
    }}
    img, svg {{ max-width: 100%; height: auto; }}

    body[data-view="landscape"] .pc-layout {{
      grid-template-columns: minmax(0, 1.35fr) minmax(350px, 1fr);
    }}
    body[data-view="landscape"] .pc-right-col {{
      position: sticky;
      top: 12px;
    }}
    body[data-view="landscape"] .menu-grid-pc {{
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }}

    body[data-view="portrait"] .pc-layout {{
      grid-template-columns: minmax(0, 1fr);
    }}
    body[data-view="portrait"] .pc-right-col {{
      position: static;
    }}
    body[data-view="portrait"] .menu-grid-pc {{
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }}

    @media (max-width: 960px) {{
      body:not([data-view]) .pc-layout {{
        grid-template-columns: minmax(0, 1fr);
      }}
      body:not([data-view]) .pc-right-col {{
        position: static;
      }}
      body:not([data-view]) .menu-grid-pc {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      body:not([data-view]) .form-row-2 {{
        grid-template-columns: minmax(0, 1fr);
      }}
    }}
  </style>
</head>
<body>
  <div class="banner-box">
    {BANNER_COFFEE_SVG}
  </div>

  <div class="view-bar">
    <div class="view-btns">
      <button type="button" class="view-btn" data-mode="auto" onclick="setViewMode('auto')">อัตโนมัติ</button>
      <button type="button" class="view-btn" data-mode="landscape" onclick="setViewMode('landscape')">แนวนอน</button>
      <button type="button" class="view-btn" data-mode="portrait" onclick="setViewMode('portrait')">แนวตั้ง</button>
    </div>
    <div class="nav-links">
      <a class="nav-btn sec" href="/staff">ระบบพนักงาน</a>
    </div>
  </div>

  {err_html}

  <form method="POST" action="/" onsubmit="return submitOrderForm()">
    <div class="pc-layout">
      <div class="pc-left-col">
        <div class="card">
          <div class="form-row-2">
            <div>
              <label for="phone">เบอร์โทร</label>
              <input id="phone" name="phone" type="tel" placeholder="เช่น 0812345678">
            </div>
            <div>
              <label for="table_no">โต๊ะที่</label>
              <select id="table_no" name="table_no" required>
                {tables_html}
              </select>
            </div>
          </div>

          <div class="opt-group" style="margin-top: 10px;">
            <label>อุณหภูมิ</label>
            <div class="opt-row">
              {temp_html}
            </div>
          </div>

          <div class="opt-group" style="margin-bottom: 0;">
            <label>ระดับความหวาน</label>
            <div class="opt-row">
              {sweet_html}
            </div>
          </div>
        </div>

        <div class="card">
          <h3 style="margin-top: 0;">เลือกเมนู</h3>
          <div class="menu-grid-pc">
            {menu_html}
          </div>
        </div>
      </div>

      <div class="pc-right-col">
        <div class="card">
          <h3 style="margin-top: 0;">รายการที่เลือก</h3>
          <div id="cartBox" class="cart-box">
            <div class="empty-box">ยังไม่ได้เลือกรายการ</div>
          </div>
          <input type="hidden" name="cart_json" id="cartJsonInput">
        </div>

        <div class="card">
          <h3 style="margin-top: 0;">ช่องทางการชำระเงิน</h3>
          <div class="pay-box">
            <div><strong>PromptPay:</strong> {promptpay or '-'}</div>
            <div><strong>Bank:</strong> {bank_name} | <strong>Account:</strong> {bank_acc or '-'} ({bank_holder})</div>
          </div>
          <button type="submit" class="submit-btn">ยืนยันออเดอร์และสร้างใบเสร็จ</button>
          {receipt_html}
        </div>
      </div>
    </div>
  </form>

  <script>
    const cartItems = [];

    function syncChoicePills() {{
      document.querySelectorAll(".choice-pill").forEach(function (pill) {{
        const inp = pill.querySelector("input[type='radio']");
        pill.classList.toggle("selected", !!(inp && inp.checked));
      }});
    }}

    function getSelectedTemp() {{
      const el = document.querySelector("input[name='opt_temp']:checked");
      return {{
        label: el ? el.value : "ร้อน",
        addPrice: el ? parseInt(el.getAttribute("data-add") || "0", 10) : 0
      }};
    }}

    function getSelectedSweet() {{
      const el = document.querySelector("input[name='opt_sweet']:checked");
      return el ? el.value : "หวานปกติ";
    }}

    function addMenuToCart(menuIdx, name, basePrice) {{
      const t = getSelectedTemp();
      const s = getSelectedSweet();
      const unitPrice = parseInt(basePrice, 10) + t.addPrice;
      const found = cartItems.find(function (x) {{
        return x.name === name && x.temp === t.label && x.sweet === s && x.unit_price === unitPrice;
      }});
      if (found) {{
        found.qty += 1;
        found.subtotal = found.qty * found.unit_price;
      }} else {{
        cartItems.push({{
          name: name,
          temp: t.label,
          sweet: s,
          unit_price: unitPrice,
          qty: 1,
          subtotal: unitPrice
        }});
      }}
      renderCart();
    }}

    function updateQty(idx, delta) {{
      if (!cartItems[idx]) return;
      cartItems[idx].qty += delta;
      if (cartItems[idx].qty <= 0) {{
        cartItems.splice(idx, 1);
      }} else {{
        cartItems[idx].subtotal = cartItems[idx].qty * cartItems[idx].unit_price;
      }}
      renderCart();
    }}

    function renderCart() {{
      const box = document.getElementById("cartBox");
      if (!cartItems.length) {{
        box.innerHTML = '<div class="empty-box">ยังไม่ได้เลือกรายการ</div>';
        return;
      }}
      let total = 0;
      const rows = cartItems.map(function (it, i) {{
        total += it.subtotal;
        return `
          <div class="cart-row">
            <div>
              <strong>${{it.name}}</strong> (${{it.temp}}, ${{it.sweet}})<br>
              <span>${{it.unit_price}} x ${{it.qty}} = ${{it.subtotal}} บาท</span>
            </div>
            <div>
              <button type="button" class="qty-mini-btn" onclick="updateQty(${{i}}, -1)">-</button>
              <span style="margin: 0 6px; font-weight: bold;">${{it.qty}}</span>
              <button type="button" class="qty-mini-btn" onclick="updateQty(${{i}}, 1)">+</button>
            </div>
          </div>
        `;
      }}).join("");
      box.innerHTML = rows + `<div style="margin-top:8px;padding-top:6px;border-top:1px solid #ddb892;font-weight:bold;color:#2b1810;">รวมทั้งหมด: ${{total}} บาท</div>`;
    }}

    function submitOrderForm() {{
      const tableSel = document.getElementById("table_no");
      if (!tableSel.value) {{
        alert("กรุณาเลือกเลขโต๊ะ");
        return false;
      }}
      if (!cartItems.length) {{
        alert("กรุณาเลือกเมนูก่อนยืนยันออเดอร์");
        return false;
      }}
      document.getElementById("cartJsonInput").value = JSON.stringify(cartItems);
      return true;
    }}

    function syncViewButtons(mode) {{
      document.querySelectorAll(".view-btn").forEach(function (btn) {{
        btn.classList.toggle("active", btn.getAttribute("data-mode") === (mode || "auto"));
      }});
    }}

    function setViewMode(mode) {{
      if (mode === "auto") {{
        document.body.removeAttribute("data-view");
        localStorage.removeItem("robo_view_mode");
        syncViewButtons("auto");
      }} else {{
        document.body.setAttribute("data-view", mode);
        localStorage.setItem("robo_view_mode", mode);
        syncViewButtons(mode);
      }}
    }}

    (function () {{
      syncChoicePills();
      renderCart();
      const saved = localStorage.getItem("robo_view_mode");
      if (saved === "landscape" || saved === "portrait") {{
        document.body.setAttribute("data-view", saved);
        syncViewButtons(saved);
      }} else {{
        syncViewButtons("auto");
      }}
    }})();
  </script>
</body>
</html>
"""


def _render_staff_page(cfg: dict, authed: bool, msg: str = "", err: str = "") -> str:
    shop_name = html.escape(str(cfg.get("shop_name", "ROBO COFFEE")))
    msg_html = f'<div class="msg">{html.escape(msg)}</div>' if msg else ""
    err_html = f'<div class="msg err">{html.escape(err)}</div>' if err else ""

    if not authed:
        return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ระบบพนักงาน - {shop_name}</title>
  <style>
    {SHARED_STYLES}
    body {{ max-width: 460px; }}
    input[type="password"] {{ width: 100%; padding: 9px 10px; border-radius: 8px; border: 1.5px solid #7f5539; margin-top: 6px; }}
    button {{ margin-top: 10px; width: 100%; padding: 10px; border: none; border-radius: 8px; background: #432818; color: #fffaf5; font-weight: bold; cursor: pointer; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>เข้าสู่ระบบพนักงาน</h2>
      <a class="nav-btn sec" href="/">กลับหน้าสั่งซื้อ</a>
    </div>
    {err_html}
    <form method="POST" action="/staff/login">
      <label for="pw">รหัสผ่านพนักงาน</label>
      <input id="pw" name="password" type="password" required>
      <button type="submit">เข้าสู่ระบบ</button>
    </form>
  </div>
</body>
</html>
"""

    orders = _list_orders(40)
    order_cards = []
    for o in orders:
        items_desc = ", ".join(
            f"{html.escape(str(i.get('name', '')))} ({html.escape(str(i.get('temp', '')))}/{html.escape(str(i.get('sweet', '')))}) x{_clamp_int(i.get('qty'), 1, 1000, 1)}"
            for i in o.get("items", [])
        )
        order_cards.append(
            f"""
            <div class="staff-order-card">
              <div class="staff-order-top">
                <strong>คิว #{html.escape(str(o.get('order_id', '')))} | โต๊ะที่ {html.escape(str(o.get('table_no', '')))}</strong>
                <span class="sum-pill">{_clamp_int(o.get('total'), 0, 1000000, 0)} บาท</span>
              </div>
              <div class="staff-order-sub">{items_desc}</div>
              <div class="staff-order-sub">เบอร์โทร: {html.escape(str(o.get('contact_phone', '-')))} | เวลา: {html.escape(str(o.get('created_at', '')))}</div>
            </div>
            """
        )
    orders_html = "\n".join(order_cards) if order_cards else '<div class="empty-box">ยังไม่มีรายการสั่งซื้อ</div>'

    menu_lines = []
    for m in cfg.get("menu", []):
        active_flag = "1" if m.get("active", True) else "0"
        menu_lines.append(f"{m.get('name', '')}, {_clamp_int(m.get('price'), 1, 100000, 1)}, {active_flag}")
    menu_text = html.escape("\n".join(menu_lines))

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ระบบพนักงาน - {shop_name}</title>
  <style>
    {SHARED_STYLES}
    body {{ max-width: 960px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
    input, textarea {{ width: 100%; padding: 8px 10px; border-radius: 8px; border: 1.5px solid #7f5539; background: #fff; color: #2b1810; font-size: 13px; }}
    label {{ display: block; font-size: 12.5px; font-weight: bold; margin: 8px 0 4px 0; }}
    .save-btn {{ margin-top: 12px; background: #432818; color: #fffaf5; border: none; border-radius: 8px; padding: 9px 16px; font-weight: bold; cursor: pointer; }}
    @media (max-width: 720px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>ระบบพนักงาน - {shop_name}</h2>
      <div class="nav-links">
        <a class="nav-btn sec" href="/">หน้าสั่งซื้อ</a>
        <a class="nav-btn sec" href="/staff/export.csv">ส่งออก CSV</a>
        <a class="nav-btn" href="/staff/logout">ออกจากระบบ</a>
      </div>
    </div>
    {msg_html}
    {err_html}
    <h3>รายการออเดอร์ล่าสุด</h3>
    {orders_html}
  </div>

  <div class="card">
    <h3 style="margin-top: 0;">ตั้งค่าร้านและเมนู</h3>
    <form method="POST" action="/staff/settings">
      <div class="grid-2">
        <div>
          <label>ชื่อร้าน</label>
          <input name="shop_name" value="{shop_name}" required>
        </div>
        <div>
          <label>เบอร์โทรร้าน</label>
          <input name="shop_phone" value="{html.escape(str(cfg.get('shop_phone', '')))}">
        </div>
        <div>
          <label>PromptPay</label>
          <input name="promptpay_id" value="{html.escape(str(cfg.get('promptpay_id', '')))}">
        </div>
        <div>
          <label>จำนวนโต๊ะ</label>
          <input name="table_count" type="number" min="1" max="200" value="{_clamp_int(cfg.get('table_count'), 1, 200, 9)}">
        </div>
        <div>
          <label>ธนาคาร</label>
          <input name="bank_name" value="{html.escape(str(cfg.get('bank_name', '')))}">
        </div>
        <div>
          <label>เลขบัญชี</label>
          <input name="bank_account_number" value="{html.escape(str(cfg.get('bank_account_number', '')))}">
        </div>
      </div>
      <label>ที่อยู่ร้าน</label>
      <input name="shop_address" value="{html.escape(str(cfg.get('shop_address', '')))}">
      <label>รายการเมนู (บรรทัดละ: ชื่อเมนู, ราคา, เปิดขาย 1 หรือปิด 0)</label>
      <textarea name="menu_lines" rows="6">{menu_text}</textarea>
      <button type="submit" class="save-btn">บันทึกการตั้งค่า</button>
    </form>
  </div>
</body>
</html>
"""


class RoboCoffeeHandler(BaseHTTPRequestHandler):
    def _send_bytes(self, body: bytes, content_type: str, status: int = 200, extra_headers: dict = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_str: str, status: int = 200, extra_headers: dict = None):
        self._send_bytes(html_str.encode("utf-8"), "text/html; charset=utf-8", status=status, extra_headers=extra_headers)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        cfg = _load_settings()

        if path == "/health":
            self._send_bytes(b"OK", "text/plain; charset=utf-8")
            return

        if path == "/":
            self._send_html(_render_customer_page(cfg))
            return

        if path == "/staff":
            authed = _is_staff_authed(self.headers, cfg)
            self._send_html(_render_staff_page(cfg, authed=authed))
            return

        if path == "/staff/logout":
            self._send_html(
                _render_staff_page(cfg, authed=False, msg="ออกจากระบบแล้ว"),
                extra_headers={"Set-Cookie": "robo_staff=; Path=/; Max-Age=0; HttpOnly"},
            )
            return

        if path == "/staff/export.csv":
            if not _is_staff_authed(self.headers, cfg):
                self._send_html(_render_staff_page(cfg, authed=False, err="กรุณาเข้าสู่ระบบพนักงานก่อน"), status=401)
                return
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["order_id", "order_date", "created_at", "table_no", "contact_phone", "total", "items_json"])
            for o in _list_orders(500):
                writer.writerow([
                    o.get("order_id", ""),
                    o.get("order_date", ""),
                    o.get("created_at", ""),
                    o.get("table_no", ""),
                    o.get("contact_phone", ""),
                    o.get("total", 0),
                    o.get("items_json", "[]"),
                ])
            csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
            self._send_bytes(
                csv_bytes,
                "text/csv; charset=utf-8",
                extra_headers={"Content-Disposition": 'attachment; filename="orders.csv"'},
            )
            return

        self._send_html("<h1>404 Not Found</h1>", status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        cfg = _load_settings()

        length = _clamp_int(self.headers.get("Content-Length", "0"), 0, 5000000, 0)
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        form = parse_qs(raw)

        if path == "/":
            table_no = (form.get("table_no", [""])[0] or "").strip()
            phone = (form.get("phone", [""])[0] or "").strip()
            cart_raw = (form.get("cart_json", ["[]"])[0] or "[]").strip()

            if not table_no:
                self._send_html(_render_customer_page(cfg, err_msg="กรุณาเลือกเลขโต๊ะก่อนสั่งซื้อ"), status=400)
                return

            try:
                raw_items = json.loads(cart_raw)
                if not isinstance(raw_items, list):
                    raw_items = []
            except Exception:
                raw_items = []

            selected_items = []
            total = 0
            for it in raw_items:
                if not isinstance(it, dict):
                    continue
                name = str(it.get("name", "")).strip()
                temp_val = str(it.get("temp", "ร้อน")).strip() or "ร้อน"
                sweet_val = str(it.get("sweet", "หวานปกติ")).strip() or "หวานปกติ"
                unit_price = _clamp_int(it.get("unit_price"), 0, 100000, 0)
                qty = _clamp_int(it.get("qty"), 0, 1000, 0)
                if name and unit_price > 0 and qty > 0:
                    sub = unit_price * qty
                    selected_items.append({
                        "name": name,
                        "temp": temp_val,
                        "sweet": sweet_val,
                        "unit_price": unit_price,
                        "qty": qty,
                        "subtotal": sub,
                    })
                    total += sub

            if not selected_items:
                self._send_html(_render_customer_page(cfg, err_msg="กรุณาเลือกเมนูก่อนยืนยันออเดอร์"), status=400)
                return

            created = _create_order_atomic(cfg, contact_phone=phone, table_no=table_no, selected_items=selected_items, total=total)
            self._send_html(_render_customer_page(cfg, last_order=created))
            return

        if path == "/staff/login":
            pw = (form.get("password", [""])[0] or "").strip()
            expected_pw = str(cfg.get("staff_password", DEFAULT_STAFF_PASSWORD))
            if hmac.compare_digest(pw, expected_pw):
                token = _make_staff_token(expected_pw)
                self._send_html(
                    _render_staff_page(cfg, authed=True, msg="เข้าสู่ระบบสำเร็จ"),
                    extra_headers={"Set-Cookie": f"robo_staff={token}; Path=/; HttpOnly"},
                )
            else:
                self._send_html(_render_staff_page(cfg, authed=False, err="รหัสผ่านไม่ถูกต้อง"), status=401)
            return

        if path == "/staff/settings":
            if not _is_staff_authed(self.headers, cfg):
                self._send_html(_render_staff_page(cfg, authed=False, err="กรุณาเข้าสู่ระบบพนักงานก่อน"), status=401)
                return

            updates = {
                "shop_name": (form.get("shop_name", [cfg["shop_name"]])[0] or cfg["shop_name"]).strip(),
                "shop_phone": (form.get("shop_phone", [cfg["shop_phone"]])[0] or "").strip(),
                "shop_address": (form.get("shop_address", [cfg["shop_address"]])[0] or "").strip(),
                "promptpay_id": (form.get("promptpay_id", [cfg["promptpay_id"]])[0] or "").strip(),
                "bank_name": (form.get("bank_name", [cfg["bank_name"]])[0] or "").strip(),
                "bank_account_number": (form.get("bank_account_number", [cfg["bank_account_number"]])[0] or "").strip(),
                "table_count": _clamp_int(form.get("table_count", [cfg["table_count"]])[0], 1, 200, cfg["table_count"]),
            }

            menu_raw = form.get("menu_lines", [""])[0] or ""
            parsed_menu = []
            for line in menu_raw.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 2 and parts[0]:
                    price_val = _clamp_int(parts[1], 1, 100000, 0)
                    active_val = True if len(parts) < 3 else (parts[2] not in ("0", "false", "False", "no", "off"))
                    if price_val > 0:
                        parsed_menu.append({"name": parts[0], "price": price_val, "active": active_val})

            _save_settings(updates, new_menu=parsed_menu if parsed_menu else None)
            updated_cfg = _load_settings()
            self._send_html(_render_staff_page(updated_cfg, authed=True, msg="บันทึกการตั้งค่าเรียบร้อยแล้ว"))
            return

        self._send_html("<h1>404 Not Found</h1>", status=404)

    def log_message(self, format, *args):
        return


def main():
    _init_db()
    port = _clamp_int(os.environ.get("PORT", str(PORT)), 1, 65535, PORT)
    server = ThreadingHTTPServer(("0.0.0.0", port), RoboCoffeeHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
