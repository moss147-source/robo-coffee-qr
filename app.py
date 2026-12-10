<style>
  * { box-sizing: border-box; }
  body {
    font-family: "Noto Sans Thai", "Tahoma", sans-serif;
    max-width: 1260px;
    width: 100%;
    margin: 0 auto;
    padding: 12px 16px 24px 16px;
    background: linear-gradient(160deg, #ede0d4 0%, #f5ebe0 100%);
    color: #2b1810;
    overflow-x: hidden;
  }
  .pc-layout {
    display: grid;
    grid-template-columns: minmax(0, 1.35fr) minmax(350px, 1fr);
    gap: 14px;
    align-items: start;
  }
  .pc-left-col > .card + .card {
    margin-top: 12px;
  }
  .pc-right-col {
    display: flex;
    flex-direction: column;
    gap: 12px;
    position: sticky;
    top: 12px;
  }
  .card {
    background: #fffaf5;
    border: 2px solid #432818;
    border-radius: 14px;
    padding: 12px 14px;
    box-shadow: 0 4px 14px rgba(67, 40, 24, 0.12);
    min-width: 0;
  }
  .view-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
  }
  .view-btns {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
  .view-btn {
    background: #f7efe6;
    color: #432818;
    border: 1px solid #7f5539;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: bold;
    cursor: pointer;
  }
  .view-btn.active {
    background: #432818;
    color: #fffaf5;
  }
  .form-row-2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }
  .menu-grid-pc {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }
  .opt-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 4px;
  }
  .opt-btn {
    min-width: 0;
    padding: 5px 4px;
    font-size: 11px;
    line-height: 1.2;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .submit-btn {
    width: 100%;
    padding: 10px 14px;
    border-radius: 10px;
    border: none;
    background: #432818;
    color: #fffaf5;
    font-size: 14px;
    font-weight: bold;
    cursor: pointer;
    margin-top: 10px;
  }
  img, svg { max-width: 100%; height: auto; }

  body[data-view="landscape"] .pc-layout {
    grid-template-columns: minmax(0, 1.35fr) minmax(350px, 1fr);
  }
  body[data-view="landscape"] .pc-right-col {
    position: sticky;
    top: 12px;
  }
  body[data-view="landscape"] .menu-grid-pc {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  body[data-view="portrait"] .pc-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  body[data-view="portrait"] .pc-right-col {
    position: static;
  }
  body[data-view="portrait"] .menu-grid-pc {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  @media (max-width: 960px) {
    body:not([data-view]) .pc-layout {
      grid-template-columns: minmax(0, 1fr);
    }
    body:not([data-view]) .pc-right-col {
      position: static;
    }
    body:not([data-view]) .menu-grid-pc {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    body:not([data-view]) .form-row-2 {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>

<div class="view-bar">
  <div class="view-btns">
    <button type="button" class="view-btn" data-mode="auto" onclick="setViewMode('auto')">อัตโนมัติ</button>
    <button type="button" class="view-btn" data-mode="landscape" onclick="setViewMode('landscape')">แนวนอน</button>
    <button type="button" class="view-btn" data-mode="portrait" onclick="setViewMode('portrait')">แนวตั้ง</button>
  </div>
</div>

<div class="pc-layout">
  <div class="pc-left-col">
    <div class="card">
      <div class="form-row-2">
        <div>
          <label for="phone">เบอร์โทร</label>
          <input id="phone" name="phone" type="tel" placeholder="เช่น 0812345678" style="width:100%; padding:8px; margin-top:4px;">
        </div>
        <div>
          <label for="table_no">โต๊ะที่</label>
          <select id="table_no" name="table_no" style="width:100%; padding:8px; margin-top:4px;">
            <option value="">เลือกเลขโต๊ะ</option>
          </select>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="menu-grid-pc">
        <!-- ใส่การ์ดเมนูของแต่ละรายการตรงนี้ -->
      </div>
    </div>
  </div>

  <div class="pc-right-col">
    <div class="card">
      <!-- กล่องใบเสร็จของฉัน -->
      <div>ใบเสร็จของฉัน</div>
    </div>

    <div class="card">
      <!-- กล่องชำระเงินและปุ่มยืนยันออเดอร์ -->
      <div>ช่องทางการชำระเงิน</div>
      <button type="submit" class="submit-btn">ยืนยันออเดอร์และสร้างใบเสร็จ</button>
    </div>
  </div>
</div>

<script>
  function syncViewButtons(mode) {
    document.querySelectorAll(".view-btn").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-mode") === (mode || "auto"));
    });
  }
  function setViewMode(mode) {
    if (mode === "auto") {
      document.body.removeAttribute("data-view");
      localStorage.removeItem("robo_view_mode");
      syncViewButtons("auto");
    } else {
      document.body.setAttribute("data-view", mode);
      localStorage.setItem("robo_view_mode", mode);
      syncViewButtons(mode);
    }
  }
  (function () {
    const saved = localStorage.getItem("robo_view_mode");
    if (saved === "landscape" || saved === "portrait") {
      document.body.setAttribute("data-view", saved);
      syncViewButtons(saved);
    } else {
      syncViewButtons("auto");
    }
  })();
</script>
import json
import os
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DB_PATH = os.environ.get("DB_PATH", "robo_coffee.db")

MENU_ITEMS = [
    {"id": "espresso", "name": "Espresso", "price": 45, "cat": "Coffee"},
    {"id": "americano", "name": "Americano", "price": 50, "cat": "Coffee"},
    {"id": "latte", "name": "Cafe Latte", "price": 60, "cat": "Coffee"},
    {"id": "cappuccino", "name": "Cappuccino", "price": 60, "cat": "Coffee"},
    {"id": "mocha", "name": "Mocha", "price": 65, "cat": "Coffee"},
    {"id": "matcha", "name": "Matcha Latte", "price": 65, "cat": "Non-Coffee"},
]


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_date TEXT NOT NULL,
            order_no INTEGER NOT NULL,
            table_no TEXT NOT NULL,
            phone TEXT NOT NULL,
            items_json TEXT NOT NULL,
            total INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def next_order_no(order_date: str) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT MAX(order_no) FROM orders WHERE order_date = ?", (order_date,))
    row = cur.fetchone()
    conn.close()
    return (row[0] or 0) + 1


def create_order(table_no: str, phone: str, items: list, total: int):
    now = datetime.now()
    order_date = now.strftime("%Y-%m-%d")
    order_no = next_order_no(order_date)
    created_at = now.strftime("%Y-%m-%d %I:%M %p")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO orders (order_date, order_no, table_no, phone, items_json, total, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (order_date, order_no, table_no, phone, json.dumps(items, ensure_ascii=False), total, created_at),
    )
    conn.commit()
    order_id = cur.lastrowid
    conn.close()
    return {
        "id": order_id,
        "order_date": order_date,
        "order_no": order_no,
        "table_no": table_no,
        "phone": phone,
        "items": items,
        "total": total,
        "created_at": created_at,
    }


def list_orders():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 50")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    for r in rows:
        try:
            r["items"] = json.loads(r["items_json"])
        except Exception:
            r["items"] = []
    return rows


def render_page(last_order=None):
    menu_cards = []
    for item in MENU_ITEMS:
        menu_cards.append(
            f"""
            <div class="menu-card" onclick="addItem('{item['id']}', '{item['name']}', {item['price']})">
              <div class="menu-cat">{item['cat']}</div>
              <div class="menu-name">{item['name']}</div>
              <div class="menu-price">{item['price']} THB</div>
            </div>
            """
        )
    menu_html = "\n".join(menu_cards)

    receipt_html = ""
    if last_order:
        lines = "".join(
            f"<li>{x['name']} x {x['qty']} = {x['price'] * x['qty']} THB</li>"
            for x in last_order["items"]
        )
        receipt_html = f"""
        <div class="receipt-box">
          <h3>Order #{last_order['order_no']} ({last_order['created_at']})</h3>
          <div>Table: {last_order['table_no']} | Phone: {last_order['phone']}</div>
          <ul>{lines}</ul>
          <div class="total-line">Total: {last_order['total']} THB</div>
        </div>
        """

    orders_rows = []
    for o in list_orders():
        summary = ", ".join(f"{x['name']} x{x['qty']}" for x in o["items"])
        orders_rows.append(
            f"""
            <div class="order-row">
              <strong>#{o['order_no']}</strong> | โต๊ะที่ {o['table_no']} | {o['total']} THB<br>
              <span>{summary}</span><br>
              <small>{o['phone']} - {o['created_at']}</small>
            </div>
            """
        )
    orders_html = "\n".join(orders_rows) if orders_rows else "<div class='muted'>ยังไม่มีรายการสั่งซื้อ</div>"

    table_options = "\n".join(
        f'<option value="{i}">โต๊ะที่ {i}</option>' for i in range(1, 13)
    )

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROBO COFFEE</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 14px;
      font-family: system-ui, -apple-system, sans-serif;
      background: #14110f;
      color: #f7efe8;
    }}
    .wrap {{
      max-width: 1180px;
      margin: 0 auto;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 14px;
      padding: 10px 14px;
      background: #211b17;
      border-radius: 12px;
      border: 1px solid #382e27;
    }}
    .brand {{
      font-size: 20px;
      font-weight: 800;
      letter-spacing: 0.6px;
      color: #f3d5b5;
    }}
    .pc-layout {{
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(240px, 1fr);
      gap: 14px;
      align-items: start;
    }}
    .panel {{
      background: #211b17;
      border: 1px solid #382e27;
      border-radius: 12px;
      padding: 14px;
    }}
    .menu-grid-pc {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }}
    .menu-card {{
      background: #2b231e;
      border: 1px solid #44382f;
      border-radius: 10px;
      padding: 12px;
      cursor: pointer;
    }}
    .menu-card:hover {{
      border-color: #f3d5b5;
    }}
    .menu-cat {{
      font-size: 11px;
      color: #c8b6a6;
    }}
    .menu-name {{
      font-size: 16px;
      font-weight: 700;
      margin: 4px 0;
    }}
    .menu-price {{
      color: #f3d5b5;
      font-weight: 700;
    }}
    .form-row-2 {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-bottom: 10px;
    }}
    select, input {{
      width: 100%;
      padding: 10px;
      border-radius: 8px;
      border: 1px solid #4c3f35;
      background: #171310;
      color: #ffffff;
      font-size: 15px;
    }}
    .cart-list {{
      margin: 10px 0;
      padding: 10px;
      background: #171310;
      border-radius: 8px;
      min-height: 70px;
    }}
    .cart-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 6px 0;
      border-bottom: 1px solid #2b231e;
      font-size: 14px;
    }}
    .qty-btn {{
      padding: 2px 8px;
      margin-left: 4px;
      border-radius: 6px;
      border: 1px solid #5a4b40;
      background: #2b231e;
      color: #fff;
      cursor: pointer;
    }}
    .submit-btn {{
      width: 100%;
      padding: 12px;
      border: none;
      border-radius: 10px;
      background: #c68b59;
      color: #14110f;
      font-size: 16px;
      font-weight: 800;
      cursor: pointer;
    }}
    .receipt-box {{
      margin-top: 12px;
      padding: 12px;
      border-radius: 10px;
      background: #2c2118;
      border: 1px solid #f3d5b5;
    }}
    .order-row {{
      padding: 8px 0;
      border-bottom: 1px solid #342b24;
      font-size: 13px;
    }}
    .muted {{
      color: #a99888;
      font-size: 13px;
    }}

    .floating-view-btn {{
      position: fixed;
      left: 14px;
      bottom: 84px;
      z-index: 9999;
      width: 52px;
      height: 52px;
      border-radius: 50%;
      background: #111111;
      color: #ffffff;
      border: 2px solid rgba(255, 255, 255, 0.22);
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.32);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 1px;
      cursor: pointer;
      padding: 0;
      user-select: none;
      -webkit-tap-highlight-color: transparent;
    }}
    .floating-view-btn:hover {{
      background: #232323;
      transform: translateY(-1px);
    }}
    .floating-view-btn:active {{
      transform: scale(0.96);
    }}
    .floating-view-badge {{
      font-size: 8.5px;
      font-weight: 700;
      letter-spacing: 0.4px;
      line-height: 1;
      color: #f3d5b5;
    }}

    body[data-view="landscape"] .pc-layout {{
      grid-template-columns: minmax(0, 1.35fr) minmax(240px, 1fr);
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
  <div class="wrap">
    <div class="topbar">
      <div class="brand">ROBO COFFEE</div>
      <div class="muted">สั่งอาหารและเครื่องดื่ม</div>
    </div>

    <div class="pc-layout">
      <div class="panel">
        <div class="menu-grid-pc">
          {menu_html}
        </div>
      </div>

      <div class="pc-right-col">
        <div class="panel">
          <form method="POST" action="/" onsubmit="return prepareSubmit()">
            <div class="form-row-2">
              <div>
                <select name="table_no" required>
                  {table_options}
                </select>
              </div>
              <div>
                <input type="tel" name="phone" placeholder="เบอร์โทรศัพท์" required>
              </div>
            </div>

            <div id="cartList" class="cart-list">
              <div class="muted">ยังไม่ได้เลือกเมนู</div>
            </div>

            <input type="hidden" name="items_json" id="itemsJsonInput">
            <input type="hidden" name="total" id="totalInput">
            <button type="submit" class="submit-btn">ยืนยันคำสั่งซื้อ</button>
          </form>

          {receipt_html}
        </div>

        <div class="panel" style="margin-top: 14px;">
          <div style="font-weight: 700; margin-bottom: 8px;">รายการสั่งซื้อล่าสุด</div>
          {orders_html}
        </div>
      </div>
    </div>
  </div>

  <button
    type="button"
    id="floatingViewBtn"
    class="floating-view-btn"
    aria-label="สลับแนวหน้าจอ"
    title="สลับแนวหน้าจอ (อัตโนมัติ / แนวนอน / แนวตั้ง)"
    onclick="cycleViewMode()"
  >
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <rect x="7" y="4" width="10" height="16" rx="2"></rect>
      <path d="M3 12a9 9 0 0 1 4-7.5"></path>
      <path d="M21 12a9 9 0 0 1-4 7.5"></path>
      <polyline points="5.5 3 7.5 4.7 5.5 6.5"></polyline>
      <polyline points="18.5 21 16.5 19.3 18.5 17.5"></polyline>
    </svg>
    <span id="floatingViewBadge" class="floating-view-badge">AUTO</span>
  </button>

  <script>
    const cart = {{}};

    function addItem(id, name, price) {{
      if (!cart[id]) cart[id] = {{ id, name, price, qty: 0 }};
      cart[id].qty += 1;
      renderCart();
    }}

    function changeQty(id, delta) {{
      if (!cart[id]) return;
      cart[id].qty += delta;
      if (cart[id].qty <= 0) delete cart[id];
      renderCart();
    }}

    function renderCart() {{
      const list = Object.values(cart);
      const box = document.getElementById("cartList");
      if (!list.length) {{
        box.innerHTML = '<div class="muted">ยังไม่ได้เลือกเมนู</div>';
        return;
      }}
      let total = 0;
      const html = list.map(item => {{
        const sub = item.price * item.qty;
        total += sub;
        return `
          <div class="cart-item">
            <div>${{item.name}} (${{sub}} THB)</div>
            <div>
              <button type="button" class="qty-btn" onclick="changeQty('${{item.id}}', -1)">-</button>
              <span style="margin: 0 6px;">${{item.qty}}</span>
              <button type="button" class="qty-btn" onclick="changeQty('${{item.id}}', 1)">+</button>
            </div>
          </div>
        `;
      }}).join("");
      box.innerHTML = html + `<div style="margin-top:8px;font-weight:700;color:#f3d5b5;">รวมทั้งหมด: ${{total}} THB</div>`;
    }}

    function prepareSubmit() {{
      const list = Object.values(cart);
      if (!list.length) {{
        alert("กรุณาเลือกเมนูก่อนสั่งซื้อ");
        return false;
      }}
      const total = list.reduce((sum, x) => sum + x.price * x.qty, 0);
      document.getElementById("itemsJsonInput").value = JSON.stringify(list);
      document.getElementById("totalInput").value = String(total);
      return true;
    }}

    (function () {{
      const MODES = ["auto", "landscape", "portrait"];
      const LABELS = {{
        auto: "AUTO",
        landscape: "LAND",
        portrait: "PORT"
      }};
      const TITLES = {{
        auto: "โหมดปัจจุบัน: อัตโนมัติ (กดเพื่อสลับเป็นแนวนอน)",
        landscape: "โหมดปัจจุบัน: แนวนอน (กดเพื่อสลับเป็นแนวตั้ง)",
        portrait: "โหมดปัจจุบัน: แนวตั้ง (กดเพื่อสลับเป็นอัตโนมัติ)"
      }};

      function applyViewMode(mode) {{
        const valid = MODES.includes(mode) ? mode : "auto";
        if (valid === "auto") {{
          document.body.removeAttribute("data-view");
          localStorage.removeItem("robo_view_mode");
        }} else {{
          document.body.setAttribute("data-view", valid);
          localStorage.setItem("robo_view_mode", valid);
        }}
        const badge = document.getElementById("floatingViewBadge");
        const btn = document.getElementById("floatingViewBtn");
        if (badge) badge.textContent = LABELS[valid];
        if (btn) btn.title = TITLES[valid];
      }}

      window.cycleViewMode = function () {{
        const current = document.body.getAttribute("data-view") || "auto";
        const next = MODES[(MODES.indexOf(current) + 1) % MODES.length];
        applyViewMode(next);
      }};

      const saved = localStorage.getItem("robo_view_mode");
      applyViewMode(saved && MODES.includes(saved) ? saved : "auto");
    }})();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_html(self, html: str, status: int = 200):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            body = b"OK"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self._send_html(render_page())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        form = parse_qs(raw)

        table_no = (form.get("table_no", ["1"])[0] or "1").strip()
        phone = (form.get("phone", [""])[0] or "").strip()
        items_raw = (form.get("items_json", ["[]"])[0] or "[]").strip()

        try:
            items = json.loads(items_raw)
            if not isinstance(items, list):
                items = []
        except Exception:
            items = []

        cleaned_items = []
        total = 0
        for item in items:
            name = str(item.get("name", "")).strip()
            price = int(item.get("price", 0))
            qty = int(item.get("qty", 0))
            if name and price > 0 and qty > 0:
                cleaned_items.append({"name": name, "price": price, "qty": qty})
                total += price * qty

        last_order = None
        if cleaned_items:
            last_order = create_order(table_no=table_no, phone=phone, items=cleaned_items, total=total)

        self._send_html(render_page(last_order=last_order))

    def log_message(self, format, *args):
        return


def main():
    init_db()
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
