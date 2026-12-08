def build_pdf_bytes(order: dict) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    width = 1000
    font_brand = ImageFont.load_default()
    font_body = ImageFont.load_default()

    shop_addr_en = _to_ascii_safe(
        "123 Coffee Rd., Barista Subdistrict, Caffeine District, Bangkok 10110"
    )
    phone_en = _to_ascii_safe(order.get("contact_phone", "")) or "-"
    table_en = _to_ascii_safe(order.get("table_no", "")) or "-"
    slip_en = "Attached" if order.get("slip_file") else "Not attached"

    item_lines = []
    for name, temp_label, sweet_label, qty, unit_price, subtotal in order["items"]:
        t_en = TEMP_EN_MAP.get(temp_label, _to_ascii_safe(temp_label))
        s_en = SWEET_EN_MAP.get(sweet_label, _to_ascii_safe(sweet_label))
        n_en = _to_ascii_safe(name)
        item_lines.append(
            f"{n_en} [{t_en}, {s_en}] x{qty} @{unit_price} THB = {subtotal} THB"
        )

    meta_lines = [
        f"Date/Time: {_to_ascii_safe(order['created_at'])}",
        f"Customer Tel: {phone_en}",
        f"Table: {table_en}",
    ]
    footer_lines = [
        f"Total Amount: {order['total']} THB",
        f"Payment Slip: {slip_en}",
    ]

    height = max(620, 320 + (len(item_lines) * 28))
    img_rgb = Image.new("RGB", (width, height), "#f5ebe0")
    draw = ImageDraw.Draw(img_rgb)

    # Outer receipt card
    draw.rounded_rectangle([24, 24, width - 24, height - 24], radius=18, fill="#fffaf5", outline="#432818", width=4)

    # Header banner box
    draw.rounded_rectangle([46, 44, width - 46, 174], radius=14, fill="#f3e5d8", outline="#7f5539", width=2)
    draw.rounded_rectangle([64, 58, 198, 84], radius=12, fill="#432818")
    draw.text((76, 65), "E-RECEIPT", fill="#fffaf5", font=font_body)
    draw.rounded_rectangle([width - 210, 58, width - 64, 84], radius=12, fill="#fffaf5", outline="#6f4e37", width=2)
    draw.text((width - 196, 65), f"#{_to_ascii_safe(order['order_id'])}", fill="#2b1810", font=font_body)

    draw.text((64, 94), _to_ascii_safe(SHOP_NAME), fill="#2b1810", font=font_brand)
    draw.text((64, 130), shop_addr_en, fill="#432818", font=font_body)
    draw.text((64, 152), f"Tel: {_to_ascii_safe(SHOP_PHONE)}", fill="#6f4e37", font=font_body)

    # Customer & order metadata box
    meta_top = 192
    meta_bottom = meta_top + 16 + len(meta_lines) * 26
    draw.rounded_rectangle([46, meta_top, width - 46, meta_bottom], radius=12, fill="#f7efe6", outline="#b08968", width=2)
    my = meta_top + 10
    for mline in meta_lines:
        draw.text((64, my), mline, fill="#2b1810", font=font_body)
        my += 26

    # Items box
    items_top = meta_bottom + 16
    items_bottom = items_top + 20 + max(1, len(item_lines)) * 28
    draw.rounded_rectangle([46, items_top, width - 46, items_bottom], radius=12, fill="#fdf8f2", outline="#ddb892", width=2)
    iy = items_top + 12
    for iline in item_lines:
        draw.text((64, iy), iline, fill="#2b1810", font=font_body)
        iy += 28

    # Total highlight box
    total_top = items_bottom + 16
    total_bottom = total_top + 48
    draw.rounded_rectangle([46, total_top, width - 46, total_bottom], radius=12, fill="#e6ccb2", outline="#432818", width=3)
    draw.text((64, total_top + 14), footer_lines[0], fill="#2b1810", font=font_brand)

    # Payment slip note
    draw.text((54, total_bottom + 14), footer_lines[1], fill="#432818", font=font_body)

    jpeg_buf = io.BytesIO()
    img_rgb.save(jpeg_buf, format="JPEG", quality=95)
    jpeg_bytes = jpeg_buf.getvalue()

    img_w, img_h = img_rgb.size
    page_w = 595.0
    page_h = round(img_h * (page_w / float(img_w)), 2)
    content_stream = f"q {page_w:.2f} 0 0 {page_h:.2f} 0 0 cm /Im1 Do Q\n".encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w:.2f} {page_h:.2f}] "
            f"/Contents 4 0 R /Resources << /XObject << /Im1 5 0 R >> >> >>\nendobj\n"
        ).encode("ascii"),
        (
            f"4 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("ascii")
            + content_stream
            + b"\nendstream\nendobj\n"
        ),
        (
            f"5 0 obj\n<< /Type /XObject /Subtype /Image /Width {img_w} /Height {img_h} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpeg_bytes)} >>\nstream\n".encode("ascii")
            + jpeg_bytes
            + b"\nendstream\nendobj\n"
        ),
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
    import io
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
SHOP_ADDRESS = "123 ถนนกาแฟ แขวงบาริสต้า เขตคาเฟอีน กรุงเทพมหานคร 10110"
SHOP_PHONE = "02-999-8888"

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


