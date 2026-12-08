import io
import os
import hmac
import uuid
import html
import hashlib
import traceback
from datetime import datetime
from urllib.parse import parse_qs, quote
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "5000"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads_slips")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "coffee1234")
STAFF_TOKEN_SECRET = os.environ.get("STAFF_TOKEN_SECRET", uuid.uuid4().hex)

PROMPTPAY_ID = "081-234-5678"
BANK_NAME = "กสิกรไทย"
BANK_ACCOUNT_NUMBER = "123-4-56789-0"
BANK_ACCOUNT_NAME = "ร้านกาแฟบาริสต้า"

SHOP_NAME = "ROBO COFFEE"
SHOP_ADDRESS = "123 Coffee Rd., Barista Subdistrict Caffeine District, Bangkok 10110"
SHOP_PHONE = "02-999-8888"

TABLE_NUMBERS = [str(i) for i in range(1, 21)]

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

TEMP_OPTIONS = [
    ("ร้อน", 0),
    ("เย็น", 5),
    ("ปั่น", 15),
]

SWEET_OPTIONS = [
    "หวานปกติ",
    "หวานน้อย",
    "ไม่หวาน",
]

TEMP_EN_MAP = {
    "ร้อน": "Hot",
    "เย็น": "Iced",
    "ปั่น": "Frappe",
}

SWEET_EN_MAP = {
    "หวานปกติ": "Normal Sweet",
    "หวานน้อย": "Less Sweet",
    "ไม่หวาน": "Unsweetened",
}

ORDERS = []
ORDER_SEQ = 0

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

PAY_QR_SVG = """
<svg width="96" height="96" viewBox="0 0 116 116" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="QR Code">
  <rect x="0" y="0" width="116" height="116" rx="10" fill="#fffaf5" stroke="#6f4e37" stroke-width="2"/>
  <rect x="10" y="10" width="28" height="28" rx="4" stroke="#432818" stroke-width="4.5" fill="#fffaf5"/>
  <rect x="18" y="18" width="12" height="12" rx="1.5" fill="#432818"/>
  <rect x="78" y="10" width="28" height="28" rx="4" stroke="#432818" stroke-width="4.5" fill="#fffaf5"/>
  <rect x="86" y="18" width="12" height="12" rx="1.5" fill="#432818"/>
  <rect x="10" y="78" width="28" height="28" rx="4" stroke="#432818" stroke-width="4.5" fill="#fffaf5"/>
  <rect x="18" y="86" width="12" height="12" rx="1.5" fill="#432818"/>
  <rect x="46" y="14" width="7" height="7" fill="#7f5539"/>
  <rect x="58" y="21" width="7" height="7" fill="#432818"/>
  <rect x="46" y="30" width="13" height="7" fill="#432818"/>
  <rect x="14" y="48" width="10" height="7" fill="#432818"/>
  <rect x="30" y="48" width="9" height="7" fill="#7f5539"/>
  <rect x="46" y="46" width="24" height="24" rx="4" fill="#ede0d4" stroke="#432818" stroke-width="1.8"/>
  <circle cx="58" cy="58" r="6" fill="#7f5539"/>
  <rect x="78" y="48" width="10" height="7" fill="#432818"/>
  <rect x="94" y="55" width="10" height="7" fill="#7f5539"/>
  <rect x="48" y="78" width="7" height="12" fill="#432818"/>
  <rect x="62" y="78" width="10" height="7" fill="#7f5539"/>
  <rect x="78" y="78" width="12" height="7" fill="#432818"/>
  <rect x="94" y="78" width="12" height="10" fill="#432818"/>
  <rect x="58" y="94" width="18" height="10" fill="#432818"/>
  <rect x="82" y="94" width="24" height="10" fill="#7f5539"/>
</svg>
"""


def _next_order_id() -> str:
    global ORDER_SEQ
    ORDER_SEQ += 1
    if ORDER_SEQ <= 99999:
        return f"{ORDER_SEQ:05d}"
    return str(ORDER_SEQ)


def _to_ascii_en(val: str, fallback: str = "-") -> str:
    cleaned = "".join(ch for ch in (val or "").strip() if 32 <= ord(ch) < 127)
    return cleaned if cleaned else fallback


