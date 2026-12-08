import os, csv, io, hmac, json, uuid, html, hashlib, sqlite3, threading, traceback
from datetime import datetime, timezone, timedelta
from urllib.parse import parse_qs, quote
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "5000"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("ORDERS_DB_PATH", os.path.join(BASE_DIR, "orders.db"))
BACKUP_JSONL_PATH = os.environ.get("ORDERS_BACKUP_PATH", os.path.join(os.path.dirname(DB_PATH) or BASE_DIR, "orders_backup.jsonl"))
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
SWEET_EN_MAP = {"หวานปกติ": "Normal Sweet", "หวานน้อย": "Less Sweet", "ไม่หวาน": "Unsweetened", "Normal Sweet": "Normal Sweet", "Less Sweet": "Less Sweet", "Unsweetened": "Unsweetened"}
TEMP_TH_MAP = {"Hot": "ร้อน", "Iced": "เย็น", "Frappe": "ปั่น", "ร้อน": "ร้อน", "เย็น": "เย็น", "ปั่น": "ปั่น"}
SWEET_TH_MAP = {"Normal Sweet": "หวานปกติ", "Less Sweet": "หวานน้อย", "Unsweetened": "ไม่หวาน", "หวานปกติ": "หวานปกติ", "หวานน้อย": "หวานน้อย", "ไม่หวาน": "ไม่หวาน"}
DB_LOCK = threading.Lock()

COFFEE_BEANS_BG_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140" viewBox="0 0 140 140">'
    '<g opacity="0.16" fill="#6f4e37">'
    '<g transform="translate(32,34) rotate(-28)"><ellipse cx="0" cy="0" rx="14" ry="20"/><path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(102,42) rotate(32)"><ellipse cx="0" cy="0" rx="13" ry="19" fill="#5c3d28"/><path d="M0 -17 C-3.5 -6, 3.5 6, 0 17" stroke="#fffaf5" stroke-width="2.2" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(68,96) rotate(-14)"><ellipse cx="0" cy="0" rx="14" ry="20" fill="#7f5539"/><path d="M0 -18 C-4 -6, 4 6, 0 18" stroke="#fffaf5" stroke-width="2.4" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(116,112) rotate(48)"><ellipse cx="0" cy="0" rx="11" ry="16" fill="#432818"/><path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/></g>'
    '<g transform="translate(18,116) rotate(22)"><ellipse cx="0" cy="0" rx="11" ry="16" fill="#6f4e37"/><path d="M0 -14 C-3 -5, 3 5, 0 14" stroke="#fffaf5" stroke-width="2" fill="none" stroke-linecap="round"/></g>'
    '</g></svg>'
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
    for k in ("shop_name", "shop_address", "shop_phone", "promptpay_id", "bank_name", "bank_account_number", "bank_account_name", "staff_password", "prev_settings_json"):
        if raw.get(k, "").strip():
            cfg[k] = raw[k].strip()
    if raw.get("calendar_era", "").strip().upper() in ("AD", "BE"):
        cfg["calendar_era"] = raw["calendar_era"].strip().upper()
    if raw.get("time_format", "").strip().lower() in ("12h", "24h"):
        cfg["time_format"] = raw["time_format"].strip().lower()
    for k, lo, hi in (("tz_offset_minutes", -840, 840), ("table_count", 1, 200), ("temp_hot_add", 0, 500), ("temp_iced_add", 0, 500), ("temp_frappe_add", 0, 500)):
        if k in raw:
            cfg[k] = _clamp_int(raw[k], lo, hi, cfg[k])
    if "menu_json" in raw:
        try:
            parsed = json.loads(raw["menu_json"])
            cleaned = [
                {"name": str(i.get("name", "")).strip(), "price": int(i.get("price", 0)), "active": bool(i.get("active", True))}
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
    return [("ร้อน", int(cfg.get("temp_hot_add", 0))), ("เย็น", int(cfg.get("temp_iced_add", 5))), ("ปั่น", int(cfg.get("temp_frappe_add", 15)))]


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
            c.execute("INSERT INTO daily_sequences (order_date, last_seq) VALUES (?, ?) ON CONFLICT(order_date) DO UPDATE SET last_seq = excluded.last_seq;", (today_str, next_seq))
            cur = c.execute(
                "INSERT INTO orders (order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', '');",
                (today_str, next_seq, order_id, created_at, clean_phone, clean_table, items_json, total),
            )
            pk_id = cur.lastrowid
            c.execute(
                "INSERT INTO orders_archive (source_order_id_pk, order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at, event_type, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', '', 'created', ?);",
                (pk_id, today_str, next_seq, order_id, created_at, clean_phone, clean_table, items_json, total, created_at),
            )
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    order = {"pk_id": pk_id, "order_id": order_id, "order_date": today_str, "seq_num": next_seq, "created_at": created_at, "contact_phone": clean_phone, "table_no": clean_table, "items": selected_items, "total": total, "status": "active", "cleared_at": ""}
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
        "contact_phone": str(row["contact_phone"] or "").strip() or "-",
        "table_no": str(row["table_no"] or "").strip() or "-",
        "items": items,
        "total": int(row["total"]),
        "status": str(row["status"] or "active") if "status" in keys else "active",
        "cleared_at": str(row["cleared_at"] or "") if "cleared_at" in keys else "",
    }


def _query_orders(where_sql: str = "", params: tuple = (), order_sql: str = "id DESC") -> list:
    sql = "SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at FROM orders"
    if where_sql:
        sql += f" WHERE {where_sql}"
    sql += f" ORDER BY {order_sql};"
    with DB_LOCK:
        c = _get_db_conn()
        try:
            return [_row_to_order_dict(r) for r in c.execute(sql, params).fetchall()]
        finally:
            c.close()


def _clear_order_atomic(pk_id: int, cfg: dict):
    cleared_at = _now_shop_str(cfg)
    with DB_LOCK:
        c = _get_db_conn()
        try:
            c.execute("BEGIN IMMEDIATE;")
            row = c.execute("SELECT id, order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at FROM orders WHERE id = ? LIMIT 1;", (pk_id,)).fetchone()
            if not row:
                c.rollback()
                return None
            c.execute("UPDATE orders SET status = 'completed', cleared_at = ? WHERE id = ?;", (cleared_at, pk_id))
            c.execute(
                "INSERT INTO orders_archive (source_order_id_pk, order_date, seq_num, order_id, created_at, contact_phone, table_no, items_json, total, status, cleared_at, event_type, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?, 'cleared_completed', ?);",
                (int(row["id"]), str(row["order_date"]), int(row["seq_num"]), str(row["order_id"]), str(row["created_at"]), str(row["contact_phone"]), str(row["table_no"]), str(row["items_json"]), int(row["total"]), cleared_at, cleared_at),
            )
            c.commit()
            order_dict = _row_to_order_dict(row)
            order_dict.update({"status": "completed", "cleared_at": cleared_at})
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    _append_backup_jsonl({"event": "cleared_completed", **order_dict})
    return order_dict


def _get_active_orders_signature() -> dict:
    with DB_LOCK:
        c = _get_db_conn()
        try:
            row = c.execute("SELECT COUNT(*) AS cnt, COALESCE(MAX(id), 0) AS max_id FROM orders WHERE COALESCE(status, 'active') = 'active';").fetchone()
            cnt, max_id = (int(row["cnt"]), int(row["max_id"])) if row else (0, 0)
            latest_id = ""
            if max_id > 0:
                lr = c.execute("SELECT order_id FROM orders WHERE id = ? LIMIT 1;", (max_id,)).fetchone()
                if lr:
                    latest_id = str(lr["order_id"])
            return {"count": cnt, "max_id": max_id, "latest_order_id": latest_id}
        finally:
            c.close()


def _find_order_by_id(oid: str):
    clean_id = (oid or "").strip().upper()
    if not clean_id:
        return None
    found = _query_orders("UPPER(order_id) = ?", (clean_id,), "id DESC LIMIT 1")
    return found[0] if found else None


def _build_sales_csv_bytes(orders_list: list) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["order_id", "order_date", "created_at", "status", "cleared_at", "table_no", "contact_phone", "items_summary", "total_thb"])
    for o in orders_list:
        summary = " | ".join(f"{n} ({TEMP_TH_MAP.get(t, t or 'เย็น')}, {SWEET_TH_MAP.get(sw, sw or 'หวานปกติ')}) x{q} @{u}={s}" for n, t, sw, q, u, s in o.get("items", []))
        w.writerow([o.get("order_id", ""), o.get("order_date", ""), o.get("created_at", ""), "เสร็จสิ้นแล้ว" if o.get("status") == "completed" else "รอจัดเตรียม", o.get("cleared_at", ""), o.get("table_no", ""), o.get("contact_phone", ""), summary, int(o.get("total", 0))])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def _to_ascii_en(val: str, fallback: str = "-") -> str:
    cleaned = "".join(ch for ch in (val or "").strip() if 32 <= ord(ch) < 127)
    return cleaned if cleaned else fallback