def _to_ascii_safe(text: str) -> str:
    return "".join(ch if 32 <= ord(ch) < 127 else "?" for ch in (text or ""))


def build_pdf_bytes(order: dict) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    width = 1000
    font_brand = ImageFont.load_default()
    font_body = ImageFont.load_default()

    shop_addr_en = _to_ascii_safe(
        "123 Coffee Rd., Barista Subdistrict, Caffeine District, Bangkok 10110"
    )
    phone_en = _to_ascii_safe(order.get("contact_phone", "")) or "-"
    table_en = _to_ascii_safe(order.get("table_no", "")) or "-"
    slip_en = "Attached" if order.get("slip_file") else "Not attached"

    item_lines = []
    for name, temp_label, sweet_label, qty, unit_price, subtotal in order["items"]:
        t_en = TEMP_EN_MAP.get(temp_label, _to_ascii_safe(temp_label))
        s_en = SWEET_EN_MAP.get(sweet_label, _to_ascii_safe(sweet_label))
        n_en = _to_ascii_safe(name)
        item_lines.append(
            f"{n_en} [{t_en}, {s_en}] x{qty} @{unit_price} THB = {subtotal} THB"
        )

    lines = [
        f"E-RECEIPT #{order['order_id']}",
        _to_ascii_safe(SHOP_NAME),
        shop_addr_en,
        f"Tel: {_to_ascii_safe(SHOP_PHONE)}",
        "------------------------------------------------------------",
        f"Date/Time: {_to_ascii_safe(order['created_at'])}",
        f"Customer Tel: {phone_en}",
        f"Table: {table_en}",
        "------------------------------------------------------------",
        *item_lines,
        "------------------------------------------------------------",
        f"Total Amount: {order['total']} THB",
        f"Payment Slip: {slip_en}",
    ]

    height = max(560, 120 + len(lines) * 28)
    img_rgb = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(img_rgb)
    draw.rectangle([20, 20, width - 20, height - 20], outline="#000000", width=3)

    y = 44
    for idx, line in enumerate(lines):
        draw.text((44, y), line, fill="#000000", font=font_brand if idx == 1 else font_body)
        y += 34 if idx == 1 else 26

    jpeg_buf = io.BytesIO()
    img_rgb.save(jpeg_buf, format="JPEG", quality=95)
    jpeg_bytes = jpeg_buf.getvalue()

    img_w, img_h = img_rgb.size
    page_w = 595.0
    page_h = round(img_h * (page_w / float(img_w)), 2)
    content_stream = f"q {page_w:.2f} 0 0 {page_h:.2f} 0 0 cm /Im1 Do Q\n".encode("ascii")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w:.2f} {page_h:.2f}] "
            f"/Contents 4 0 R /Resources << /XObject << /Im1 5 0 R >> >> >>\nendobj\n"
        ).encode("ascii"),
        (
            f"4 0 obj\n<< /Length {len(content_stream)} >>\nstream\n".encode("ascii")
            + content_stream
            + b"\nendstream\nendobj\n"
        ),
        (
            f"5 0 obj\n<< /Type /XObject /Subtype /Image /Width {img_w} /Height {img_h} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpeg_bytes)} >>\nstream\n".encode("ascii")
            + jpeg_bytes
            + b"\nendstream\nendobj\n"
        ),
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
    return None