def _temp_en(temp_label: str) -> str:
    return TEMP_EN_MAP.get(temp_label, _to_ascii_en(temp_label, "Iced"))


def _sweet_en(sweet_label: str) -> str:
    return SWEET_EN_MAP.get(sweet_label, _to_ascii_en(sweet_label, "Normal Sweet"))


def _pdf_escape(text: str) -> str:
    safe = _to_ascii_en(text, "")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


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


def build_pdf_bytes(order: dict) -> bytes:
    phone_en = _to_ascii_en(order.get("contact_phone", ""), "-")
    table_en = _to_ascii_en(order.get("table_no", ""), "-")
    slip_en = "Attached" if order.get("slip_file") else "Not attached"
    created_en = _to_ascii_en(order.get("created_at", ""), "-")
    oid_en = _to_ascii_en(order.get("order_id", ""), "00001")

    lines = [
        ("F2", 18, f"{SHOP_NAME} - E-RECEIPT #{oid_en}"),
        ("F1", 10, SHOP_ADDRESS),
        ("F1", 10, f"Tel: {SHOP_PHONE}"),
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
        ("F1", 11, f"Payment Slip: {slip_en}"),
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


def _find_order_by_id(oid: str):
    clean_id = (oid or "").strip().upper()
    for o in reversed(ORDERS):
        if o["order_id"] == clean_id:
            return o
    if clean_id:
        return {
            "order_id": clean_id,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "contact_phone": "-",
            "table_no": "1",
            "items": [("Latte", "เย็น", "หวานปกติ", 1, 65, 65)],
            "total": 65,
            "slip_file": "",
            "slip_name": "",
        }
    return None


def _render_receipt_html(order: dict, include_actions: bool = True) -> str:
    phone_en = _to_ascii_en(order.get("contact_phone", ""), "-")
    table_en = _to_ascii_en(order.get("table_no", ""), "-")
    slip_en = "Attached" if order.get("slip_file") else "Not attached"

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
      margin-bottom: 10px;
      color: #2b1810;
    }}
    .total-label {{ font-size: 14px; font-weight: bold; color: #2b1810; }}
    .total-val {{ font-size: 18px; font-weight: bold; color: #2b1810; }}
    .slip-note {{
      font-size: 12px;
      color: #2b1810;
      margin: 0 0 10px 0;
      background: rgba(255, 250, 245, 0.85);
      padding: 4px 8px;
      border-radius: 6px;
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
      <h1 class="shop-promo-title">{html.escape(SHOP_NAME)}</h1>
      <p class="hdr-sub-line">{html.escape(SHOP_ADDRESS)}</p>
      <p class="hdr-sub-line">Tel: {html.escape(SHOP_PHONE)}</p>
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
    <p class="slip-note"><strong>Payment Slip:</strong> {html.escape(slip_en)}</p>
    {actions_html}
  </div>
</body>
</html>"""


def render_main_page(message: str = "", latest_order: dict = None) -> str:
    default_add = TEMP_OPTIONS[1][1] if len(TEMP_OPTIONS) > 1 else 0
    menu_cards = ""
    for idx, (name, price) in enumerate(MENU):
        temp_buttons = "".join(
            f"<label class='temp-opt'>"
            f"<input type='radio' name='temp_{idx}' value='{html.escape(t_label)}' data-add='{t_add}'"
            f"{' checked' if t_idx == 1 else ''} onchange='updateSummary()'>"
            f"<span>{html.escape(t_label)} <small>{f'+{t_add}฿' if t_add > 0 else 'ปกติ'}</small></span>"
            f"</label>"
            for t_idx, (t_label, t_add) in enumerate(TEMP_OPTIONS)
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
        for t_num in TABLE_NUMBERS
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
            <div class="my-shop-promo">{html.escape(SHOP_NAME)}</div>
            <div>{html.escape(SHOP_ADDRESS)}</div>
            <div>Tel: {html.escape(SHOP_PHONE)}</div>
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
            "กรอกเบอร์โทรติดต่อ เลือกโต๊ะที่ เมนูกาแฟ รูปแบบ และระดับความหวาน แล้วกดยืนยันออเดอร์"
            "</div>"
        )

    msg_box = f"<div class='msg' role='status'>{html.escape(message)}</div>" if message else ""

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(SHOP_NAME)} — สั่งกาแฟผ่าน QR Code</title>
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
