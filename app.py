import os
import hmac
import uuid
import html
import hashlib
import traceback
from datetime import datetime
from urllib.parse import parse_qs
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "5000"))
UPLOAD_FOLDER = "uploads_slips"
RECEIPT_FOLDER = "receipts"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RECEIPT_FOLDER, exist_ok=True)

STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "coffee1234")
STAFF_TOKEN_SECRET = os.environ.get("STAFF_TOKEN_SECRET", uuid.uuid4().hex)

PROMPTPAY_ID = "081-234-5678"
BANK_NAME = "กสิกรไทย"
BANK_ACCOUNT_NUMBER = "123-4-56789-0"
BANK_ACCOUNT_NAME = "ร้านกาแฟบาริสต้า"

MENU = [
    ("Espresso", 45),
    ("Americano", 50),
    ("Latte", 60),
    ("Cappuccino", 60),
    ("Mocha", 65),
    ("Caramel Macchiato", 70),
    ("Flat White", 65),
    ("Dirty Coffee", 75),
]

ORDERS = []

BANNER_ROBOT_SVG = """
<svg viewBox="0 0 460 112" width="100%" height="106" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Robotic Coffee Bar Banner">
  <defs>
    <linearGradient id="bannerSky" x1="0" y1="0" x2="460" y2="112" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#dbeafe"/>
      <stop offset="55%" stop-color="#e0f2fe"/>
      <stop offset="100%" stop-color="#bfdbfe"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="460" height="112" rx="12" fill="url(#bannerSky)"/>
  <circle cx="52" cy="24" r="24" fill="#93c5fd" fill-opacity="0.45"/>
  <circle cx="408" cy="88" r="30" fill="#60a5fa" fill-opacity="0.35"/>
  <rect x="18" y="92" width="424" height="6" rx="3" fill="#1e3a8a" fill-opacity="0.18"/>
  <path d="M24 94 H436" stroke="#1e3a8a" stroke-width="2.5" stroke-linecap="round"/>

  <rect x="74" y="26" width="66" height="66" rx="10" fill="#ffffff" stroke="#1e3a8a" stroke-width="2.2"/>
  <rect x="81" y="33" width="52" height="12" rx="4" fill="#e0f2fe" stroke="#1d4ed8" stroke-width="1.4"/>
  <circle cx="92" cy="39" r="2.8" fill="#0284c7"/>
  <circle cx="105" cy="39" r="2.8" fill="#1d4ed8"/>
  <rect x="116" y="36.5" width="8" height="5" rx="1.2" fill="#93c5fd"/>
  <rect x="95" y="53" width="24" height="5" rx="2" fill="#1e3a8a"/>
  <path d="M107 58 V70" stroke="#0284c7" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M97 74 H117 L114.5 92 H99.5 Z" fill="#e0f2fe" stroke="#1e3a8a" stroke-width="1.8"/>

  <line x1="258" y1="8" x2="258" y2="18" stroke="#1e3a8a" stroke-width="2.5" stroke-linecap="round"/>
  <circle cx="258" cy="8" r="4.2" fill="#38bdf8" stroke="#1e3a8a" stroke-width="1.8"/>
  <rect x="227" y="18" width="62" height="35" rx="10" fill="#ffffff" stroke="#1e3a8a" stroke-width="2.5"/>
  <rect x="234" y="24" width="48" height="22" rx="6" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.3"/>
  <circle cx="247" cy="34" r="4" fill="#1d4ed8"/>
  <circle cx="269" cy="34" r="4" fill="#1d4ed8"/>
  <circle cx="248.2" cy="32.8" r="1.3" fill="#ffffff"/>
  <circle cx="270.2" cy="32.8" r="1.3" fill="#ffffff"/>
  <path d="M251 41 Q258 45.5 265 41" stroke="#1e3a8a" stroke-width="2" stroke-linecap="round" fill="none"/>

  <rect x="233" y="55" width="50" height="35" rx="8" fill="#ffffff" stroke="#1e3a8a" stroke-width="2.2"/>
  <rect x="244" y="62" width="28" height="10" rx="3.5" fill="#bae6fd" stroke="#1d4ed8" stroke-width="1.3"/>
  <path d="M283 62 L316 51" stroke="#1e3a8a" stroke-width="3.5" stroke-linecap="round"/>
  <circle cx="318" cy="50.5" r="4" fill="#38bdf8" stroke="#1e3a8a" stroke-width="1.8"/>
  <path d="M314 45 L331 45 L328.5 57 L316.5 57 Z" fill="#e0f2fe" stroke="#1e3a8a" stroke-width="1.8"/>
  <path d="M331 47.5 C335.5 47.5, 335.5 53.5, 331 53.5" stroke="#1e3a8a" stroke-width="1.8" fill="none"/>
  <path d="M313 51 C307 54.5, 307 62, 311 68" stroke="#0284c7" stroke-width="2" stroke-linecap="round" fill="none"/>
  <path d="M233 63 L214 71" stroke="#1e3a8a" stroke-width="3" stroke-linecap="round"/>

  <path d="M302 71 H322 L319.5 92 H304.5 Z" fill="#ffffff" stroke="#1e3a8a" stroke-width="2"/>
  <path d="M322 75 C326.5 75, 326.5 85, 322 85" stroke="#1e3a8a" stroke-width="1.8" fill="none"/>
  <path d="M308 65 C306.5 61, 309.5 59, 308 55" stroke="#2563eb" stroke-width="1.6" stroke-linecap="round" fill="none"/>
  <path d="M315 65 C313.5 61, 316.5 59, 315 55" stroke="#2563eb" stroke-width="1.6" stroke-linecap="round" fill="none"/>
</svg>
"""

