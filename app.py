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
LOCAL_FONT_FOLDER = os.path.join(BASE_DIR, "fonts")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(LOCAL_FONT_FOLDER, exist_ok=True)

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


def _find_thai_font_file() -> str:
    if os.path.isdir(LOCAL_FONT_FOLDER):
        for fname in sorted(os.listdir(LOCAL_FONT_FOLDER)):
            if fname.lower().endswith((".ttf", ".otf")):
                p = os.path.join(LOCAL_FONT_FOLDER, fname)
                if os.path.isfile(p) and os.path.getsize(p) > 4096:
                    return p

    system_fonts = [
        "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
        "/usr/share/fonts/truetype/tlwg/Loma.ttf",
        "/usr/share/fonts/truetype/tlwg/Garuda.ttf",
        "/usr/share/fonts/truetype/tlwg/Waree.ttf",
        "/usr/share/fonts/truetype/tlwg/Kinnari.ttf",
        "C:\\Windows\\Fonts\\tahoma.ttf",
        "C:\\Windows\\Fonts\\angsa.ttf",
        "/System/Library/Fonts/Thonburi.ttc",
    ]
    for p in system_fonts:
        if os.path.isfile(p) and os.path.getsize(p) > 4096:
            return p
    return ""


def _load_fonts_for_pdf(ImageFont_mod):
    font_path = _find_thai_font_file()
    if font_path:
        try:
            b_font = ImageFont_mod.truetype(font_path, 38)
            r_font = ImageFont_mod.truetype(font_path, 24)
            return b_font, r_font
        except Exception:
            pass
    return ImageFont_mod.load_default(), ImageFont_mod.load_default()


def build_pdf_bytes(order: dict) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    width = 1040
    font_brand, font_body = _load_fonts_for_pdf(ImageFont)

    phone_th = (order.get("contact_phone") or "").strip() or "-"
    table_th = (order.get("table_no") or "").strip() or "-"
    slip_th = "แนบสลิปแล้ว" if order.get("slip_file") else "ไม่ได้แนบสลิป"

    item_lines = []
    for name, temp_label, sweet_label, qty, unit_price, subtotal in order.get("items", []):
        item_lines.append(
            f"{name} ({temp_label}, {sweet_label}) x{qty} @{unit_price} บาท = {subtotal} บาท"
        )

    meta_lines = [
        f"วันที่/เวลา: {order.get('created_at', '')}",
        f"เบอร์โทรลูกค้า: {phone_th}",
        f"โต๊ะ: {table_th}",
    ]
    footer_lines = [
        f"ยอดชำระทั้งหมด: {order.get('total', 0)} บาท",
        f"สลิปการโอน: {slip_th}",
    ]

    height = max(660, 360 + (len(item_lines) * 34))
    img_rgb = Image.new("RGB", (width, height), "#f5ebe0")
    draw = ImageDraw.Draw(img_rgb)

    draw.rectangle([24, 24, width - 24, height - 24], fill="#fffaf5", outline="#432818", width=4)
    draw.rectangle([46, 44, width - 46, 190], fill="#f3e5d8", outline="#7f5539", width=2)
    draw.rectangle([64, 56, 210, 88], fill="#432818")
    draw.text((76, 62), "ใบเสร็จรับเงิน", fill="#fffaf5", font=font_body)
    draw.rectangle([width - 220, 56, width - 64, 88], fill="#fffaf5", outline="#6f4e37", width=2)
    draw.text((width - 204, 62), f"#{order.get('order_id', '')}", fill="#2b1810", font=font_body)

    draw.text((64, 94), SHOP_NAME, fill="#2b1810", font=font_brand)
    draw.text((64, 140), SHOP_ADDRESS, fill="#432818", font=font_body)
    draw.text((64, 166), f"โทร: {SHOP_PHONE}", fill="#6f4e37", font=font_body)

    meta_top = 208
    meta_bottom = meta_top + 18 + len(meta_lines) * 32
    draw.rectangle([46, meta_top, width - 46, meta_bottom], fill="#f7efe6", outline="#b08968", width=2)
    my = meta_top + 10
    for mline in meta_lines:
        draw.text((64, my), mline, fill="#2b1810", font=font_body)
        my += 32

    items_top = meta_bottom + 16
    items_bottom = items_top + 22 + max(1, len(item_lines)) * 34
    draw.rectangle([46, items_top, width - 46, items_bottom], fill="#fdf8f2", outline="#ddb892", width=2)
    iy = items_top + 12
    for iline in item_lines:
        draw.text((64, iy), iline, fill="#2b1810", font=font_body)
        iy += 34

    total_top = items_bottom + 16
    total_bottom = total_top + 56
    draw.rectangle([46, total_top, width - 46, total_bottom], fill="#e6ccb2", outline="#432818", width=3)
    draw.text((64, total_top + 12), footer_lines[0], fill="#2b1810", font=font_brand)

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
  <title>ใบเสร็จรับเงิน #{html.escape(order['order_id'])}</title>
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
        <span class="brand-tag">ใบเสร็จรับเงิน</span>
        <span class="order-pill">#{html.escape(order['order_id'])}</span>
      </div>
      <h1 class="shop-promo-title">{html.escape(SHOP_NAME)}</h1>
      <p class="hdr-sub-line">{html.escape(SHOP_ADDRESS)}</p>
      <p class="hdr-sub-line">โทร: {html.escape(SHOP_PHONE)}</p>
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