def _pdf_escape(text: str) -> str:
    return _to_ascii_en(text, "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _cookie_sig(tag: str, staff_password: str) -> str:
    return hashlib.sha256(f"{STAFF_TOKEN_SECRET}:{tag}:{staff_password}".encode("utf-8")).hexdigest()


def _has_cookie(cookie_header: str, name: str, expected: str) -> bool:
    if not cookie_header:
        return False
    for chunk in cookie_header.split(";"):
        p = chunk.strip()
        if p.startswith(name + "=") and hmac.compare_digest(p[len(name) + 1:].strip(), expected):
            return True
    return False


def _is_staff_authenticated(cookie_header: str, staff_password: str) -> bool:
    return _has_cookie(cookie_header, "robo_staff", f"staff_ok.{_cookie_sig('auth', staff_password)}")


def _is_edit_unlocked(cookie_header: str, staff_password: str) -> bool:
    return _has_cookie(cookie_header, "robo_edit", f"edit_ok.{_cookie_sig('unlock', staff_password)}")


def _build_pdf_beans_pattern_ops(page_w: float, page_h: float) -> str:
    ops = ["q\n", "0.996 0.988 0.976 rg\n", f"0 0 {page_w:.2f} {page_h:.2f} re f\n", "0.91 0.85 0.79 rg\n", "0.996 0.988 0.976 RG\n", "1.4 w\n", "1 J\n"]
    row, y = 0, 46.0
    while y < page_h - 30.0:
        x = 46.0 + (58.0 if row % 2 == 1 else 0.0)
        while x < page_w - 30.0:
            rx, ry = 11.5, 17.0
            kx, ky = rx * 0.5523, ry * 0.5523
            ops.extend([f"{x:.2f} {y + ry:.2f} m\n", f"{x + kx:.2f} {y + ry:.2f} {x + rx:.2f} {y + ky:.2f} {x + rx:.2f} {y:.2f} c\n", f"{x + rx:.2f} {y - ky:.2f} {x + kx:.2f} {y - ry:.2f} {x:.2f} {y - ry:.2f} c\n", f"{x - kx:.2f} {y - ry:.2f} {x - rx:.2f} {y - ky:.2f} {x - rx:.2f} {y:.2f} c\n", f"{x - rx:.2f} {y + ky:.2f} {x - kx:.2f} {y + ry:.2f} {x:.2f} {y + ry:.2f} c\n", "f\n", f"{x:.2f} {y + ry - 2.5:.2f} m\n", f"{x - 3.5:.2f} {y + 5.0:.2f} {x + 3.5:.2f} {y - 5.0:.2f} {x:.2f} {y - ry + 2.5:.2f} c\n", "S\n"])
            x += 118.0
        y += 112.0
        row += 1
    ops.append("Q\n")
    return "".join(ops)


def build_pdf_bytes(order: dict, cfg: dict) -> bytes:
    shop_name, shop_address, shop_phone = cfg.get("shop_name", ""), cfg.get("shop_address", ""), cfg.get("shop_phone", "")
    lines = [
        ("F2", 18, f"{shop_name} - E-RECEIPT #{_to_ascii_en(order.get('order_id', ''), '00001')}"),
        ("F1", 10, shop_address),
        ("F1", 10, f"Tel: {shop_phone}"),
        ("F1", 11, f"Date/Time: {_to_ascii_en(order.get('created_at', ''))}   |   Tel: {_to_ascii_en(order.get('contact_phone', ''))}   |   Table: {_to_ascii_en(order.get('table_no', ''))}"),
        ("F1", 10, "-------------------------------------------------------------------------"),
    ]
    for name, t_lbl, s_lbl, qty, u_price, sub in order.get("items", []):
        lines.append(("F1", 11, f"{_to_ascii_en(name, 'Coffee')} [{TEMP_EN_MAP.get(t_lbl, 'Iced')}, {SWEET_EN_MAP.get(s_lbl, 'Normal Sweet')}] x{qty} @{u_price} THB = {sub} THB"))
    lines.extend([("F1", 10, "-------------------------------------------------------------------------"), ("F2", 14, f"Total Amount: {order.get('total', 0)} THB")])
    page_w, page_h, y = 595.0, 842.0, 788.0
    stream_parts = [_build_pdf_beans_pattern_ops(page_w, page_h), "0.17 0.09 0.06 rg\n", "BT\n"]
    for f_key, f_size, txt in lines:
        if y < 50.0:
            break
        stream_parts.extend([f"/{f_key} {f_size} Tf\n", f"42 {y:.2f} Td\n", f"({_pdf_escape(txt)}) Tj\n", f"-42 {-y:.2f} Td\n"])
        y -= f_size + 11.0
    stream_parts.append("ET\n")
    content_stream = "".join(stream_parts).encode("ascii")
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w:.2f} {page_h:.2f}] /Contents 4 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>\nendobj\n".encode("ascii"),
        f"4 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("ascii") + content_stream + b"endstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"6 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(pdf)


def _render_receipt_html(order: dict, cfg: dict, include_actions: bool = True) -> str:
    items_html = "".join(
        f"<tr><td><span class='item-name'>{html.escape(_to_ascii_en(n, 'Coffee'))}</span> <span class='item-temp'>{html.escape(TEMP_EN_MAP.get(t, 'Iced'))}</span> <span class='item-sweet'>{html.escape(SWEET_EN_MAP.get(s, 'Normal Sweet'))}</span> <span class='item-qty'>x{q}</span> <span class='item-unit'>@{u} THB</span></td><td class='item-price'>{sub} THB</td></tr>"
        for n, t, s, q, u, sub in order["items"]
    )
    oid_esc = html.escape(order["order_id"])
    actions_html = f'<div class="action-group"><a class="btn-print" href="javascript:window.print()">Print Receipt</a><a class="btn-save-pdf" href="/download-pdf/{oid_esc}">Download PDF Receipt</a></div>' if include_actions else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>E-Receipt #{oid_esc}</title>