PAY_QR_SVG = """
<svg width="96" height="96" viewBox="0 0 116 116" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="QR Code">
  <rect x="0" y="0" width="116" height="116" rx="10" fill="#ffffff" stroke="#1d4ed8" stroke-width="2"/>
  <rect x="10" y="10" width="28" height="28" rx="4" stroke="#1e3a8a" stroke-width="4.5" fill="#ffffff"/>
  <rect x="18" y="18" width="12" height="12" rx="1.5" fill="#1e3a8a"/>
  <rect x="78" y="10" width="28" height="28" rx="4" stroke="#1e3a8a" stroke-width="4.5" fill="#ffffff"/>
  <rect x="86" y="18" width="12" height="12" rx="1.5" fill="#1e3a8a"/>
  <rect x="10" y="78" width="28" height="28" rx="4" stroke="#1e3a8a" stroke-width="4.5" fill="#ffffff"/>
  <rect x="18" y="86" width="12" height="12" rx="1.5" fill="#1e3a8a"/>
  <rect x="46" y="14" width="7" height="7" fill="#0284c7"/>
  <rect x="58" y="21" width="7" height="7" fill="#1e3a8a"/>
  <rect x="46" y="30" width="13" height="7" fill="#1e3a8a"/>
  <rect x="14" y="48" width="10" height="7" fill="#1e3a8a"/>
  <rect x="30" y="48" width="9" height="7" fill="#0284c7"/>
  <rect x="46" y="46" width="24" height="24" rx="4" fill="#e0f2fe" stroke="#1e3a8a" stroke-width="1.8"/>
  <circle cx="58" cy="58" r="6" fill="#0284c7"/>
  <rect x="78" y="48" width="10" height="7" fill="#1e3a8a"/>
  <rect x="94" y="55" width="10" height="7" fill="#0284c7"/>
  <rect x="48" y="78" width="7" height="12" fill="#1e3a8a"/>
  <rect x="62" y="78" width="10" height="7" fill="#0284c7"/>
  <rect x="78" y="78" width="12" height="7" fill="#1e3a8a"/>
  <rect x="94" y="78" width="12" height="10" fill="#1e3a8a"/>
  <rect x="58" y="94" width="18" height="10" fill="#1e3a8a"/>
  <rect x="82" y="94" width="24" height="10" fill="#0284c7"/>
</svg>
"""


def _make_staff_cookie_value() -> str:
    sig = hashlib.sha256(f"{STAFF_TOKEN_SECRET}:{STAFF_PASSWORD}".encode("utf-8")).hexdigest()
    return f"staff_ok.{sig}"


def _is_staff_authenticated(cookie_header: str) -> bool:
    if not cookie_header:
        return False
    expected = _make_staff_cookie_value()
    for chunk in cookie_header.split(";"):
        part = chunk.strip()
        if part.startswith("robo_staff="):
            token = part[len("robo_staff="):].strip()
            if hmac.compare_digest(token, expected):
                return True
    return False


def _pdf_escape(text: str) -> str:
    ascii_safe = "".join(ch if 32 <= ord(ch) < 127 else "?" for ch in text)
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf_bytes(order: dict) -> bytes:
    lines = [
        "ROBO COFFEE - ELECTRONIC RECEIPT",
        f"Order ID: #{order['order_id']}",
        f"Date/Time: {order['created_at']}",
        f"Customer: {order['customer_name']} | Table: {order['table_no']}",
        f"Sweetness: {order['sweetness']}",
        "----------------------------------------",
    ]
    for name, qty, subtotal in order["items"]:
        lines.append(f"{name} x{qty} = {subtotal} THB")
    lines.extend([
        "----------------------------------------",
        f"Total: {order['total']} THB",
        f"Slip: {order['slip_name'] or 'None'}",
    ])

    stream_cmds = ["BT", "/F1 12 Tf", "40 760 Td", "18 TL"]
    for idx, line in enumerate(lines):
        if idx == 0:
            stream_cmds.append(f"({_pdf_escape(line)}) Tj")
        else:
            stream_cmds.append(f"T* ({_pdf_escape(line)}) Tj")
    stream_cmds.append("ET")
    stream_data = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("ascii") + stream_data + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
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


