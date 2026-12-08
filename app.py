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
