import os, csv, io, hmac, json, uuid, html, hashlib, sqlite3, threading, traceback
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
  .staff-order-actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; }
  .staff-order-actions a { background: #fffaf5; border: 1px solid #7f5539; color: #432818; text-decoration: none; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: bold; }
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
        "cleared_at": "",
    }
    _append_backup_jsonl({"event": "created", **order})
    return order


def _row_to_order_dict(row: sqlite3.Row) -> dict:
    try:
        items = json.loads(row["items_json"])
    except Exception:
        items = []
    keys = set(row.keys())
    return {
        "pk_id": int(row["id"]) if "id" in keys and row["id"] is not None else 0,
        "order_id": str(row["order_id"]),
        "order_date": str(row["order_date"]),
        "seq_num": int(row["seq_num"]),
        "created_at": str(row["created_at"]),
        "contact_phone": str(row["contact_phone"]),
        "table_no": str(row["table_no"]),
        "items": items,
        "total": int(row["total"]),
        "status": str(row["status"]) if "status" in keys and row["status"] else "active",
        "cleared_at": str(row["cleared_at"]) if "cleared_at" in keys and row["cleared_at"] else "",
    }
