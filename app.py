def build_receipt_files(order: dict):
    base_name = f"receipt_{order['order_id']}"
    html_file = f"{base_name}.html"
    txt_file = f"{base_name}.txt"

    items_html = ""
    items_txt = []
    for name, qty, subtotal in order["items"]:
        items_html += f"<tr><td>{html.escape(name)} x{qty}</td><td style='text-align:right;'>{subtotal} บาท</td></tr>"
        items_txt.append(f"- {name} x{qty} = {subtotal} บาท")

    receipt_html = f"""<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ใบเสร็จ #{html.escape(order['order_id'])}</title>
  <style>
    body {{ font-family: sans-serif; max-width: 390px; margin: 16px auto; padding: 14px; background: #ffffff; color: #000000; border: 2px solid #1d4ed8; border-radius: 12px; }}
    .hdr {{ background: #e0f2fe; border: 1px solid #93c5fd; padding: 8px 10px; border-radius: 8px; margin-bottom: 8px; }}
    h2, p {{ margin: 3px 0; color: #000000; }}
    table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
    td {{ padding: 5px 0; border-bottom: 1px solid #bfdbfe; color: #000000; }}
    .total {{ font-size: 17px; font-weight: bold; color: #000000; }}
    .btn-row {{ display: flex; gap: 8px; margin-top: 12px; }}
    .btn-print {{ flex: 1; text-align: center; padding: 9px 12px; background: #1d4ed8; color: #ffffff; text-decoration: none; border-radius: 7px; font-weight: bold; font-size: 14px; }}
    .btn-save {{ flex: 1; text-align: center; padding: 9px 12px; background: #0284c7; color: #ffffff; text-decoration: none; border-radius: 7px; font-weight: bold; font-size: 14px; }}
    @media print {{
      .btn-row {{ display: none; }}
      body {{ border: none; margin: 0; max-width: 100%; }}
    }}
  </style>
</head>
<body>
  <div class="hdr">
    <h2>ใบเสร็จรับเงินอิเล็กทรอนิกส์</h2>
    <p>เลขที่ออเดอร์: <strong>#{html.escape(order['order_id'])}</strong></p>
  </div>
  <p>วันที่/เวลา: {html.escape(order['created_at'])}</p>
  <p>ลูกค้า: {html.escape(order['customer_name'])} | โต๊ะ: {html.escape(order['table_no'])}</p>
  <p>ความหวาน: {html.escape(order['sweetness'])}</p>
  <table>{items_html}</table>
  <p class="total">ยอดรวม: {order['total']} บาท</p>
  <p>สถานะสลิป: {html.escape(order['slip_name'] or 'ไม่ได้แนบไฟล์')}</p>
  <div class="btn-row">
    <a class="btn-print" href="javascript:window.print()">พิมพ์ใบเสร็จ</a>
    <a class="btn-save" href="/receipts/{html.escape(txt_file)}" download>บันทึกใบเสร็จ</a>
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

    return html_file, txt_file