<style>*{{box-sizing:border-box;}}body{{font-family:Arial,Helvetica,sans-serif;max-width:430px;margin:18px auto;padding:14px;background:#f5ebe0;color:#2b1810;}}
.receipt-sheet{{background-color:#fffaf5;background-image:url("{COFFEE_BEANS_BG_DATA_URI}");background-repeat:repeat;background-size:140px 140px;border:2px solid #432818;border-radius:12px;padding:16px;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
.hdr{{background:rgba(255,250,245,0.88);border:1.5px solid #432818;padding:12px 14px;border-radius:10px;margin-bottom:12px;}}
.hdr-top{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;}}
.brand-tag{{background:#432818;color:#fffaf5;font-size:11px;font-weight:bold;padding:3px 8px;border-radius:999px;}}
.order-pill{{background:#fffaf5;border:1px solid #432818;color:#2b1810;font-size:12px;font-weight:bold;padding:3px 8px;border-radius:999px;}}
.shop-promo-title{{margin:0 0 6px 0;font-size:26px;font-weight:900;color:#2b1810;line-height:1.15;}}
.hdr-sub-line{{margin:2px 0;font-size:12.5px;color:#2b1810;line-height:1.4;}}
.meta-box{{background:rgba(255,250,245,0.88);border:1px solid #6f4e37;border-radius:8px;padding:10px 12px;margin-bottom:10px;font-size:12.5px;color:#2b1810;}}
.meta-box p{{margin:3px 0;color:#2b1810;line-height:1.4;}}.table-line{{margin-top:4px;font-weight:bold;}}
table{{width:100%;border-collapse:collapse;margin:8px 0 12px 0;background:rgba(255,250,245,0.82);border-radius:8px;}}
td{{padding:8px 6px;border-bottom:1px dashed #6f4e37;color:#2b1810;font-size:12.5px;line-height:1.35;}}
.item-name{{font-weight:bold;}}.item-temp,.item-sweet,.item-qty{{background:#fffaf5;border:1px solid #6f4e37;padding:1px 6px;border-radius:999px;font-size:11px;font-weight:bold;}}
.item-unit{{font-size:11px;color:#432818;}}.item-price{{text-align:right;font-weight:bold;white-space:nowrap;}}
.total-box{{display:flex;justify-content:space-between;align-items:center;background:rgba(255,250,245,0.92);border:1.5px solid #432818;border-radius:8px;padding:10px 12px;margin-bottom:4px;}}
.total-label{{font-size:14px;font-weight:bold;}}.total-val{{font-size:18px;font-weight:bold;}}
.action-group{{display:flex;flex-direction:column;gap:8px;margin-top:12px;}}
.btn-print{{display:block;text-align:center;padding:10px 14px;background:#432818;color:#fffaf5;text-decoration:none;border-radius:8px;font-weight:bold;font-size:14px;}}
.btn-save-pdf{{display:block;text-align:center;padding:10px 14px;background:#fffaf5;color:#432818;text-decoration:none;border-radius:8px;font-weight:bold;font-size:14px;border:1.5px solid #432818;}}
@media print{{.action-group{{display:none;}}body{{background:#fff;margin:0;padding:0;max-width:100%;}}}}</style></head>
<body><div class="receipt-sheet"><div class="hdr"><div class="hdr-top"><span class="brand-tag">E-RECEIPT</span><span class="order-pill">#{oid_esc}</span></div>
<h1 class="shop-promo-title">{html.escape(cfg.get("shop_name", ""))}</h1><p class="hdr-sub-line">{html.escape(cfg.get("shop_address", ""))}</p><p class="hdr-sub-line">Tel: {html.escape(cfg.get("shop_phone", ""))}</p></div>
<div class="meta-box"><p><strong>Date/Time:</strong> {html.escape(_to_ascii_en(order.get("created_at", "")))}</p><p><strong>Customer Tel:</strong> {html.escape(_to_ascii_en(order.get("contact_phone", "")))}</p><p class="table-line">Table: {html.escape(_to_ascii_en(order.get("table_no", "")))}</p></div>
<table>{items_html}</table><div class="total-box"><span class="total-label">Total Amount</span><span class="total-val">{order['total']} THB</span></div>{actions_html}</div></body></html>"""


def render_main_page(cfg: dict, message: str = "", latest_order: dict = None) -> str:
    shop_name, shop_address, shop_phone = cfg.get("shop_name", ""), cfg.get("shop_address", ""), cfg.get("shop_phone", "")
    pp_clean, bank_clean = _strip_hyphens(cfg.get("promptpay_id", "")), _strip_hyphens(cfg.get("bank_account_number", ""))
    temp_options, active_menu, table_numbers = _get_temp_options(cfg), _get_active_menu(cfg), _get_table_numbers(cfg)
    default_add = temp_options[1][1] if len(temp_options) > 1 else 0

    menu_cards = []
    for idx, (name, price) in enumerate(active_menu):
        t_btns = "".join(f"<label class='temp-opt'><input type='radio' name='temp_{idx}' value='{html.escape(tl)}' data-add='{ta}'{' checked' if ti == 1 else ''} onchange='updateSummary()'><span>{html.escape(tl)} <small>{f'+{ta}฿' if ta > 0 else 'ปกติ'}</small></span></label>" for ti, (tl, ta) in enumerate(temp_options))
        s_btns = "".join(f"<label class='sweet-opt-item'><input type='radio' name='sweet_{idx}' value='{html.escape(sl)}'{' checked' if si == 0 else ''}><span>{html.escape(sl)}</span></label>" for si, sl in enumerate(SWEET_OPTIONS))
        menu_cards.append(f'<div class="menu-card" id="card_{idx}"><div class="menu-top"><span class="menu-title">{html.escape(name)}</span><span class="menu-price" id="unit_price_{idx}">{price + default_add}฿</span></div><div class="temp-row">{t_btns}</div><div class="sweet-row">{s_btns}</div><div class="qty-bar"><button type="button" class="step-btn" onclick="stepQty(\'qty_{idx}\', -1)">-</button><input type="number" id="qty_{idx}" name="qty_{idx}" min="0" value="0" inputmode="numeric" onchange="cleanQty(this)"><button type="button" class="step-btn" onclick="stepQty(\'qty_{idx}\', 1)">+</button></div></div>')

    table_opts = "<option value='' disabled selected>เลือกเลขโต๊ะ</option>" + "".join(f"<option value='{html.escape(t)}'>{html.escape(t)}</option>" for t in table_numbers)

    if latest_order:
        oid_esc = html.escape(latest_order["order_id"])
        rows_html = "".join(f"<tr><td><strong>{html.escape(_to_ascii_en(n, 'Coffee'))}</strong> [{html.escape(TEMP_EN_MAP.get(t, 'Iced'))}, {html.escape(SWEET_EN_MAP.get(sw, 'Normal Sweet'))}] x{q}</td><td style='text-align:right;'><strong>{sub} THB</strong></td></tr>" for n, t, sw, q, _u, sub in latest_order["items"])
        receipt_box = f'<div class="my-receipt-card"><div class="my-receipt-hdr"><span class="my-badge">E-RECEIPT</span><span class="order-code">#{oid_esc}</span></div><div class="my-receipt-shop-head"><div class="my-shop-promo">{html.escape(shop_name)}</div><div>{html.escape(shop_address)}</div><div>Tel: {html.escape(shop_phone)}</div></div><div class="my-receipt-meta"><strong>Customer Tel:</strong> {html.escape(_to_ascii_en(latest_order.get("contact_phone", "")))}<br><strong>Table:</strong> {html.escape(_to_ascii_en(latest_order.get("table_no", "")))}<br><strong>Date/Time:</strong> {html.escape(_to_ascii_en(latest_order.get("created_at", "")))}</div><table class="mini-table">{rows_html}</table><div class="my-receipt-total"><span>Total</span><span>{latest_order["total"]} THB</span></div><div class="order-links" style="margin-top:8px;"><a href="/receipt/{oid_esc}" target="_blank">Print Receipt</a><a href="/download-pdf/{oid_esc}">Download PDF</a></div></div>'
    else:
        receipt_box = "<div class='empty-orders'>ระบบแสดงเฉพาะใบเสร็จของออเดอร์ที่คุณสั่งเองเท่านั้นครับ<br>กรอกเบอร์โทรติดต่อ เลือกโต๊ะที่ เมนูกาแฟ รูปแบบ และระดับความหวาน แล้วกดยืนยันออเดอร์</div>"

    msg_box = f"<div class='msg below-submit' id='submit_alert_box' role='status'>{html.escape(message)}</div>" if message else "<div class='msg below-submit' id='submit_alert_box' role='status' style='display:none;'></div>"

    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(shop_name)} — สั่งกาแฟผ่าน QR Code</title>
<style>{SHARED_STYLES}body{{max-width:1080px;padding:10px 12px 26px 12px;background:linear-gradient(160deg,#ede0d4 0%,#f5ebe0 52%,#e6ccb2 100%);min-height:100vh;}}
.card{{padding:12px 14px;margin-bottom:12px;}}.top-bar{{display:flex;align-items:center;gap:12px;margin-bottom:10px;background:linear-gradient(135deg,#f7efe6 0%,#ede0d4 100%);border:1.5px solid #b08968;border-radius:14px;padding:8px;}}
.banner-box{{flex:1;min-width:0;border:1.5px solid #6f4e37;border-radius:11px;overflow:hidden;background:#e6ccb2;}}.brand-side{{display:flex;flex-direction:column;justify-content:center;gap:4px;padding-right:4px;flex-shrink:0;}}
.table-badge{{display:inline-block;align-self:flex-start;background:#432818;color:#fffaf5;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:bold;}}.brand-title{{margin:0;font-size:17px;font-weight:bold;line-height:1.15;}}.brand-sub{{margin:0;font-size:11px;color:#432818;}}
.staff-link-pill{{display:inline-block;align-self:flex-start;background:#fffaf5;border:1px solid #6f4e37;color:#432818;text-decoration:none;padding:2px 8px;border-radius:999px;font-size:10.5px;font-weight:bold;}}
.info-grid{{display:grid;grid-template-columns:1fr 1fr;gap:10px;background:#f7efe6;border:1.5px solid #b08968;border-radius:12px;padding:10px;margin-bottom:10px;}}
label{{font-size:12px;font-weight:bold;display:block;}}input[type="tel"],select.table-select{{width:100%;padding:7px 9px;margin-top:4px;border:1.5px solid #7f5539;border-radius:8px;background:#fff;color:#2b1810;font-size:13px;}}
.section-row{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin:8px 0 6px 0;}}.section-title{{font-size:13px;font-weight:bold;margin:0;}}
.live-total-pill{{background:#e6ccb2;border:1.5px solid #6f4e37;font-size:12px;font-weight:bold;padding:3px 10px;border-radius:999px;}}
.menu-grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;}}.menu-card{{background:#fdf8f2;border:1.5px solid #ddb892;border-radius:11px;padding:8px 9px;display:flex;flex-direction:column;justify-content:space-between;gap:6px;}}
.menu-card.selected{{background:#f7efe6;border-color:#432818;box-shadow:0 3px 10px rgba(67,40,24,0.15);}}.menu-top{{display:flex;justify-content:space-between;align-items:flex-start;gap:6px;}}.menu-title{{font-size:12.5px;font-weight:bold;line-height:1.25;}}
.menu-price{{font-size:12px;font-weight:bold;background:#ede0d4;border:1px solid #b08968;padding:2px 6px;border-radius:999px;white-space:nowrap;}}.temp-row,.sweet-row{{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;}}
.temp-opt,.sweet-opt-item{{position:relative;}}.temp-opt input,.sweet-opt-item input{{position:absolute;opacity:0;pointer-events:none;}}
.temp-opt span{{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:4px 2px;font-size:11px;font-weight:bold;border:1px solid #b08968;border-radius:7px;background:#fffaf5;cursor:pointer;line-height:1.15;}}
.temp-opt span small{{font-size:9.5px;font-weight:normal;color:#6f4e37;}}.temp-opt input:checked+span{{background:#6f4e37;color:#fffaf5;border-color:#432818;}}.temp-opt input:checked+span small{{color:#f5ebe0;}}
.sweet-opt-item span{{display:block;text-align:center;padding:4px 2px;font-size:10.5px;font-weight:bold;border:1px solid #ddb892;border-radius:7px;background:#fffaf5;color:#432818;cursor:pointer;line-height:1.2;}}
.sweet-opt-item input:checked+span{{background:#432818;color:#fffaf5;border-color:#432818;}}.qty-bar{{display:flex;align-items:center;justify-content:space-between;gap:5px;}}
.step-btn{{width:28px;height:28px;background:#6f4e37;color:#fffaf5;border:none;border-radius:7px;font-size:16px;font-weight:bold;cursor:pointer;flex-shrink:0;}}
input[type="number"]{{width:100%;min-width:0;height:28px;padding:0 3px;text-align:center;border:1.5px solid #7f5539;border-radius:7px;background:#fff;color:#2b1810;font-weight:bold;font-size:13px;}}
.pay-box{{background:#f7efe6;padding:10px 12px;border-radius:12px;font-size:12px;border:1.5px solid #7f5539;margin-top:10px;}}.pay-title{{font-size:13px;font-weight:bold;}}.pay-list{{display:flex;flex-direction:column;gap:6px;margin-top:8px;}}
.pay-item{{background:#fffaf5;border:1px solid #b08968;border-radius:9px;padding:7px 9px;}}.pay-meta{{font-size:11px;color:#432818;}}.copy-row{{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:4px;}}
.copy-val{{font-size:12.5px;font-weight:bold;word-break:break-all;}}.copy-btn{{padding:4px 10px;background:#7f5539;color:#fffaf5;border:none;border-radius:6px;font-size:11px;font-weight:bold;cursor:pointer;white-space:nowrap;}}
button.submit-btn{{width:100%;padding:11px 14px;background:linear-gradient(135deg,#432818 0%,#6f4e37 100%);color:#fffaf5;border:none;border-radius:11px;font-size:14px;font-weight:bold;margin-top:10px;cursor:pointer;}}
.msg.below-submit{{margin-top:8px;margin-bottom:0;}}
.my-receipt-card{{border:1.5px solid #432818;background-color:#fffaf5;background-image:url("{COFFEE_BEANS_BG_DATA_URI}");background-repeat:repeat;background-size:140px 140px;border-radius:10px;padding:10px 12px;font-size:12px;font-family:Arial,Helvetica,sans-serif;}}
.my-receipt-hdr{{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;}}.my-badge{{background:#432818;color:#fffaf5;font-size:11px;font-weight:bold;padding:2px 8px;border-radius:999px;}}.order-code{{font-weight:bold;}}
.my-receipt-shop-head,.my-receipt-meta,.mini-table{{background:rgba(255,250,245,0.85);border-radius:6px;}}.my-receipt-shop-head{{border-bottom:1px solid #6f4e37;padding:6px 8px;margin-bottom:6px;font-size:11.5px;line-height:1.35;}}
.my-shop-promo{{font-size:20px;font-weight:900;line-height:1.15;margin-bottom:2px;}}.my-receipt-meta{{font-size:11.5px;line-height:1.4;margin-bottom:6px;padding:6px 8px;}}
.mini-table{{width:100%;border-collapse:collapse;margin:6px 0;font-size:12px;}}.mini-table td{{padding:4px;border-bottom:1px dashed #6f4e37;}}
.my-receipt-total{{display:flex;justify-content:space-between;font-weight:bold;font-size:13px;background:rgba(255,250,245,0.92);border:1.5px solid #432818;padding:6px 8px;border-radius:8px;}}
.order-links{{display:flex;flex-wrap:wrap;gap:6px;}}.order-links a{{background:#fffaf5;border:1px solid #432818;color:#2b1810;font-weight:bold;text-decoration:none;padding:4px 9px;border-radius:6px;font-size:11px;}}
.empty-orders{{background:#f7efe6;border:1px dashed #b08968;border-radius:10px;padding:12px;font-size:12px;text-align:center;line-height:1.45;}}
@media(min-width:600px){{body{{padding:14px 18px 28px 18px;}}.menu-grid{{grid-template-columns:repeat(4,1fr);gap:9px;}}.pay-list{{flex-direction:row;gap:8px;}}.pay-item{{flex:1;}}}}
@media(min-width:900px){{.layout-desktop{{display:grid;grid-template-columns:1.55fr 1fr;gap:14px;align-items:start;}}.layout-desktop .card{{margin-bottom:0;}}}}</style></head>
<body><div class="layout-desktop"><div class="card"><div class="top-bar"><div class="banner-box">{BANNER_COFFEE_SVG}</div><div class="brand-side"><div class="table-badge">QR ORDER</div><h1 class="brand-title">{html.escape(shop_name)}</h1><p class="brand-sub">{html.escape(shop_phone)}</p><a class="staff-link-pill" href="/staff">พนักงาน / ตั้งค่าระบบ</a></div></div>
<form method="POST" action="/order" enctype="multipart/form-data" onsubmit="return validatePhoneForm()"><div class="info-grid">
<div><label for="contact_phone_inp">เบอร์โทรติดต่อ</label><input type="tel" id="contact_phone_inp" name="contact_phone" required placeholder="เช่น 0812345678" inputmode="numeric" maxlength="10" pattern="[0-9]{{10}}" oninput="cleanPhoneInput(this)"></div>
<div><label for="table_no_sel">โต๊ะที่</label><select id="table_no_sel" class="table-select" name="table_no" required>{table_opts}</select></div></div>
<div class="section-row"><span class="section-title">เลือกเมนู รูปแบบ และความหวานของแต่ละแก้ว</span><span class="live-total-pill" id="live_total">รวม 0 บาท</span></div>
<div class="menu-grid">{"".join(menu_cards)}</div>
<div class="pay-box"><div class="pay-title">ข้อมูลการโอนเงิน (คัดลอกเฉพาะเลขบัญชีหรือพร้อมเพย์)</div><div class="pay-list">
<div class="pay-item"><div class="pay-meta">พร้อมเพย์</div><div class="copy-row"><span class="copy-val" id="pp_num">{html.escape(pp_clean)}</span><button type="button" class="copy-btn" onclick="copyText('pp_num',this)">คัดลอก</button></div></div>
<div class="pay-item"><div class="pay-meta">{html.escape(cfg.get("bank_name", ""))} • {html.escape(cfg.get("bank_account_name", ""))}</div><div class="copy-row"><span class="copy-val" id="bank_acc">{html.escape(bank_clean)}</span><button type="button" class="copy-btn" onclick="copyText('bank_acc',this)">คัดลอก</button></div></div>
</div></div><button type="submit" class="submit-btn">ยืนยันออเดอร์และสร้างใบเสร็จ</button>{msg_box}</form></div>
<div class="card"><div class="section-row" style="margin-top:0;"><span class="section-title">ใบเสร็จของฉัน</span></div>{receipt_box}</div></div>
<script>
var MENU_PRICES={[p for _,p in active_menu]};
function showSubmitAlert(txt){{var b=document.getElementById("submit_alert_box");if(!b)return;b.style.display="block";b.innerText=txt;b.scrollIntoView({{behavior:"smooth",block:"nearest"}});}}
function cleanPhoneInput(el){{if(!el)return;var v=el.value.replace(/[^0-9]/g,"").slice(0,10);if(el.value!==v)el.value=v;}}
function validatePhoneForm(){{var el=document.getElementById("contact_phone_inp");if(!el)return true;cleanPhoneInput(el);if(!/^[0-9]{{10}}$/.test(el.value)){{showSubmitAlert("กรุณากรอกเบอร์โทรติดต่อเป็นตัวเลข 10 ตัวเท่านั้นครับ");el.focus();return false;}}return true;}}
function getSelectedTempAdd(i){{var rs=document.getElementsByName("temp_"+i);for(var r=0;r<rs.length;r++)if(rs[r].checked){{var v=parseInt(rs[r].getAttribute("data-add"),10);return isNaN(v)?0:v;}}return 0;}}
function updateSummary(){{var sum=0;for(var i=0;i<MENU_PRICES.length;i++){{var inp=document.getElementById("qty_"+i),card=document.getElementById("card_"+i),pt=document.getElementById("unit_price_"+i),up=MENU_PRICES[i]+getSelectedTempAdd(i);if(pt)pt.innerText=up+"฿";if(!inp)continue;var q=parseInt(inp.value,10);if(isNaN(q)||q<0)q=0;sum+=q*up;if(card)card.classList.toggle("selected",q>0);}}var b=document.getElementById("live_total");if(b)b.innerText="รวม "+sum+" บาท";}}
function cleanQty(inp){{var v=parseInt(inp.value,10);inp.value=(isNaN(v)||v<0)?0:v;updateSummary();}}
function stepQty(id,d){{var inp=document.getElementById(id);if(!inp)return;var c=parseInt(inp.value,10);inp.value=Math.max(0,(isNaN(c)||c<0?0:c)+d);updateSummary();}}
function copyText(id,btn){{var t=document.getElementById(id).innerText.trim().replace(/-/g,"");var done=function(){{var o=btn.innerText;btn.innerText="คัดลอกแล้ว";setTimeout(function(){{btn.innerText=o;}},1500);}};if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(t).then(done);}}else{{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);ta.select();document.execCommand("copy");document.body.removeChild(ta);done();}}}}
updateSummary();
</script></body></html>"""


def _render_staff_login_page(shop_name: str, error_msg: str = "") -> str:
    err_box = f"<div class='msg'>{html.escape(error_msg)}</div>" if error_msg else ""
    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(shop_name)} — เข้าสู่ระบบ</title>
<style>{SHARED_STYLES}body{{max-width:420px;margin:36px auto;}}label{{font-size:12px;font-weight:bold;display:block;}}
input[type="password"]{{width:100%;padding:8px 10px;margin-top:5px;border:1.5px solid #7f5539;border-radius:8px;font-size:13px;background:#fff;color:#2b1810;}}
button{{width:100%;margin-top:12px;padding:10px 12px;background:#432818;color:#fffaf5;border:none;border-radius:10px;font-weight:bold;font-size:14px;cursor:pointer;}}
.back-link{{display:inline-block;margin-top:12px;font-size:12px;font-weight:bold;color:#6f4e37;text-decoration:none;}}</style></head>
<body><div class="card"><h2>เข้าสู่ระบบพนักงาน / ผู้ดูแล</h2><p style="margin:4px 0 12px 0;font-size:12.5px;color:#432818;">สำหรับดูรายการออเดอร์และตั้งค่าระบบร้านโดยไม่ต้องแก้โค้ด</p>{err_box}
<form method="POST" action="/staff/login"><label>รหัสผ่านพนักงาน / ผู้ดูแล</label><input type="password" name="password" required placeholder="กรอกรหัสผ่าน"><button type="submit">เข้าสู่ระบบ</button></form>
<a class="back-link" href="/">← กลับไปหน้าสั่งกาแฟ</a></div></body></html>"""


def _render_orders_list_only_html(stored_orders: list) -> str:
    if not stored_orders:
        return "<div class='empty-box'>ไม่มีออเดอร์ค้างจัดเตรียมครับ (ออเดอร์ที่เคลียร์แล้วถูกเก็บสำรองไว้ในรายงานยอดขายแล้วครับ)</div>"
    cards = []
    for o in reversed(stored_orders):
        oid_esc = html.escape(str(o["order_id"]))
        items_html = "".join(f"<div class='staff-item-line'><span class='staff-menu-name'>{html.escape(str(n or 'กาแฟ'))}</span> <span class='staff-tag'>{html.escape(TEMP_TH_MAP.get(t, t or 'เย็น'))}</span> <span class='staff-tag sweet'>{html.escape(SWEET_TH_MAP.get(sw, sw or 'หวานปกติ'))}</span> <span class='staff-qty'>จำนวน {int(q)} แก้ว</span> <span class='staff-sub'>({int(s)} บาท)</span></div>" for n, t, sw, q, _u, s in o["items"])
        cards.append(f'<div class="staff-order-card"><div class="staff-order-top"><strong>เลขออเดอร์ #{oid_esc} • โต๊ะที่ {html.escape(str(o["table_no"]))} • เบอร์โทร {html.escape(str(o["contact_phone"]))}</strong><span class="sum-pill">รวม {int(o["total"])} บาท</span></div><div class="staff-order-sub">วันและเวลาที่สั่ง: {html.escape(str(o["created_at"]))}</div><div class="staff-order-items"><div class="staff-items-head">รายการที่ต้องจัด:</div>{items_html}</div><div class="staff-order-actions"><a href="/receipt/{oid_esc}" target="_blank">เปิดใบเสร็จลูกค้า</a><a href="/download-pdf/{oid_esc}">ดาวน์โหลดใบเสร็จ PDF</a><form method="POST" action="/staff/orders/clear" style="display:inline;margin:0;"><input type="hidden" name="order_pk_id" value="{int(o["pk_id"])}"><button type="submit" class="clear-order-btn">จัด/เสิร์ฟเสร็จแล้ว (เคลียร์ออก)</button></form></div></div>')
    return "".join(cards)


def render_staff_orders_page(cfg: dict, authenticated: bool, error_msg: str = "", info_msg: str = "") -> str:
    if not authenticated:
        return _render_staff_login_page(cfg.get("shop_name", ""), error_msg=error_msg)
    stored_orders, sig = _query_orders("COALESCE(status, 'active') = 'active'", (), "id ASC"), _get_active_orders_signature()
    info_box = f"<div class='msg'>{html.escape(info_msg)}</div>" if info_msg else ""
    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(cfg.get("shop_name", ""))} — รายการออเดอร์</title>
<style>{SHARED_STYLES}body{{max-width:920px;}}.live-bar{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;background:#f7efe6;border:1px solid #b08968;border-radius:10px;padding:7px 11px;margin-bottom:10px;font-size:12px;color:#432818;font-weight:bold;}}
.new-order-alert{{display:none;justify-content:space-between;align-items:center;gap:10px;background:#2f5d3a;color:#fff;border:2px solid #1e3d26;border-radius:11px;padding:9px 12px;margin-bottom:12px;font-size:13px;font-weight:bold;}}.new-order-alert.show{{display:flex;}}
.dismiss-btn{{background:#fff;color:#1e3d26;border:none;border-radius:7px;padding:4px 10px;font-size:12px;font-weight:bold;cursor:pointer;}}.staff-order-items{{margin-top:7px;padding:8px 10px;background:#fffaf5;border:1px solid #e6ccb2;border-radius:9px;}}
.staff-items-head{{font-size:12px;font-weight:bold;color:#432818;margin-bottom:5px;}}.staff-item-line{{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:4px 0;border-bottom:1px dashed #e6ccb2;}}.staff-item-line:last-child{{border-bottom:none;}}
.staff-menu-name{{font-weight:bold;}}.staff-tag{{background:#ede0d4;border:1px solid #b08968;padding:1px 7px;border-radius:999px;font-size:11.5px;font-weight:bold;}}.staff-tag.sweet{{background:#f7efe6;border-color:#7f5539;color:#432818;}}
.staff-qty{{background:#432818;color:#fffaf5;padding:1px 8px;border-radius:999px;font-size:11.5px;font-weight:bold;}}.staff-sub{{font-size:12px;color:#432818;font-weight:bold;}}.clear-order-btn{{background:#2f5d3a;color:#fff;border:none;border-radius:6px;padding:5px 11px;font-size:12px;font-weight:bold;cursor:pointer;}}</style></head>
<body><div class="card"><div class="top-hdr"><h2 id="orders_title">รายการออเดอร์ที่รอจัดเตรียม ({len(stored_orders)} ออเดอร์)</h2><div class="nav-links">
<a class="nav-btn sec" href="/staff/orders/archive">ประวัติสำรอง / รายงานยอดขาย</a><button type="button" class="nav-btn sec" id="sound_toggle_btn" onclick="toggleAlertSound()">เสียงแจ้งเตือน: เปิด</button>
<a class="nav-btn" href="/staff">ตั้งค่าระบบร้าน</a><a class="nav-btn sec" href="/">ไปหน้าสั่งกาแฟ</a><a class="nav-btn sec" href="/staff/logout">ออกจากระบบ</a></div></div>
{info_box}<div class="live-bar"><span>โหมดเด้งออเดอร์อัตโนมัติทำงานอยู่ (ตรวจสอบทุก 3 วินาที)</span><span id="last_sync_lbl">อัปเดตล่าสุด: ทันที</span></div>
<div class="new-order-alert" id="new_order_alert"><span id="new_order_alert_text">มีออเดอร์ใหม่เข้ามาแล้วครับ</span><button type="button" class="dismiss-btn" onclick="hideNewOrderAlert()">รับทราบ</button></div>
<div id="orders_container">{_render_orders_list_only_html(stored_orders)}</div></div>
<script>
var currentMaxId={sig["max_id"]},soundEnabled=true;
function playChime(){{if(!soundEnabled)return;try{{var AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;var ctx=new AC(),o=ctx.createOscillator(),g=ctx.createGain();o.type="sine";o.frequency.setValueAtTime(880,ctx.currentTime);o.frequency.setValueAtTime(1174.66,ctx.currentTime+0.12);g.gain.setValueAtTime(0.12,ctx.currentTime);g.gain.exponentialRampToValueAtTime(0.001,ctx.currentTime+0.35);o.connect(g);g.connect(ctx.destination);o.start();o.stop(ctx.currentTime+0.36);}}catch(e){{}}}}
function toggleAlertSound(){{soundEnabled=!soundEnabled;var b=document.getElementById("sound_toggle_btn");if(b)b.innerText=soundEnabled?"เสียงแจ้งเตือน: เปิด":"เสียงแจ้งเตือน: ปิด";}}
function hideNewOrderAlert(){{var b=document.getElementById("new_order_alert");if(b)b.classList.remove("show");}}
function refreshOrdersNow(newId){{fetch("/staff/orders?fragment=1",{{cache:"no-store"}}).then(function(r){{return r.ok?r.json():null;}}).then(function(d){{if(!d)return;var c=document.getElementById("orders_container"),t=document.getElementById("orders_title");if(c&&typeof d.html==="string")c.innerHTML=d.html;if(t&&typeof d.count==="number")t.innerText="รายการออเดอร์ที่รอจัดเตรียม ("+d.count+" ออเดอร์)";if(newId){{var ab=document.getElementById("new_order_alert"),at=document.getElementById("new_order_alert_text");if(at)at.innerText="มีออเดอร์ใหม่เข้ามาแล้วครับ — เลขออเดอร์ #"+newId;if(ab)ab.classList.add("show");playChime();}}}}).catch(function(){{}});}}
setInterval(function(){{fetch("/api/orders-status",{{cache:"no-store"}}).then(function(r){{return r.ok?r.json():null;}}).then(function(st){{if(!st)return;var l=document.getElementById("last_sync_lbl");if(l)l.innerText="เช็กล่าสุด: "+new Date().toLocaleTimeString();if(typeof st.max_id==="number"&&st.max_id!==currentMaxId){{var up=st.max_id>currentMaxId;currentMaxId=st.max_id;refreshOrdersNow(up?st.latest_order_id:"");}}}}).catch(function(){{}});}},3000);
</script></body></html>"""


def render_staff_archive_page(cfg: dict, authenticated: bool, error_msg: str = "") -> str:
    if not authenticated:
        return _render_staff_login_page(cfg.get("shop_name", ""), error_msg=error_msg)
    all_orders = _query_orders("", (), "id DESC")
    total_revenue = sum(int(o.get("total", 0)) for o in all_orders)
    completed_count = sum(1 for o in all_orders if o.get("status") == "completed")
    cards_html = "".join(f'<div class="staff-order-card"><div class="staff-order-top"><strong>เลขออเดอร์ #{html.escape(str(o["order_id"]))} • โต๊ะที่ {html.escape(str(o["table_no"]))} • เบอร์โทร {html.escape(str(o["contact_phone"]))}</strong><span class="sum-pill">รวม {int(o["total"])} บาท</span></div><div class="staff-order-sub">เวลาสั่ง: {html.escape(str(o["created_at"]))} • สถานะ: {"เคลียร์/เสร็จสิ้นแล้ว" if o.get("status") == "completed" else "รอจัดเตรียม"}{f" • เคลียร์เมื่อ: {html.escape(str(o[\x27cleared_at\x27]))}" if o.get("cleared_at") else ""}</div><div class="staff-order-actions"><a href="/receipt/{html.escape(str(o["order_id"]))}" target="_blank">เปิดใบเสร็จลูกค้า</a><a href="/download-pdf/{html.escape(str(o["order_id"]))}">ดาวน์โหลดใบเสร็จ PDF</a></div></div>' for o in all_orders) if all_orders else "<div class='empty-box'>ยังไม่มีข้อมูลออเดอร์สำรองในระบบครับ</div>"
    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(cfg.get("shop_name", ""))} — รายงานยอดขาย</title>
<style>{SHARED_STYLES}body{{max-width:920px;}}.summary-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px;}}
.stat-box{{background:#f7efe6;border:1.5px solid #b08968;border-radius:10px;padding:10px;font-size:12px;font-weight:bold;}}.stat-val{{font-size:16px;color:#432818;margin-top:2px;}}
@media(max-width:640px){{.summary-grid{{grid-template-columns:1fr;}}}}</style></head>
<body><div class="card"><div class="top-hdr"><h2>ข้อมูลสำรองออเดอร์ทั้งหมดและรายงานยอดขาย</h2><div class="nav-links">
<a class="nav-btn" href="/staff/orders/report.csv">ดาวน์โหลดรายงานยอดขาย (CSV)</a><a class="nav-btn sec" href="/staff/orders">กลับหน้าคิวออเดอร์</a><a class="nav-btn sec" href="/staff">ตั้งค่าระบบร้าน</a></div></div>
<div class="summary-grid"><div class="stat-box"><div>ออเดอร์ทั้งหมดที่สำรองไว้</div><div class="stat-val">{len(all_orders)} รายการ</div></div><div class="stat-box"><div>เคลียร์/เสิร์ฟเสร็จแล้ว</div><div class="stat-val">{completed_count} รายการ</div></div><div class="stat-box"><div>ยอดขายรวมสะสม</div><div class="stat-val">{total_revenue} บาท</div></div></div>
{cards_html}</div></body></html>"""


def render_staff_page(cfg: dict, authenticated: bool, edit_unlocked: bool = False, error_msg: str = "", info_msg: str = "") -> str:
    if not authenticated:
        return _render_staff_login_page(cfg.get("shop_name", ""), error_msg=error_msg)
    dis = "" if edit_unlocked else " disabled"
    menu_rows = "".join(f'<div class="menu-cfg-row" id="menu_row_{i}"><label class="active-chk"><input type="checkbox" name="menu_active_{i}" value="1"{" checked" if m.get("active", True) else ""}{dis}><span>เปิดขาย</span></label><input type="text" name="menu_name_{i}" value="{html.escape(str(m.get("name", "")))}" placeholder="ชื่อเมนู" required{dis}><input type="number" name="menu_price_{i}" value="{int(m.get("price", 0))}" min="1" max="5000" required{dis}><button type="button" class="del-menu-btn" onclick="removeMenuRow(\'menu_row_{i}\')"{dis}>ลบ</button></div>' for i, m in enumerate(cfg.get("menu", [])))
    cur_era, cur_tf = str(cfg.get("calendar_era", "BE")).upper(), str(cfg.get("time_format", "24h")).lower()
    has_undo = bool(cfg.get("prev_settings_json", "").strip())
    undo_btn = '<button type="submit" class="undo-btn">ย้อนกลับการตั้งค่าล่าสุด (Undo)</button>' if has_undo else '<button type="button" class="undo-btn disabled" disabled>ไม่มีประวัติให้ย้อนกลับ (Undo)</button>'
    unlock_panel = '<form method="POST" action="/staff/unlock" style="display:flex;gap:8px;margin:0;"><input type="hidden" name="action_mode" value="lock"><button type="submit" class="unlock-btn unlocked">ล็อกช่องแก้ไขกลับ</button></form>' if edit_unlocked else '<form method="POST" action="/staff/unlock" style="display:flex;gap:6px;flex-wrap:wrap;margin:0;"><input type="hidden" name="action_mode" value="unlock"><input type="password" name="unlock_password" placeholder="รหัสพนักงานเพื่อปลดล็อก" required class="unlock-pass-inp"><button type="submit" class="unlock-btn">ปลดล็อกโดยรหัสพนักงาน</button></form>'
    msg_html = (f"<div class='msg'>{html.escape(info_msg)}</div>" if info_msg else "") + (f"<div class='msg err'>{html.escape(error_msg)}</div>" if error_msg else "")

    return f"""<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(cfg.get("shop_name", ""))} — ตั้งค่าระบบร้าน</title>
<style>{SHARED_STYLES}body{{max-width:920px;}}.guard-bar{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;background:#f7efe6;border:1.5px solid #7f5539;border-radius:12px;padding:10px 12px;margin-bottom:12px;}}
.lock-status{{font-size:12.5px;font-weight:bold;}}.guard-actions{{display:flex;gap:8px;flex-wrap:wrap;align-items:center;}}
.unlock-pass-inp{{width:195px;padding:6px 9px;border:1.5px solid #7f5539;border-radius:8px;background:#fff;color:#2b1810;font-size:12.5px;}}
.unlock-btn{{background:#6f4e37;color:#fffaf5;border:none;border-radius:8px;padding:7px 12px;font-size:12px;font-weight:bold;cursor:pointer;}}.unlock-btn.unlocked{{background:#2f5d3a;}}
.undo-btn{{background:#fffaf5;color:#432818;border:1.5px solid #432818;border-radius:8px;padding:6px 12px;font-size:12px;font-weight:bold;cursor:pointer;}}.undo-btn.disabled{{opacity:0.45;cursor:not-allowed;}}
.cfg-grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;}}.cfg-grid.three{{grid-template-columns:repeat(3,1fr);}}.full-span{{grid-column:1/-1;}}
label.field-lbl{{display:block;font-size:12px;font-weight:bold;}}input[type="text"],input[type="number"],input[type="password"],select.cfg-select{{width:100%;padding:7px 9px;margin-top:4px;border:1.5px solid #7f5539;border-radius:8px;background:#fff;color:#2b1810;font-size:13px;}}
input:disabled,select:disabled,button:disabled{{background:#efe6dc;color:#5c493e;border-color:#b08968;cursor:not-allowed;}}
.time-preview-box{{margin-top:8px;padding:8px 10px;background:#f7efe6;border:1px solid #b08968;border-radius:8px;font-size:12px;font-weight:bold;}}
.confirm-box,.export-box{{margin-top:14px;padding:12px;background:#f7efe6;border:1.5px solid #432818;border-radius:12px;}}.export-box{{border-color:#7f5539;}}
.menu-toolbar,.export-hdr{{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;gap:8px;flex-wrap:wrap;}}
.add-menu-btn{{background:#2f5d3a;color:#fffaf5;border:none;border-radius:8px;padding:6px 12px;font-size:12px;font-weight:bold;cursor:pointer;}}
.del-menu-btn{{background:#7c2d12;color:#fffaf5;border:none;border-radius:7px;padding:6px 10px;font-size:12px;font-weight:bold;cursor:pointer;}}
.menu-cfg-list{{display:flex;flex-direction:column;gap:7px;background:#f7efe6;padding:10px;border-radius:10px;border:1px solid #ddb892;}}
.menu-cfg-row{{display:grid;grid-template-columns:82px 1fr 90px 54px;gap:8px;align-items:center;}}.menu-cfg-row input{{margin-top:0;}}
.active-chk{{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:bold;cursor:pointer;}}
button.save-btn{{width:100%;margin-top:12px;padding:11px 14px;background:linear-gradient(135deg,#432818 0%,#6f4e37 100%);color:#fffaf5;border:none;border-radius:11px;font-size:14px;font-weight:bold;cursor:pointer;}}
.copy-cfg-btn{{background:#432818;color:#fffaf5;border:none;border-radius:8px;padding:6px 12px;font-size:12px;font-weight:bold;cursor:pointer;}}
textarea.export-ta{{width:100%;min-height:150px;padding:8px 10px;border:1px solid #b08968;border-radius:8px;background:#fffaf5;color:#2b1810;font-family:Consolas,monospace;font-size:11.5px;line-height:1.4;}}
@media(max-width:640px){{.cfg-grid,.cfg-grid.three{{grid-template-columns:1fr;}}.menu-cfg-row{{grid-template-columns:76px 1fr 74px 48px;gap:6px;}}.unlock-pass-inp{{width:100%;}}}}</style></head>
<body><div class="card"><div class="top-hdr"><h2>แฟลตฟอร์มตั้งค่าระบบร้าน (ไม่ต้องแก้โค้ด)</h2><div class="nav-links">
<a class="nav-btn" href="/staff/orders">ดูรายการออเดอร์</a><a class="nav-btn sec" href="/staff/orders/archive">รายงานยอดขาย</a><a class="nav-btn sec" href="/">ไปหน้าสั่งกาแฟ</a><a class="nav-btn sec" href="/staff/logout">ออกจากระบบ</a></div></div>
{msg_html}<div class="guard-bar"><span class="lock-status">{"สถานะ: ปลดล็อกด้วยรหัสพนักงานแล้ว — ตรวจสอบข้อมูลก่อนบันทึก" if edit_unlocked else "สถานะ: ล็อกช่องแก้ไขอยู่ (ต้องกรอกรหัสพนักงานเพื่อปลดล็อก)"}</span>
<div class="guard-actions">{unlock_panel}<form method="POST" action="/staff/settings/undo" style="display:inline;margin:0;">{undo_btn}</form></div></div>
<form method="POST" action="/staff/settings" id="settings_form">
<h3>1. ข้อมูลร้านและใบเสร็จ</h3><div class="cfg-grid">
<div><label class="field-lbl">ชื่อร้าน</label><input type="text" name="shop_name" value="{html.escape(str(cfg.get("shop_name", "")))}" required{dis}></div>
<div><label class="field-lbl">เบอร์โทรร้าน</label><input type="text" name="shop_phone" value="{html.escape(str(cfg.get("shop_phone", "")))}" required{dis}></div>
<div class="full-span"><label class="field-lbl">ที่อยู่ร้านบนใบเสร็จ</label><input type="text" name="shop_address" value="{html.escape(str(cfg.get("shop_address", "")))}" required{dis}></div></div>
<h3>2. วันที่ รูปแบบเวลา และการตั้งเวลา</h3><div class="cfg-grid three">
<div><label class="field-lbl">ระบบปีปฏิทิน</label><select name="calendar_era" class="cfg-select"{dis}><option value="AD"{' selected' if cur_era=='AD' else ''}>ค.ศ. (สากล)</option><option value="BE"{' selected' if cur_era=='BE' else ''}>พ.ศ. (ไทย +543)</option></select></div>
<div><label class="field-lbl">รูปแบบเวลา</label><select name="time_format" class="cfg-select"{dis}><option value="12h"{' selected' if cur_tf=='12h' else ''}>12 ชั่วโมง (AM/PM)</option><option value="24h"{' selected' if cur_tf=='24h' else ''}>24 ชั่วโมง (00:00-23:59)</option></select></div>
<div><label class="field-lbl">ชดเชยเวลาจาก UTC (นาที เช่น 420 = +7 ชม.)</label><input type="number" name="tz_offset_minutes" value="{int(cfg.get("tz_offset_minutes", 420))}" min="-840" max="840" required{dis}></div></div>
<div class="time-preview-box">ตัวอย่างวันและเวลาปัจจุบันตามการตั้งค่า: {html.escape(_now_shop_str(cfg))}</div>
<h3>3. ข้อมูลการรับโอนเงินและจำนวนโต๊ะ</h3><div class="cfg-grid">
<div><label class="field-lbl">พร้อมเพย์</label><input type="text" name="promptpay_id" value="{html.escape(str(cfg.get("promptpay_id", "")))}" required{dis}></div>
<div><label class="field-lbl">ชื่อธนาคาร</label><input type="text" name="bank_name" value="{html.escape(str(cfg.get("bank_name", "")))}" required{dis}></div>
<div><label class="field-lbl">เลขที่บัญชี</label><input type="text" name="bank_account_number" value="{html.escape(str(cfg.get("bank_account_number", "")))}" required{dis}></div>
<div><label class="field-lbl">ชื่อบัญชี</label><input type="text" name="bank_account_name" value="{html.escape(str(cfg.get("bank_account_name", "")))}" required{dis}></div>
<div><label class="field-lbl">จำนวนโต๊ะทั้งหมด (1 - 200)</label><input type="number" name="table_count" value="{int(cfg.get("table_count", 20))}" min="1" max="200" required{dis}></div>
<div><label class="field-lbl">เปลี่ยนรหัสผ่านเข้าสู่ระบบ (เว้นว่างหากไม่เปลี่ยน)</label><input type="password" name="new_staff_password" placeholder="กรอกรหัสผ่านใหม่"{dis}></div></div>
<h3>4. ส่วนเพิ่มราคาตามรูปแบบ (บาท)</h3><div class="cfg-grid three">
<div><label class="field-lbl">ร้อน (+บาท)</label><input type="number" name="temp_hot_add" value="{int(cfg.get("temp_hot_add", 0))}" min="0" max="500" required{dis}></div>
<div><label class="field-lbl">เย็น (+บาท)</label><input type="number" name="temp_iced_add" value="{int(cfg.get("temp_iced_add", 5))}" min="0" max="500" required{dis}></div>
<div><label class="field-lbl">ปั่น (+บาท)</label><input type="number" name="temp_frappe_add" value="{int(cfg.get("temp_frappe_add", 15))}" min="0" max="500" required{dis}></div></div>
<div class="menu-toolbar"><h3 style="margin:0;">5. รายการเมนูและราคาฐาน (บาท)</h3><button type="button" class="add-menu-btn" onclick="addMenuRow()"{dis}>+ เพิ่มเมนู</button></div>
<div class="menu-cfg-list" id="menu_cfg_list">{menu_rows}</div>
<div class="confirm-box"><label class="field-lbl">ยืนยันตัวตนก่อนบันทึก: กรอกรหัสผ่านพนักงานเพื่อดึงสติและยืนยันการบันทึกข้อมูล</label>
<input type="password" name="confirm_password" id="confirm_password" placeholder="กรอกรหัสผ่านพนักงานเพื่อยืนยันการบันทึก" required{dis}>
<button type="submit" class="save-btn" id="save_settings_btn"{dis}>ยืนยันรหัสผ่านและบันทึกการตั้งค่า</button></div></form>
<div class="export-box"><div class="export-hdr"><label class="field-lbl" style="margin:0;">คัดลอกการตั้งค่าปัจจุบัน (สำหรับส่งให้ปรับโค้ดต่อโดยไม่ต้องพิมพ์เอง)</label><button type="button" class="copy-cfg-btn" onclick="copySettingsExport(this)">คัดลอกการตั้งค่า</button></div>
<textarea class="export-ta" id="settings_export_ta" readonly>{html.escape(_export_settings_text(cfg))}</textarea></div></div>
<script>
var nextMenuIdx={len(cfg.get("menu", []))},isUnlocked={"true" if edit_unlocked else "false"};
function reindexMenuRows(){{var l=document.getElementById("menu_cfg_list");if(!l)return;l.querySelectorAll(".menu-cfg-row").forEach(function(r,i){{var c=r.querySelector("input[type='checkbox']"),n=r.querySelector("input[type='text']"),p=r.querySelector("input[type='number']");if(c)c.name="menu_active_"+i;if(n)n.name="menu_name_"+i;if(p)p.name="menu_price_"+i;}});}}
function addMenuRow(){{if(!isUnlocked)return;var l=document.getElementById("menu_cfg_list");if(!l)return;var id="menu_row_new_"+(nextMenuIdx++),d=document.createElement("div");d.className="menu-cfg-row";d.id=id;d.innerHTML='<label class="active-chk"><input type="checkbox" name="menu_active_tmp" value="1" checked><span>เปิดขาย</span></label><input type="text" name="menu_name_tmp" placeholder="ชื่อเมนูใหม่" required><input type="number" name="menu_price_tmp" value="55" min="1" max="5000" required><button type="button" class="del-menu-btn" onclick="removeMenuRow(\\''+id+'\\')">ลบ</button>';l.appendChild(d);reindexMenuRows();}}
function removeMenuRow(id){{if(!isUnlocked)return;var l=document.getElementById("menu_cfg_list"),rows=l?l.querySelectorAll(".menu-cfg-row"):[];if(rows.length<=1)return;var el=document.getElementById(id);if(el)el.remove();reindexMenuRows();}}
function copySettingsExport(btn){{var ta=document.getElementById("settings_export_ta");if(!ta)return;var done=function(){{var o=btn.innerText;btn.innerText="คัดลอกแล้ว";setTimeout(function(){{btn.innerText=o;}},1500);}};if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(ta.value).then(done);}}else{{ta.select();document.execCommand("copy");done();}}}}
</script></body></html>"""


def parse_multipart(body: bytes, content_type: str) -> dict:
    fields = {}
    if "boundary=" not in content_type:
        return fields
    boundary = content_type.split("boundary=")[-1].strip().strip('"')
    for part in body.split(("--" + boundary).encode("utf-8"))[1:]:
        if part.startswith(b"--"):
            break
        part = part.lstrip(b"\r\n")
        if part.endswith(b"\r\n"):
            part = part[:-2]
        hdr_end = part.find(b"\r\n\r\n")
        if hdr_end == -1:
            continue
        name = None
        for line in part[:hdr_end].decode("utf-8", errors="ignore").split("\r\n"):
            if line.lower().startswith("content-disposition:"):
                for tok in line.split(";"):
                    tok = tok.strip()
                    if tok.startswith("name="):
                        name = tok[5:].strip('"')
        if name:
            fields[name] = part[hdr_end + 4:].decode("utf-8", errors="ignore")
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
        for k, v in (extra_headers or {}).items():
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
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        cfg = _load_settings()
        raw_path = self.path
        path = raw_path.split("?")[0]
        qs = parse_qs(raw_path.split("?", 1)[1]) if "?" in raw_path else {}
        cookie_hdr = self.headers.get("Cookie", "")
        is_staff = _is_staff_authenticated(cookie_hdr, cfg["staff_password"])
        edit_unlocked = is_staff and _is_edit_unlocked(cookie_hdr, cfg["staff_password"])

        if path == "/":
            oid = qs.get("order", [""])[0].strip().upper()
            self._send_html(render_main_page(cfg, latest_order=_find_order_by_id(oid) if oid else None), 200)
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
            csv_bytes = _build_sales_csv_bytes(_query_orders("", (), "id DESC"))
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="sales_report.csv"')
            self.send_header("Content-Length", str(len(csv_bytes)))
            self.end_headers()
            self.wfile.write(csv_bytes)
            return

        if path == "/staff/orders":
            if qs.get("fragment", [""])[0] == "1":
                if not is_staff:
                    self._send_json({"ok": False, "error": "unauthorized"}, 401)
                    return
                orders_list, sig = _query_orders("COALESCE(status, 'active') = 'active'", (), "id ASC"), _get_active_orders_signature()
                self._send_json({"ok": True, "count": len(orders_list), "max_id": sig["max_id"], "latest_order_id": sig["latest_order_id"], "html": _render_orders_list_only_html(orders_list)}, 200)
                return
            cleared_oid = qs.get("cleared", [""])[0].strip()
            info_msg = f"เคลียร์ออเดอร์ #{cleared_oid} ออกจากหน้าคิวแล้ว และสำรองข้อมูลไว้ในรายงานยอดขายเรียบร้อยครับ" if cleared_oid else ""
            self._send_html(render_staff_orders_page(cfg, authenticated=is_staff, info_msg=info_msg), 200)
            return

        if path == "/staff":
            msgs = {"saved": "ยืนยันรหัสผ่านและบันทึกการตั้งค่าระบบเรียบร้อยแล้วครับ", "undone": "ย้อนกลับการตั้งค่าล่าสุด (Undo) เรียบร้อยแล้วครับ", "unlocked": "ปลดล็อกช่องแก้ไขด้วยรหัสพนักงานเรียบร้อยแล้วครับ", "locked": "ล็อกช่องแก้ไขกลับเรียบร้อยแล้วครับ"}
            info_msg = next((txt for flag, txt in msgs.items() if qs.get(flag, [""])[0] == "1"), "")
            self._send_html(render_staff_page(cfg, authenticated=is_staff, edit_unlocked=edit_unlocked, info_msg=info_msg), 200)
            return

        if path == "/staff/logout":
            self._redirect("/staff", {"Set-Cookie": "robo_staff=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"})
            return

        if path.startswith("/receipt/"):
            order_obj = _find_order_by_id(os.path.basename(path[len("/receipt/"):]))
            if not order_obj:
                self.send_response(404)
                self.end_headers()
                return
            self._send_html(_render_receipt_html(order_obj, cfg, include_actions=True), 200)
            return

        if path.startswith("/download-pdf/"):
            order_obj = _find_order_by_id(os.path.basename(path[len("/download-pdf/"):]).replace(".pdf", ""))
            if not order_obj:
                self._send_html("ไม่พบข้อมูลออเดอร์นี้ กรุณาสร้างออเดอร์ใหม่ครับ", 404)
                return
            try:
                pdf_bytes = build_pdf_bytes(order_obj, cfg)
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", f'attachment; filename="receipt_{order_obj["order_id"]}.pdf"')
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
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        content_type = self.headers.get("Content-Type", "")
        cookie_hdr = self.headers.get("Cookie", "")
        is_staff = _is_staff_authenticated(cookie_hdr, cfg["staff_password"])
        edit_unlocked = is_staff and _is_edit_unlocked(cookie_hdr, cfg["staff_password"])

        if path == "/staff/login":
            password = _extract_form_fields(body, content_type).get("password", "")
            if hmac.compare_digest(password, cfg["staff_password"]):
                self._redirect("/staff", {"Set-Cookie": f"robo_staff=staff_ok.{_cookie_sig('auth', cfg['staff_password'])}; Path=/; HttpOnly; SameSite=Lax"})
            else:
                self._send_html(_render_staff_login_page(cfg["shop_name"], error_msg="รหัสผ่านไม่ถูกต้องครับ"), 401)
            return

        if path in ("/staff/orders/clear", "/staff/unlock", "/staff/settings/undo", "/staff/settings") and not is_staff:
            self._send_html(_render_staff_login_page(cfg["shop_name"], error_msg="กรุณาเข้าสู่ระบบก่อนครับ"), 401)
            return

        if path == "/staff/orders/clear":
            raw_pk = _extract_form_fields(body, content_type).get("order_pk_id", "0").strip()
            pk_id = int(raw_pk) if raw_pk.isdigit() else 0
            cleared_obj = _clear_order_atomic(pk_id, cfg) if pk_id > 0 else None
            self._redirect(f"/staff/orders?cleared={quote(cleared_obj['order_id'])}" if cleared_obj else "/staff/orders")
            return

        if path == "/staff/unlock":
            fields = _extract_form_fields(body, content_type)
            if fields.get("action_mode", "unlock").strip() == "lock":
                self._redirect("/staff?locked=1", {"Set-Cookie": "robo_edit=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"})
                return
            if not hmac.compare_digest(fields.get("unlock_password", ""), cfg["staff_password"]):
                self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=False, error_msg="รหัสพนักงานไม่ถูกต้อง — ยังคงล็อกช่องแก้ไขไว้ครับ"), 401)
                return
            self._redirect("/staff?unlocked=1", {"Set-Cookie": f"robo_edit=edit_ok.{_cookie_sig('unlock', cfg['staff_password'])}; Path=/; HttpOnly; SameSite=Lax"})
            return

        if path == "/staff/settings/undo":
            try:
                if not _undo_last_settings(cfg):
                    self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=edit_unlocked, error_msg="ไม่มีประวัติการตั้งค่าก่อนหน้าให้ย้อนกลับครับ"), 400)
                    return
                self._redirect("/staff?undone=1")
            except Exception as exc:
                traceback.print_exc()
                self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=edit_unlocked, error_msg=f"ย้อนกลับการตั้งค่าไม่สำเร็จ: {exc}"), 500)
            return

        if path == "/staff/settings":
            if not edit_unlocked:
                self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=False, error_msg="กรุณาปลดล็อกโดยรหัสพนักงานก่อนแก้ไขและบันทึกครับ"), 403)
                return
            try:
                fields = _extract_form_fields(body, content_type)
                if not hmac.compare_digest(fields.get("confirm_password", ""), cfg["staff_password"]):
                    self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=True, error_msg="รหัสผ่านยืนยันไม่ถูกต้อง — ข้อมูลยังไม่ถูกบันทึกครับ"), 401)
                    return
                req_texts = [fields.get(k, "").strip() for k in ("shop_name", "shop_address", "shop_phone", "promptpay_id", "bank_name", "bank_account_number", "bank_account_name")]
                if not all(req_texts):
                    self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=True, error_msg="กรุณากรอกข้อมูลร้านและการโอนเงินให้ครบถ้วนครับ"), 400)
                    return
                updated_menu, idx = [], 0
                while f"menu_name_{idx}" in fields:
                    m_name = fields.get(f"menu_name_{idx}", "").strip()
                    m_p_raw = fields.get(f"menu_price_{idx}", "0").strip()
                    m_p = int(m_p_raw) if m_p_raw.isdigit() else 0
                    if m_name and m_p > 0:
                        updated_menu.append({"name": m_name, "price": m_p, "active": fields.get(f"menu_active_{idx}") == "1"})
                    idx += 1
                if not any(m["active"] for m in updated_menu):
                    self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=True, error_msg="ต้องเปิดขายเมนูอย่างน้อย 1 รายการครับ"), 400)
                    return
                snap_before = json.dumps(_cfg_payload(cfg), ensure_ascii=False)
                new_pass = fields.get("new_staff_password", "").strip()
                era_raw = fields.get("calendar_era", "BE").strip().upper()
                tf_raw = fields.get("time_format", "24h").strip().lower()
                updates = {
                    "shop_name": req_texts[0], "shop_address": req_texts[1], "shop_phone": req_texts[2],
                    "promptpay_id": req_texts[3], "bank_name": req_texts[4], "bank_account_number": req_texts[5], "bank_account_name": req_texts[6],
                    "calendar_era": era_raw if era_raw in ("AD", "BE") else "BE",
                    "time_format": tf_raw if tf_raw in ("12h", "24h") else "24h",
                    "tz_offset_minutes": _clamp_int(fields.get("tz_offset_minutes"), -840, 840, 420),
                    "table_count": _clamp_int(fields.get("table_count"), 1, 200, 20),
                    "temp_hot_add": _clamp_int(fields.get("temp_hot_add"), 0, 500, 0),
                    "temp_iced_add": _clamp_int(fields.get("temp_iced_add"), 0, 500, 5),
                    "temp_frappe_add": _clamp_int(fields.get("temp_frappe_add"), 0, 500, 15),
                }
                _save_settings(updates, new_menu=updated_menu, new_password=new_pass, prev_snapshot_json=snap_before)
                refreshed = _load_settings()
                extra_hdr = {"Set-Cookie": f"robo_staff=staff_ok.{_cookie_sig('auth', refreshed['staff_password'])}; Path=/; HttpOnly; SameSite=Lax"} if new_pass else None
                self._redirect("/staff?saved=1", extra_hdr)
            except Exception as exc:
                traceback.print_exc()
                self._send_html(render_staff_page(cfg, authenticated=True, edit_unlocked=True, error_msg=f"บันทึกการตั้งค่าไม่สำเร็จ: {exc}"), 500)
            return

        if path != "/order":
            self.send_response(404)
            self.end_headers()
            return

        try:
            fields = parse_multipart(body, content_type)
            contact_phone = fields.get("contact_phone", "").strip()
            if not (contact_phone.isdigit() and len(contact_phone) == 10):
                self._send_html(render_main_page(cfg, "กรุณากรอกเบอร์โทรติดต่อเป็นตัวเลข 10 ตัวเท่านั้นครับ"), 400)
                return
            raw_table = fields.get("table_no", "").strip()
            table_no = raw_table if raw_table in _get_table_numbers(cfg) else ""
            if not table_no:
                self._send_html(render_main_page(cfg, "กรุณาเลือกเลขโต๊ะจากรายการดร็อปดาวน์ก่อนครับ"), 400)
                return
            temp_map = dict(_get_temp_options(cfg))
            def_temp = list(temp_map.keys())[1] if len(temp_map) > 1 else list(temp_map.keys())[0]
            selected_items, total = [], 0
            for idx, (name, base_p) in enumerate(_get_active_menu(cfg)):
                q_str = fields.get(f"qty_{idx}", "0").strip()
                qty = int(q_str) if q_str.isdigit() else 0
                if qty > 0:
                    t_lbl = fields.get(f"temp_{idx}", def_temp).strip()
                    if t_lbl not in temp_map:
                        t_lbl = def_temp
                    s_lbl = fields.get(f"sweet_{idx}", SWEET_OPTIONS[0]).strip()
                    if s_lbl not in SWEET_OPTIONS:
                        s_lbl = SWEET_OPTIONS[0]
                    sub = (base_p + temp_map[t_lbl]) * qty
                    total += sub
                    selected_items.append((name, t_lbl, s_lbl, qty, base_p + temp_map[t_lbl], sub))
            if not selected_items or total <= 0:
                self._send_html(render_main_page(cfg, "กรุณาเลือกเมนูกาแฟอย่างน้อย 1 แก้วครับ"), 400)
                return
            order = _create_order_atomic(cfg, contact_phone, table_no, selected_items, total)
            self._send_html(render_main_page(cfg, f"ยืนยันออเดอร์และสร้างใบเสร็จแล้ว (#{order['order_id']})", latest_order=order), 200)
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