def build_receipt_files(order: dict):
    base_name = f"receipt_{order['order_id']}"
    html_file = f"{base_name}.html"
    txt_file = f"{base_name}.txt"
    pdf_file = f"{base_name}.pdf"

    items_html = ""
    items_txt = []
    for name, qty, subtotal in order["items"]:
        items_html += (
            f"<tr>"
            f"<td><span class='item-name'>{html.escape(name)}</span> <span class='item-qty'>x{qty}</span></td>"
            f"<td class='item-price'>{subtotal} บาท</td>"
            f"</tr>"
        )
        items_txt.append(f"- {name} x{qty} = {subtotal} บาท")

    receipt_html = f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ใบเสร็จ #{html.escape(order['order_id'])}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: sans-serif;
      max-width: 410px;
      margin: 18px auto;
      padding: 14px;
      background: linear-gradient(180deg, #e0f2fe 0%, #f0f9ff 100%);
      color: #000000;
    }}
    .receipt-sheet {{
      background: #ffffff;
      border: 2px solid #1e3a8a;
      border-radius: 16px;
      padding: 16px;
      box-shadow: 0 8px 24px rgba(30, 58, 138, 0.14);
    }}
    .hdr {{
      background: linear-gradient(135deg, #dbeafe 0%, #e0f2fe 100%);
      border: 1.5px solid #3b82f6;
      padding: 12px 14px;
      border-radius: 12px;
      margin-bottom: 12px;
    }}
    .hdr-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 6px;
    }}
    .brand-tag {{
      background: #1e3a8a;
      color: #ffffff;
      font-size: 11px;
      font-weight: bold;
      padding: 3px 8px;
      border-radius: 999px;
      letter-spacing: 0.4px;
    }}
    .order-pill {{
      background: #ffffff;
      border: 1px solid #93c5fd;
      color: #000000;
      font-size: 12px;
      font-weight: bold;
      padding: 3px 8px;
      border-radius: 999px;
    }}
    h2 {{
      margin: 0;
      font-size: 19px;
      color: #000000;
    }}
    .meta-box {{
      background: #f8fafc;
      border: 1px solid #bfdbfe;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 12px;
      font-size: 13px;
      color: #000000;
    }}
    .meta-box p {{
      margin: 4px 0;
      color: #000000;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 10px 0 12px 0;
    }}
    td {{
      padding: 8px 4px;
      border-bottom: 1px dashed #93c5fd;
      color: #000000;
      font-size: 13px;
    }}
    .item-name {{ font-weight: bold; color: #000000; }}
    .item-qty {{
      background: #e0f2fe;
      border: 1px solid #93c5fd;
      padding: 1px 6px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: bold;
      color: #000000;
    }}
    .item-price {{
      text-align: right;
      font-weight: bold;
      white-space: nowrap;
      color: #000000;
    }}
    .total-box {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: #eff6ff;
      border: 1.5px solid #1d4ed8;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 10px;
      color: #000000;
    }}
    .total-label {{ font-size: 14px; font-weight: bold; color: #000000; }}
    .total-val {{ font-size: 18px; font-weight: bold; color: #000000; }}
    .slip-note {{
      font-size: 12px;
      color: #000000;
      margin: 0 0 12px 0;
    }}
    .action-group {{
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 10px;
    }}
    .btn-print {{
      display: block;
      text-align: center;
      padding: 10px 14px;
      background: #1e3a8a;
      color: #ffffff;
      text-decoration: none;
      border-radius: 10px;
      font-weight: bold;
      font-size: 14px;
    }}
    .btn-save-pdf {{
      display: block;
      text-align: center;
      padding: 10px 14px;
      background: #0284c7;
      color: #ffffff;
      text-decoration: none;
      border-radius: 10px;
      font-weight: bold;
      font-size: 14px;
    }}
    @media print {{
      .action-group {{ display: none; }}
      body {{ background: #ffffff; margin: 0; padding: 0; max-width: 100%; }}
      .receipt-sheet {{ border: 1.5px solid #1e3a8a; box-shadow: none; }}
    }}
  </style>
</head>
<body>
  <div class="receipt-sheet">
    <div class="hdr">
      <div class="hdr-top">
        <span class="brand-tag">ROBO COFFEE</span>
        <span class="order-pill">#{html.escape(order['order_id'])}</span>
      </div>
      <h2>ใบเสร็จรับเงินอิเล็กทรอนิกส์</h2>
    </div>
    <div class="meta-box">
      <p><strong>วันที่/เวลา:</strong> {html.escape(order['created_at'])}</p>
      <p><strong>ลูกค้า:</strong> {html.escape(order['customer_name'])} | <strong>โต๊ะ:</strong> {html.escape(order['table_no'])}</p>
      <p><strong>ระดับความหวาน:</strong> {html.escape(order['sweetness'])}</p>
    </div>
    <table>{items_html}</table>
    <div class="total-box">
      <span class="total-label">ยอดชำระทั้งหมด</span>
      <span class="total-val">{order['total']} บาท</span>
    </div>
    <p class="slip-note"><strong>สลิปการโอน:</strong> {html.escape(order['slip_name'] or 'ไม่ได้แนบไฟล์')}</p>
    <div class="action-group">
      <a class="btn-print" href="javascript:window.print()">พิมพ์ใบเสร็จ</a>
      <a class="btn-save-pdf" href="/receipts/{html.escape(pdf_file)}" download="{html.escape(pdf_file)}">บันทึกเป็น PDF</a>
    </div>
  </div>
</body>
</html>"""

    receipt_txt = "\n".join([
        "=== ใบเสร็จรับเงินอิเล็กทรอนิกส์ ===",
        f"เลขที่ออเดอร์: #{order['order_id']}",
        f"วันที่/เวลา: {order['created_at']}",
        f"ลูกค้า: {order['customer_name']} | โต๊ะ: {order['table_no']}",
        f"ความหวาน: {order['sweetness']}",
        "รายการ:",
        *items_txt,
        f"ยอดรวม: {order['total']} บาท",
        f"ไฟล์สลิป: {order['slip_name'] or 'ไม่ได้แนบไฟล์'}",
    ])

    with open(os.path.join(RECEIPT_FOLDER, html_file), "w", encoding="utf-8") as f:
        f.write(receipt_html)

    with open(os.path.join(RECEIPT_FOLDER, txt_file), "w", encoding="utf-8") as f:
        f.write(receipt_txt)

    with open(os.path.join(RECEIPT_FOLDER, pdf_file), "wb") as f:
        f.write(build_pdf_bytes(order))

    return html_file, txt_file, pdf_file


def render_main_page(message: str = "", latest_order: dict = None) -> str:
    menu_cards = ""
    for idx, (name, price) in enumerate(MENU):
        menu_cards += f"""
        <div class="menu-card" id="card_{idx}">
          <div class="menu-top">
            <span class="menu-title">{html.escape(name)}</span>
            <span class="menu-price">{price}฿</span>
          </div>
          <div class="qty-bar">
            <button type="button" class="step-btn" onclick="stepQty('qty_{idx}', -1)" aria-label="ลดจำนวน">-</button>
            <input type="number" id="qty_{idx}" name="qty_{idx}" min="0" value="0" inputmode="numeric" onchange="cleanQty(this)">
            <button type="button" class="step-btn" onclick="stepQty('qty_{idx}', 1)" aria-label="เพิ่มจำนวน">+</button>
          </div>
        </div>
        """

    if latest_order:
        rows_html = ""
        for item_name, item_qty, item_sub in latest_order["items"]:
            rows_html += (
                f"<tr>"
                f"<td><strong>{html.escape(item_name)}</strong> x{item_qty}</td>"
                f"<td style='text-align:right;'><strong>{item_sub} บาท</strong></td>"
                f"</tr>"
            )
        customer_receipt_html = f"""
        <div class="my-receipt-card">
          <div class="my-receipt-hdr">
            <span class="my-badge">ใบเสร็จของออเดอร์คุณ</span>
            <span class="order-code">#{html.escape(latest_order['order_id'])}</span>
          </div>
          <div class="my-receipt-meta">
            <strong>ลูกค้า:</strong> {html.escape(latest_order['customer_name'])} | <strong>โต๊ะ:</strong> {html.escape(latest_order['table_no'])}<br>
            <strong>ความหวาน:</strong> {html.escape(latest_order['sweetness'])} • {html.escape(latest_order['created_at'])}
          </div>
          <table class="mini-table">{rows_html}</table>
          <div class="my-receipt-total">
            <span>ยอดรวม</span>
            <span>{latest_order['total']} บาท</span>
          </div>
          <div class="order-links" style="margin-top:8px;">
            <a href="/receipts/{html.escape(latest_order['receipt_html'])}" target="_blank">เปิดใบเสร็จเต็ม</a>
            <a href="/receipts/{html.escape(latest_order['receipt_pdf'])}" download="{html.escape(latest_order['receipt_pdf'])}">บันทึกเป็น PDF</a>
            <a href="/receipts/{html.escape(latest_order['receipt_txt'])}" download>.txt</a>
          </div>
        </div>
        """
    else:
        customer_receipt_html = (
            "<div class='empty-orders'>"
            "ระบบแสดงเฉพาะใบเสร็จของออเดอร์ที่คุณสั่งเองเท่านั้นครับ<br>"
            "เลือกเมนูและกดยืนยันออเดอร์เพื่อรับใบเสร็จของคุณได้เลย"
            "</div>"
        )

    msg_box = f"<div class='msg'>{html.escape(message)}</div>" if message else ""

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROBO COFFEE — สั่งกาแฟผ่าน QR Code</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: sans-serif;
      width: 100%;
      max-width: 1040px;
      margin: 0 auto;
      padding: 10px 12px 26px 12px;
      background: linear-gradient(160deg, #dbeafe 0%, #e0f2fe 52%, #eff6ff 100%);
      color: #000000;
      min-height: 100vh;
    }}
    .card {{
      background: #ffffff;
      padding: 12px 14px;
      border-radius: 16px;
      margin-bottom: 12px;
      border: 2px solid #1e3a8a;
      box-shadow: 0 6px 20px rgba(30, 58, 138, 0.12);
    }}
    .top-bar {{
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 10px;
      background: linear-gradient(135deg, #eff6ff 0%, #e0f2fe 100%);
      border: 1.5px solid #93c5fd;
      border-radius: 14px;
      padding: 8px;
    }}
    .banner-box {{
      flex: 1;
      min-width: 0;
      border: 1.5px solid #1d4ed8;
      border-radius: 11px;
      overflow: hidden;
      background: #dbeafe;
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
      background: #1e3a8a;
      color: #ffffff;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: bold;
      letter-spacing: 0.3px;
    }}
    .brand-title {{
      margin: 0;
      font-size: 17px;
      font-weight: bold;
      color: #000000;
      line-height: 1.15;
    }}
    .brand-sub {{
      margin: 0;
      font-size: 11px;
      color: #000000;
      line-height: 1.25;
    }}
    .staff-link-pill {{
      display: inline-block;
      align-self: flex-start;
      background: #ffffff;
      border: 1px solid #1d4ed8;
      color: #1e3a8a;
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
      background: #f0f9ff;
      border: 1.5px solid #93c5fd;
      border-radius: 12px;
      padding: 10px;
      margin-bottom: 10px;
    }}
    label {{
      font-size: 12px;
      font-weight: bold;
      color: #000000;
      display: block;
    }}
    input[type="text"], input[type="file"] {{
      width: 100%;
      padding: 7px 9px;
      margin-top: 4px;
      border: 1.5px solid #1d4ed8;
      border-radius: 8px;
      background: #ffffff;
      color: #000000;
      font-size: 13px;
    }}
    input[type="text"]:focus {{
      outline: none;
      border-color: #1e3a8a;
      box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.16);
    }}
    .section-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin: 8px 0 6px 0;
    }}
    .section-title {{
      font-size: 13px;
      font-weight: bold;
      color: #000000;
      margin: 0;
    }}
    .live-total-pill {{
      background: #dbeafe;
      border: 1.5px solid #1d4ed8;
      color: #000000;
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
      background: #f8fafc;
      border: 1.5px solid #93c5fd;
      border-radius: 11px;
      padding: 8px 9px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 7px;
      transition: transform 0.12s ease, border-color 0.12s ease, background 0.12s ease;
    }}
    .menu-card.selected {{
      background: #eff6ff;
      border-color: #1e3a8a;
      box-shadow: 0 3px 10px rgba(29, 78, 216, 0.14);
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
      color: #000000;
      line-height: 1.25;
    }}
    .menu-price {{
      font-size: 12px;
      font-weight: bold;
      color: #000000;
      background: #e0f2fe;
      border: 1px solid #93c5fd;
      padding: 2px 6px;
      border-radius: 999px;
      white-space: nowrap;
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
      background: #1d4ed8;
      color: #ffffff;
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
    .step-btn:active {{
      background: #1e3a8a;
      transform: scale(0.96);
    }}
    input[type="number"] {{
      width: 100%;
      min-width: 0;
      height: 28px;
      padding: 0 3px;
      text-align: center;
      border: 1.5px solid #1d4ed8;
      border-radius: 7px;
      background: #ffffff;
      color: #000000;
      font-weight: bold;
      font-size: 13px;
    }}
    .sweet-pills {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 7px;
      margin: 10px 0;
    }}
    .sweet-opt {{ position: relative; }}
    .sweet-opt input {{ position: absolute; opacity: 0; pointer-events: none; }}
    .sweet-opt span {{
      display: block;
      text-align: center;
      padding: 7px 6px;
      font-size: 12px;
      font-weight: bold;
      border: 1.5px solid #1d4ed8;
      border-radius: 9px;
      background: #f8fafc;
      color: #000000;
      cursor: pointer;
    }}
    .sweet-opt input:checked + span {{
      background: #1e3a8a;
      color: #ffffff;
      border-color: #1e3a8a;
    }}
    .pay-box {{
      background: #f0f9ff;
      padding: 10px 12px;
      border-radius: 12px;
      font-size: 12px;
      border: 1.5px solid #1d4ed8;
      color: #000000;
    }}
    .pay-title {{
      font-size: 13px;
      font-weight: bold;
      color: #000000;
    }}
    .pay-flex {{
      display: flex;
      gap: 10px;
      align-items: center;
      margin-top: 8px;
    }}
    .qr-frame {{
      background: #ffffff;
      padding: 5px;
      border-radius: 10px;
      border: 1px solid #93c5fd;
      flex-shrink: 0;
    }}
    .pay-list {{
      flex: 1;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .pay-item {{
      background: #ffffff;
      border: 1px solid #93c5fd;
      border-radius: 9px;
      padding: 7px 9px;
      color: #000000;
    }}
    .pay-meta {{
      font-size: 11px;
      color: #000000;
      line-height: 1.25;
    }}
    .copy-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      margin-top: 4px;
    }}
    .copy-val {{
      font-size: 12.5px;
      font-weight: bold;
      color: #000000;
      word-break: break-all;
    }}
    .copy-btn {{
      padding: 4px 10px;
      background: #0284c7;
      color: #ffffff;
      border: none;
      border-radius: 6px;
      font-size: 11px;
      font-weight: bold;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .copy-btn:active {{ background: #1e3a8a; }}
    .slip-row {{ margin-top: 8px; }}
    button.submit-btn {{
      width: 100%;
      padding: 11px 14px;
      background: linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 100%);
      color: #ffffff;
      border: none;
      border-radius: 11px;
      font-size: 14px;
      font-weight: bold;
      margin-top: 10px;
      cursor: pointer;
      box-shadow: 0 4px 12px rgba(29, 78, 216, 0.25);
    }}
    button.submit-btn:active {{
      background: #0284c7;
      transform: translateY(1px);
    }}
    .my-receipt-card {{
      border: 1.5px solid #1d4ed8;
      background: #f8fafc;
      border-radius: 12px;
      padding: 10px 12px;
      font-size: 12px;
      color: #000000;
    }}
    .my-receipt-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;
    }}
    .my-badge {{
      background: #1e3a8a;
      color: #ffffff;
      font-size: 11px;
      font-weight: bold;
      padding: 2px 8px;
      border-radius: 999px;
    }}
    .order-code {{ font-weight: bold; color: #000000; }}
    .my-receipt-meta {{
      font-size: 11.5px;
      color: #000000;
      line-height: 1.35;
      margin-bottom: 6px;
    }}
    .mini-table {{
      width: 100%;
      border-collapse: collapse;
      margin: 6px 0;
      font-size: 12px;
    }}
    .mini-table td {{
      padding: 4px 0;
      border-bottom: 1px dashed #93c5fd;
      color: #000000;
    }}
    .my-receipt-total {{
      display: flex;
      justify-content: space-between;
      font-weight: bold;
      font-size: 13px;
      background: #eff6ff;
      border: 1px solid #93c5fd;
      padding: 6px 8px;
      border-radius: 8px;
      color: #000000;
    }}
    .order-links {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .order-links a {{
      background: #ffffff;
      border: 1px solid #93c5fd;
      color: #1e3a8a;
      font-weight: bold;
      text-decoration: none;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 11px;
    }}
    .empty-orders {{
      background: #f0f9ff;
      border: 1px dashed #93c5fd;
      border-radius: 10px;
      padding: 12px;
      font-size: 12px;
      color: #000000;
      text-align: center;
      line-height: 1.45;
    }}
    .msg {{
      background: #dbeafe;
      color: #000000;
      border: 1.5px solid #1e3a8a;
      padding: 8px 11px;
      border-radius: 10px;
      margin-bottom: 10px;
      font-weight: bold;
      font-size: 12px;
    }}

    @media (min-width: 600px) {{
      body {{ padding: 14px 18px 28px 18px; }}
      .menu-grid {{ grid-template-columns: repeat(4, 1fr); gap: 9px; }}
      .pay-list {{ flex-direction: row; gap: 8px; }}
      .pay-item {{ flex: 1; }}
    }}

    @media (min-width: 900px) {{
      .layout-desktop {{
        display: grid;
        grid-template-columns: 1.5fr 1fr;
        gap: 14px;
        align-items: start;
      }}
      .layout-desktop .card {{ margin-bottom: 0; }}
    }}
  </style>
</head>
<body>
  <div class="layout-desktop">
    <div class="card">
      <div class="top-bar">
        <div class="banner-box">
          {BANNER_ROBOT_SVG}
        </div>
        <div class="brand-side">
          <div class="table-badge">QR ORDER</div>
          <h1 class="brand-title">ROBO COFFEE</h1>
          <p class="brand-sub">สั่งกาแฟและรับใบเสร็จ</p>
          <a class="staff-link-pill" href="/staff">พนักงาน / ผู้ดูแล</a>
        </div>
      </div>

      {msg_box}

      <form method="POST" action="/order" enctype="multipart/form-data">
        <div class="info-grid">
          <div>
            <label>ชื่อลูกค้า</label>
            <input type="text" name="customer_name" required placeholder="เช่น คุณต้น">
          </div>
          <div>
            <label>โต๊ะ / จุดรับ</label>
            <input type="text" name="table_no" required placeholder="เช่น โต๊ะ 1">
          </div>
        </div>

        <div class="section-row">
          <span class="section-title">เลือกเมนูกาแฟ</span>
          <span class="live-total-pill" id="live_total">รวม 0 บาท</span>
        </div>
        <div class="menu-grid">
          {menu_cards}
        </div>

        <div class="sweet-pills">
          <label class="sweet-opt">
            <input type="radio" name="sweetness" value="หวานปกติ" checked>
            <span>หวานปกติ</span>
          </label>
          <label class="sweet-opt">
            <input type="radio" name="sweetness" value="หวานน้อย">
            <span>หวานน้อย</span>
          </label>
          <label class="sweet-opt">
            <input type="radio" name="sweetness" value="ไม่หวาน">
            <span>ไม่หวาน</span>
          </label>
        </div>

        <div class="pay-box">
          <div class="pay-title">ชำระเงิน (สแกน QR หรือคัดลอกเฉพาะเลข)</div>
          <div class="pay-flex">
            <div class="qr-frame">{PAY_QR_SVG}</div>
            <div class="pay-list">
              <div class="pay-item">
                <div class="pay-meta">พร้อมเพย์</div>
                <div class="copy-row">
                  <span class="copy-val" id="pp_num">{html.escape(PROMPTPAY_ID)}</span>
                  <button type="button" class="copy-btn" onclick="copyText('pp_num', this)">คัดลอก</button>
                </div>
              </div>
              <div class="pay-item">
                <div class="pay-meta">{html.escape(BANK_NAME)} • {html.escape(BANK_ACCOUNT_NAME)}</div>
                <div class="copy-row">
                  <span class="copy-val" id="bank_acc">{html.escape(BANK_ACCOUNT_NUMBER)}</span>
                  <button type="button" class="copy-btn" onclick="copyText('bank_acc', this)">คัดลอก</button>
                </div>
              </div>
            </div>
          </div>
          <div class="slip-row">
            <label>แนบสลิปการโอนเงิน</label>
            <input type="file" name="slip" accept="image/*">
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
    var MENU_PRICES = {[price for _, price in MENU]};

    function updateSummary() {{
      var sum = 0;
      for (var i = 0; i < MENU_PRICES.length; i++) {{
        var inp = document.getElementById("qty_" + i);
        var card = document.getElementById("card_" + i);
        if (!inp) continue;
        var q = parseInt(inp.value, 10);
        if (isNaN(q) || q < 0) q = 0;
        sum += q * MENU_PRICES[i];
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
      if (isNaN(val) || val < 0) {{
        input.value = 0;
      }} else {{
        input.value = val;
      }}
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
      var text = document.getElementById(elId).innerText.trim();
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


def render_staff_page(authenticated: bool, error_msg: str = "") -> str:
    if not authenticated:
        err_box = f"<div class='msg'>{html.escape(error_msg)}</div>" if error_msg else ""
        return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROBO COFFEE — เข้าสู่ระบบพนักงาน / ผู้ดูแล</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: sans-serif;
      max-width: 420px;
      margin: 36px auto;
      padding: 14px;
      background: linear-gradient(160deg, #dbeafe 0%, #e0f2fe 100%);
      color: #000000;
    }}
    .card {{
      background: #ffffff;
      border: 2px solid #1e3a8a;
      border-radius: 16px;
      padding: 16px;
      box-shadow: 0 8px 24px rgba(30, 58, 138, 0.14);
    }}
    h2 {{ margin: 0 0 6px 0; font-size: 18px; color: #000000; }}
    p {{ margin: 0 0 12px 0; font-size: 12.5px; color: #000000; }}
    label {{ font-size: 12px; font-weight: bold; color: #000000; display: block; }}
    input[type="password"] {{
      width: 100%;
      padding: 8px 10px;
      margin-top: 5px;
      border: 1.5px solid #1d4ed8;
      border-radius: 8px;
      font-size: 13px;
      color: #000000;
    }}
    button {{
      width: 100%;
      margin-top: 12px;
      padding: 10px 12px;
      background: #1e3a8a;
      color: #ffffff;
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
      color: #1d4ed8;
      text-decoration: none;
    }}
    .msg {{
      background: #dbeafe;
      border: 1.5px solid #1e3a8a;
      color: #000000;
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
    <p>สำหรับดูใบเสร็จและรายการสั่งซื้อของลูกค้าทั้งหมด</p>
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

    orders_cards = ""
    if ORDERS:
        for o in reversed(ORDERS):
            items_summary = ", ".join(f"{n} x{q}" for n, q, _ in o["items"])
            slip_link = (
                f"<a href='/slips/{html.escape(o['slip_file'])}' target='_blank'>ดูสลิป</a>"
                if o["slip_file"]
                else "<span>ไม่มีสลิป</span>"
            )
            orders_cards += f"""
            <div class="staff-order-card">
              <div class="staff-order-top">
                <strong>#{html.escape(o['order_id'])} • {html.escape(o['customer_name'])} ({html.escape(o['table_no'])})</strong>
                <span class="sum-pill">{o['total']} บาท</span>
              </div>
              <div class="staff-order-sub">
                ความหวาน: {html.escape(o['sweetness'])} | เวลา: {html.escape(o['created_at'])}
              </div>
              <div class="staff-order-items">รายการ: {html.escape(items_summary)}</div>
              <div class="staff-order-actions">
                <a href="/receipts/{html.escape(o['receipt_html'])}" target="_blank">ดูใบเสร็จ</a>
                <a href="/receipts/{html.escape(o['receipt_pdf'])}" download="{html.escape(o['receipt_pdf'])}">โหลด PDF</a>
                <a href="/receipts/{html.escape(o['receipt_txt'])}" download>.txt</a>
                {slip_link}
              </div>
            </div>
            """
    else:
        orders_cards = "<div class='empty-box'>ยังไม่มีออเดอร์ของลูกค้าในระบบครับ</div>"

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROBO COFFEE — ใบเสร็จลูกค้าทั้งหมด (พนักงาน/ผู้ดูแล)</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: sans-serif;
      max-width: 820px;
      margin: 0 auto;
      padding: 14px;
      background: linear-gradient(160deg, #dbeafe 0%, #e0f2fe 100%);
      color: #000000;
    }}
    .card {{
      background: #ffffff;
      border: 2px solid #1e3a8a;
      border-radius: 16px;
      padding: 14px 16px;
      box-shadow: 0 6px 20px rgba(30, 58, 138, 0.12);
    }}
    .top-hdr {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1.5px solid #bfdbfe;
    }}
    h2 {{ margin: 0; font-size: 18px; color: #000000; }}
    .nav-links {{ display: flex; gap: 8px; }}
    .nav-btn {{
      background: #1e3a8a;
      color: #ffffff;
      text-decoration: none;
      padding: 5px 10px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
    }}
    .nav-btn.sec {{
      background: #eff6ff;
      color: #1e3a8a;
      border: 1px solid #1d4ed8;
    }}
    .staff-order-card {{
      background: #f8fafc;
      border: 1.5px solid #93c5fd;
      border-radius: 12px;
      padding: 10px 12px;
      margin-bottom: 10px;
      font-size: 12.5px;
      color: #000000;
    }}
    .staff-order-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }}
    .sum-pill {{
      background: #dbeafe;
      border: 1px solid #1d4ed8;
      padding: 2px 8px;
      border-radius: 999px;
      font-weight: bold;
      color: #000000;
    }}
    .staff-order-sub {{ font-size: 11.5px; color: #000000; margin-top: 3px; }}
    .staff-order-items {{ font-size: 12px; color: #000000; margin-top: 5px; font-weight: bold; }}
    .staff-order-actions {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    .staff-order-actions a {{
      background: #ffffff;
      border: 1px solid #1d4ed8;
      color: #1e3a8a;
      text-decoration: none;
      padding: 3px 9px;
      border-radius: 6px;
      font-size: 11.5px;
      font-weight: bold;
    }}
    .empty-box {{
      background: #f0f9ff;
      border: 1px dashed #93c5fd;
      border-radius: 10px;
      padding: 14px;
      text-align: center;
      font-size: 12.5px;
      color: #000000;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>ใบเสร็จลูกค้าทั้งหมด ({len(ORDERS)} ออเดอร์)</h2>
      <div class="nav-links">
        <a class="nav-btn sec" href="/">หน้าสั่งกาแฟ</a>
        <a class="nav-btn" href="/staff/logout">ออกจากระบบ</a>
      </div>
    </div>
    {orders_cards}
  </div>
</body>
</html>"""


def parse_multipart(body: bytes, content_type: str):
    fields = {}
    files = {}

    if "boundary=" not in content_type:
        return fields, files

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
        filename = None
        for line in raw_headers.split("\r\n"):
            if line.lower().startswith("content-disposition:"):
                for token in line.split(";"):
                    token = token.strip()
                    if token.startswith("name="):
                        name = token[5:].strip('"')
                    elif token.startswith("filename="):
                        filename = token[9:].strip('"')

        if name:
            if filename:
                files[name] = (filename, content)
            else:
                fields[name] = content.decode("utf-8", errors="ignore")

    return fields, files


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

    def _redirect(self, location: str, extra_headers: dict = None):
        self.send_response(302)
        self.send_header("Location", location)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        raw_path = self.path
        path = raw_path.split("?")[0]
        cookie_hdr = self.headers.get("Cookie", "")
        is_staff = _is_staff_authenticated(cookie_hdr)

        if path == "/":
            latest_order = None
            if "?" in raw_path:
                qs = parse_qs(raw_path.split("?", 1)[1])
                oid = qs.get("order", [""])[0].strip().upper()
                if oid:
                    for o in reversed(ORDERS):
                        if o["order_id"] == oid:
                            latest_order = o
                            break
            self._send_html(render_main_page(latest_order=latest_order), 200)
            return

        if path == "/staff":
            self._send_html(render_staff_page(authenticated=is_staff), 200)
            return

        if path == "/staff/logout":
            self._redirect("/staff", {"Set-Cookie": "robo_staff=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"})
            return

        if path.startswith("/receipts/"):
            fname = os.path.basename(path[len("/receipts/"):])
            fpath = os.path.join(RECEIPT_FOLDER, fname)
            if os.path.isfile(fpath):
                if fname.endswith(".html"):
                    ctype = "text/html; charset=utf-8"
                    disposition = None
                elif fname.endswith(".pdf"):
                    ctype = "application/pdf"
                    disposition = f'attachment; filename="{fname}"'
                else:
                    ctype = "text/plain; charset=utf-8"
                    disposition = f'attachment; filename="{fname}"'

                with open(fpath, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                if disposition:
                    self.send_header("Content-Disposition", disposition)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        if path.startswith("/slips/"):
            if not is_staff:
                self._send_html("ต้องเข้าสู่ระบบพนักงานก่อนจึงจะดูสลิปได้ครับ", 403)
                return
            fname = os.path.basename(path[len("/slips/"):])
            fpath = os.path.join(UPLOAD_FOLDER, fname)
            if os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "")

        if path == "/staff/login":
            if "multipart/form-data" in content_type:
                fields, _ = parse_multipart(body, content_type)
                password = fields.get("password", "")
            else:
                parsed = parse_qs(body.decode("utf-8", errors="ignore"))
                password = parsed.get("password", [""])[0]

            if hmac.compare_digest(password, STAFF_PASSWORD):
                cookie_val = f"robo_staff={_make_staff_cookie_value()}; Path=/; HttpOnly; SameSite=Lax"
                self._redirect("/staff", {"Set-Cookie": cookie_val})
            else:
                self._send_html(render_staff_page(authenticated=False, error_msg="รหัสผ่านไม่ถูกต้องครับ"), 401)
            return

        if path != "/order":
            self.send_response(404)
            self.end_headers()
            return

        try:
            fields, files = parse_multipart(body, content_type)

            customer_name = fields.get("customer_name", "").strip()
            table_no = fields.get("table_no", "").strip()
            sweetness = fields.get("sweetness", "หวานปกติ").strip()

            selected_items = []
            total = 0
            for idx, (name, price) in enumerate(MENU):
                qty_str = fields.get(f"qty_{idx}", "0").strip()
                qty = int(qty_str) if qty_str.isdigit() else 0
                if qty > 0:
                    subtotal = price * qty
                    total += subtotal
                    selected_items.append((name, qty, subtotal))

            if not selected_items or total <= 0:
                self._send_html(render_main_page("กรุณาเลือกเมนูกาแฟอย่างน้อย 1 แก้วครับ"), 400)
                return

            slip_file = ""
            slip_name = ""
            if "slip" in files:
                orig_name, file_bytes = files["slip"]
                if orig_name and file_bytes:
                    slip_name = orig_name
                    ext = os.path.splitext(orig_name)[1].lower() or ".jpg"
                    slip_file = f"slip_{uuid.uuid4().hex[:8]}{ext}"
                    with open(os.path.join(UPLOAD_FOLDER, slip_file), "wb") as f:
                        f.write(file_bytes)

            order_id = uuid.uuid4().hex[:6].upper()
            order = {
                "order_id": order_id,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "customer_name": customer_name,
                "table_no": table_no,
                "sweetness": sweetness,
                "items": selected_items,
                "total": total,
                "slip_file": slip_file,
                "slip_name": slip_name,
                "receipt_html": "",
                "receipt_txt": "",
                "receipt_pdf": "",
            }
            r_html, r_txt, r_pdf = build_receipt_files(order)
            order["receipt_html"] = r_html
            order["receipt_txt"] = r_txt
            order["receipt_pdf"] = r_pdf
            ORDERS.append(order)

            self._send_html(
                render_main_page(
                    f"สร้างออเดอร์ #{order_id} และใบเสร็จเรียบร้อยแล้วครับ",
                    latest_order=order,
                ),
                200,
            )
        except Exception as exc:
            traceback.print_exc()
            self._send_html(render_main_page(f"เกิดข้อผิดพลาดระหว่างสั่งซื้อ: {exc}"), 500)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), CoffeeHandler)
    print(f"เปิดเว็บสำเร็จ! เข้าลิงก์นี้ในเบราว์เซอร์: http://127.0.0.1:{PORT}")
    print("กดปุ่ม Stop ในแอปเมื่อต้องการหยุดเซิร์ฟเวอร์")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