def _render_receipt_html(order: dict, include_actions: bool = True) -> str:
    items_html = "".join(
        f"<tr>"
        f"<td><span class='item-name'>{html.escape(name)}</span> "
        f"<span class='item-temp'>{html.escape(temp_label)}</span> "
        f"<span class='item-sweet'>{html.escape(sweet_label)}</span> "
        f"<span class='item-qty'>x{qty}</span> "
        f"<span class='item-unit'>@{unit_price}฿</span></td>"
        f"<td class='item-price'>{subtotal} บาท</td>"
        f"</tr>"
        for name, temp_label, sweet_label, qty, unit_price, subtotal in order["items"]
    )

    pdf_url = f"/download-pdf/{html.escape(order['order_id'])}"
    actions_html = (
        f"""
        <div class="action-group">
          <a class="btn-print" href="javascript:window.print()">พิมพ์ใบเสร็จ</a>
          <a class="btn-save-pdf" href="{pdf_url}">ดาวน์โหลดใบเสร็จ PDF</a>
        </div>
        """
        if include_actions
        else ""
    )

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>E-RECEIPT #{html.escape(order['order_id'])}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 430px;
      margin: 18px auto;
      padding: 14px;
      background: #ffffff;
      color: #000000;
    }}
    .receipt-sheet {{
      background: #ffffff;
      border: 2px solid #000000;
      border-radius: 12px;
      padding: 16px;
    }}
    .hdr {{
      background: #ffffff;
      border: 1.5px solid #000000;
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
      background: #000000;
      color: #ffffff;
      font-size: 11px;
      font-weight: bold;
      padding: 3px 8px;
      border-radius: 999px;
    }}
    .order-pill {{
      background: #ffffff;
      border: 1px solid #000000;
      color: #000000;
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
      color: #000000;
      line-height: 1.15;
    }}
    .hdr-sub-line {{
      margin: 2px 0;
      font-size: 12.5px;
      color: #000000;
      line-height: 1.4;
    }}
    .meta-box {{
      background: #ffffff;
      border: 1px solid #000000;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 10px;
      font-size: 12.5px;
      color: #000000;
    }}
    .meta-box p {{
      margin: 3px 0;
      color: #000000;
      line-height: 1.4;
    }}
    .table-line {{
      margin-top: 4px;
      font-weight: bold;
      color: #000000;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 8px 0 12px 0;
    }}
    td {{
      padding: 8px 4px;
      border-bottom: 1px dashed #000000;
      color: #000000;
      font-size: 12.5px;
      line-height: 1.35;
    }}
    .item-name {{ font-weight: bold; color: #000000; }}
    .item-temp, .item-sweet, .item-qty {{
      background: #ffffff;
      border: 1px solid #000000;
      padding: 1px 6px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: bold;
      color: #000000;
    }}
    .item-unit {{ font-size: 11px; color: #000000; }}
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
      background: #ffffff;
      border: 1.5px solid #000000;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 10px;
      color: #000000;
    }}
    .total-label {{ font-size: 14px; font-weight: bold; color: #000000; }}
    .total-val {{ font-size: 18px; font-weight: bold; color: #000000; }}
    .slip-note {{
      font-size: 12px;
      color: #000000;
      margin: 0 0 10px 0;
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
      background: #000000;
      color: #ffffff;
      text-decoration: none;
      border-radius: 8px;
      font-weight: bold;
      font-size: 14px;
      border: 1px solid #000000;
    }}
    .btn-save-pdf {{
      display: block;
      text-align: center;
      padding: 10px 14px;
      background: #ffffff;
      color: #000000;
      text-decoration: none;
      border-radius: 8px;
      font-weight: bold;
      font-size: 14px;
      border: 1.5px solid #000000;
    }}
    @media print {{
      .action-group {{ display: none; }}
      body {{ background: #ffffff; margin: 0; padding: 0; max-width: 100%; }}
      .receipt-sheet {{ border: 1.5px solid #000000; }}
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
      <p class="hdr-sub-line">{html.escape(SHOP_PHONE)}</p>
    </div>
    <div class="meta-box">
      <p><strong>วันที่/เวลา:</strong> {html.escape(order['created_at'])}</p>
      <p><strong>เบอร์โทรลูกค้า:</strong> {html.escape(order['contact_phone'])}</p>
      <p class="table-line">โต๊ะ: {html.escape(order['table_no'])}</p>
    </div>
    <table>{items_html}</table>
    <div class="total-box">
      <span class="total-label">ยอดชำระทั้งหมด</span>
      <span class="total-val">{order['total']} บาท</span>
    </div>
    <p class="slip-note"><strong>สลิปการโอน:</strong> {html.escape(order['slip_name'] or 'ไม่ได้แนบไฟล์')}</p>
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

    if latest_order:
        rows_html = "".join(
            f"<tr>"
            f"<td><strong>{html.escape(item_name)}</strong> ({html.escape(item_temp)}, {html.escape(item_sweet)}) x{item_qty}</td>"
            f"<td style='text-align:right;'><strong>{item_sub} บาท</strong></td>"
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
            <div>{html.escape(SHOP_PHONE)}</div>
          </div>
          <div class="my-receipt-meta">
            <strong>เบอร์โทรลูกค้า:</strong> {html.escape(latest_order['contact_phone'])}<br>
            <strong>โต๊ะ:</strong> {html.escape(latest_order['table_no'])}<br>
            <strong>เวลา:</strong> {html.escape(latest_order['created_at'])}
          </div>
          <table class="mini-table">{rows_html}</table>
          <div class="my-receipt-total">
            <span>ยอดรวม</span>
            <span>{latest_order['total']} บาท</span>
          </div>
          <div class="order-links" style="margin-top:8px;">
            <a href="/receipt/{html.escape(latest_order['order_id'])}" target="_blank">เปิดใบเสร็จเต็ม</a>
            <a href="{pdf_url}">ดาวน์โหลด PDF</a>
          </div>
        </div>
        """
    else:
        customer_receipt_html = (
            "<div class='empty-orders'>"
            "ระบบแสดงเฉพาะใบเสร็จของออเดอร์ที่คุณสั่งเองเท่านั้นครับ<br>"
            "กรอกเบอร์โทรติดต่อ เลือกประเภทกาแฟ รูปแบบ และระดับความหวานของแต่ละแก้ว แล้วกดยืนยันออเดอร์ได้เลย"
            "</div>"
        )

    msg_box = f"<div class='msg'>{html.escape(message)}</div>" if message else ""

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
    input[type="text"], input[type="tel"], input[type="file"] {{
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
    .pay-flex {{ display: flex; gap: 10px; align-items: center; margin-top: 8px; }}
    .qr-frame {{
      background: #fffaf5;
      padding: 5px;
      border-radius: 10px;
      border: 1px solid #b08968;
      flex-shrink: 0;
    }}
    .pay-list {{ flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; }}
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
    .slip-row {{ margin-top: 8px; }}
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
      border: 1.5px solid #000000;
      background: #ffffff;
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 12px;
      color: #000000;
    }}
    .my-receipt-hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }}
    .my-badge {{
      background: #000000;
      color: #ffffff;
      font-size: 11px;
      font-weight: bold;
      padding: 2px 8px;
      border-radius: 999px;
    }}
    .order-code {{ font-weight: bold; color: #000000; }}
    .my-receipt-shop-head {{
      border-bottom: 1px solid #000000;
      padding-bottom: 6px;
      margin-bottom: 6px;
      font-size: 11.5px;
      line-height: 1.35;
      color: #000000;
    }}
    .my-shop-promo {{ font-size: 20px; font-weight: 900; color: #000000; line-height: 1.15; margin-bottom: 2px; }}
    .my-receipt-meta {{ font-size: 11.5px; color: #000000; line-height: 1.4; margin-bottom: 6px; }}
    .mini-table {{ width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 12px; }}
    .mini-table td {{ padding: 4px 0; border-bottom: 1px dashed #000000; color: #000000; }}
    .my-receipt-total {{
      display: flex;
      justify-content: space-between;
      font-weight: bold;
      font-size: 13px;
      background: #ffffff;
      border: 1.5px solid #000000;
      padding: 6px 8px;
      border-radius: 8px;
      color: #000000;
    }}
    .order-links {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .order-links a {{
      background: #ffffff;
      border: 1px solid #000000;
      color: #000000;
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
      font-size: 12px;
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
          <h1 class="brand-title">{html.escape(SHOP_NAME)}</h1>
          <p class="brand-sub">{html.escape(SHOP_PHONE)}</p>
          <a class="staff-link-pill" href="/staff">พนักงาน / ผู้ดูแล</a>
        </div>
      </div>

      {msg_box}

      <form method="POST" action="/order" enctype="multipart/form-data">
        <div class="info-grid">
          <div>
            <label>เบอร์โทรติดต่อ</label>
            <input type="tel" name="contact_phone" required placeholder="เช่น 0812345678" inputmode="tel" pattern="[0-9+ -]{{8,20}}">
          </div>
          <div>
            <label>โต๊ะ / จุดรับ</label>
            <input type="text" name="table_no" required placeholder="เช่น โต๊ะ 1">
          </div>
        </div>

        <div class="section-row">
          <span class="section-title">เลือกเมนู รูปแบบ และความหวานของแต่ละแก้ว</span>
          <span class="live-total-pill" id="live_total">รวม 0 บาท</span>
        </div>
        <div class="menu-grid">{menu_cards}</div>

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
  <title>{html.escape(SHOP_NAME)} — เข้าสู่ระบบพนักงาน / ผู้ดูแล</title>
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
            items_summary = ", ".join(f"{n} ({t}, {sw}) x{q}" for n, t, sw, q, _u, _s in o["items"])
            slip_link = (
                f"<a href='/slips/{html.escape(o['slip_file'])}' target='_blank'>ดูสลิป</a>"
                if o["slip_file"]
                else "<span>ไม่มีสลิป</span>"
            )
            orders_cards += f"""
            <div class="staff-order-card">
              <div class="staff-order-top">
                <strong>#{html.escape(o['order_id'])} • เบอร์โทร {html.escape(o['contact_phone'])} ({html.escape(o['table_no'])})</strong>
                <span class="sum-pill">{o['total']} บาท</span>
              </div>
              <div class="staff-order-sub">เวลา: {html.escape(o['created_at'])}</div>
              <div class="staff-order-items">รายการ: {html.escape(items_summary)}</div>
              <div class="staff-order-actions">
                <a href="/receipt/{html.escape(o['order_id'])}" target="_blank">ดูใบเสร็จ</a>
                <a href="/download-pdf/{html.escape(o['order_id'])}">ดาวน์โหลด PDF</a>
                {slip_link}
              </div>
            </div>
            """
    else:
        orders_cards = "<div class='empty-box'>ยังไม่มีออเดอร์ในระบบครับ</div>"

    return f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(SHOP_NAME)} — ใบเสร็จทั้งหมด (พนักงาน/ผู้ดูแล)</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Noto Sans Thai", "Tahoma", sans-serif;
      max-width: 820px;
      margin: 0 auto;
      padding: 14px;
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
    .nav-links {{ display: flex; gap: 8px; }}
    .nav-btn {{
      background: #432818;
      color: #fffaf5;
      text-decoration: none;
      padding: 5px 10px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: bold;
    }}
    .nav-btn.sec {{
      background: #f7efe6;
      color: #432818;
      border: 1px solid #7f5539;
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
    .staff-order-top {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
    .sum-pill {{
      background: #e6ccb2;
      border: 1px solid #7f5539;
      padding: 2px 8px;
      border-radius: 999px;
      font-weight: bold;
      color: #2b1810;
    }}
    .staff-order-sub {{ font-size: 11.5px; color: #432818; margin-top: 3px; }}
    .staff-order-items {{ font-size: 12px; color: #2b1810; margin-top: 5px; font-weight: bold; }}
    .staff-order-actions {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
    .staff-order-actions a {{
      background: #fffaf5;
      border: 1px solid #7f5539;
      color: #432818;
      text-decoration: none;
      padding: 3px 9px;
      border-radius: 6px;
      font-size: 11.5px;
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
  </style>
</head>
<body>
  <div class="card">
    <div class="top-hdr">
      <h2>รายการออเดอร์และใบเสร็จทั้งหมด ({len(ORDERS)} ออเดอร์)</h2>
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
                    latest_order = _find_order_by_id(oid)
            self._send_html(render_main_page(latest_order=latest_order), 200)
            return

        if path == "/staff":
            self._send_html(render_staff_page(authenticated=is_staff), 200)
            return

        if path == "/staff/logout":
            self._redirect("/staff", {"Set-Cookie": "robo_staff=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"})
            return

        if path.startswith("/receipt/"):
            oid = os.path.basename(path[len("/receipt/"):])
            order_obj = _find_order_by_id(oid)
            if not order_obj:
                self.send_response(404)
                self.end_headers()
                return
            self._send_html(_render_receipt_html(order_obj, include_actions=True), 200)
            return

        if path.startswith("/download-pdf/"):
            oid = os.path.basename(path[len("/download-pdf/"):]).replace(".pdf", "")
            order_obj = _find_order_by_id(oid)
            if not order_obj:
                self.send_response(404)
                self.end_headers()
                return
            pdf_bytes = build_pdf_bytes(order_obj)
            out_name = f"receipt_{order_obj['order_id']}.pdf"
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'attachment; filename="{out_name}"')
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(pdf_bytes)))
            self.end_headers()
            self.wfile.write(pdf_bytes)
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
            contact_phone = fields.get("contact_phone", "").strip()
            table_no = fields.get("table_no", "").strip()

            temp_price_map = {label: add_price for label, add_price in TEMP_OPTIONS}
            default_temp = TEMP_OPTIONS[1][0] if len(TEMP_OPTIONS) > 1 else TEMP_OPTIONS[0][0]
            default_sweet = SWEET_OPTIONS[0] if SWEET_OPTIONS else "หวานปกติ"
            selected_items = []
            total = 0
            for idx, (name, base_price) in enumerate(MENU):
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
                "contact_phone": contact_phone,
                "table_no": table_no,
                "items": selected_items,
                "total": total,
                "slip_file": slip_file,
                "slip_name": slip_name,
            }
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
