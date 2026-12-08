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
    for name, temp_label, sweet_label, qty, unit_price, subtotal in order.get("items", []):
        t_en = TEMP_EN_MAP.get(temp_label, _to_ascii_safe(temp_label))
        s_en = SWEET_EN_MAP.get(sweet_label, _to_ascii_safe(sweet_label))
        n_en = _to_ascii_safe(name)
        item_lines.append(
            f"{n_en} [{t_en}, {s_en}] x{qty} @{unit_price} THB = {subtotal} THB"
        )

    meta_lines = [
        f"Date/Time: {_to_ascii_safe(order.get('created_at', ''))}",
        f"Customer Tel: {phone_en}",
        f"Table: {table_en}",
    ]
    footer_lines = [
        f"Total Amount: {order.get('total', 0)} THB",
        f"Payment Slip: {slip_en}",
    ]

    height = max(620, 320 + (len(item_lines) * 28))
    img_rgb = Image.new("RGB", (width, height), "#f5ebe0")
    draw = ImageDraw.Draw(img_rgb)

    draw.rectangle([24, 24, width - 24, height - 24], fill="#fffaf5", outline="#432818", width=4)
    draw.rectangle([46, 44, width - 46, 174], fill="#f3e5d8", outline="#7f5539", width=2)
    draw.rectangle([64, 58, 198, 84], fill="#432818")
    draw.text((76, 65), "E-RECEIPT", fill="#fffaf5", font=font_body)
    draw.rectangle([width - 210, 58, width - 64, 84], fill="#fffaf5", outline="#6f4e37", width=2)
    draw.text((width - 196, 65), f"#{_to_ascii_safe(order.get('order_id', ''))}", fill="#2b1810", font=font_body)

    draw.text((64, 94), _to_ascii_safe(SHOP_NAME), fill="#2b1810", font=font_brand)
    draw.text((64, 130), shop_addr_en, fill="#432818", font=font_body)
    draw.text((64, 152), f"Tel: {_to_ascii_safe(SHOP_PHONE)}", fill="#6f4e37", font=font_body)

    meta_top = 192
    meta_bottom = meta_top + 16 + len(meta_lines) * 26
    draw.rectangle([46, meta_top, width - 46, meta_bottom], fill="#f7efe6", outline="#b08968", width=2)
    my = meta_top + 10
    for mline in meta_lines:
        draw.text((64, my), mline, fill="#2b1810", font=font_body)
        my += 26

    items_top = meta_bottom + 16
    items_bottom = items_top + 20 + max(1, len(item_lines)) * 28
    draw.rectangle([46, items_top, width - 46, items_bottom], fill="#fdf8f2", outline="#ddb892", width=2)
    iy = items_top + 12
    for iline in item_lines:
        draw.text((64, iy), iline, fill="#2b1810", font=font_body)
        iy += 28

    total_top = items_bottom + 16
    total_bottom = total_top + 48
    draw.rectangle([46, total_top, width - 46, total_bottom], fill="#e6ccb2", outline="#432818", width=3)
    draw.text((64, total_top + 14), footer_lines[0], fill="#2b1810", font=font_brand)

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
