"""Creates the test world: data/procurement.xlsx and the PDFs in invoices/.

Everything here is invented. Run again any time:  python generate_data.py
"""
import io
from pathlib import Path

import pypdfium2 as pdfium
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).parent
BUYER = ("Northlane Manufacturing Pvt Ltd", "Plot 18, Chakan Industrial Area, Pune 410501", "27AANCN4821K1Z6")

VENDORS = {  # id: name, gstin, status, bank account, ifsc, phone, email
    "V001": ("Sharada Office Supplies", "27AAKFS7712M1Z4", "Approved", "50200041877312", "HDFC0000412", "+91 20 5550 0141", "accounts@sharadaoffice.example"),
    "V002": ("Deccan Packaging Works", "27AAGFD3390P1Z8", "Approved", "018305009214", "ICIC0000183", "+91 20 5550 0172", "billing@deccanpack.example"),
    "V003": ("BluePeak IT Services Pvt Ltd", "29AAHCB6154R1Z2", "Approved", "912020047781236", "UTIB0000733", "+91 80 5550 0119", "finance@bluepeakit.example"),
    "V004": ("Suryodaya Electricals", "24ABFFS2208L1Z9", "Approved", "30771204418", "SBIN0004021", "+91 79 5550 0186", "accounts@suryodaya.example"),
    "V005": ("Riverfield Facility Management LLP", "27AAZFR9043Q1Z1", "Approved", "4412087765", "KKBK0001790", "+91 20 5550 0158", "ar@riverfieldfm.example"),
    "V006": ("Ananta Steel Traders", "27AATFA5567H1Z3", "Approved", "60214477809", "MAHB0000521", "+91 20 5550 0127", "sales@anantasteel.example"),
    "V007": ("Coastline Freight Carriers", "27AAJFC1186N1Z7", "Blocked", "77120034561", "BARB0CHAKAN", "+91 22 5550 0163", "ops@coastlinefreight.example"),
}

POS = [  # po, vendor, po date, valid until, status, type, ship to, requester, [(description, qty, unit, unit price)]
    ("PO-2026-0101", "V001", "2026-11-20", "2027-03-31", "Open", "One-time", "Pune", "Meera Kulkarni", [("A4 copier paper 75 GSM", 200, "ream", 260), ("Laser toner cartridge 88A", 10, "nos", 4500)]),
    ("PO-2026-0102", "V002", "2026-11-18", "2027-02-28", "Open", "One-time", "Pune", "Rohit Deshmukh", [("Corrugated box 12x10x8 inch", 5000, "nos", 22), ("BOPP packing tape 48mm", 300, "roll", 85)]),
    ("PO-2026-0103", "V003", "2026-11-05", "2027-10-31", "Open", "One-time", "Pune", "Farah Qureshi", [("Firewall annual maintenance contract", 1, "lot", 120000), ("Endpoint security licence, 1 year", 25, "user", 3200), ("Onsite support visit", 4, "visit", 10000)]),
    ("PO-2026-0104", "V003", "2026-12-01", "2027-03-31", "Open", "One-time", "Pune", "Farah Qureshi", [("Business laptop 14 inch 16GB 512GB", 6, "nos", 68000)]),
    ("PO-2026-0105", "V004", "2026-10-28", "2027-01-31", "Open", "One-time", "Pune", "Imran Sheikh", [("Copper cable 2.5 sq mm, 90 m coil", 40, "coil", 3800)]),
    ("PO-2026-0106", "V004", "2026-11-25", "2027-02-28", "Open", "One-time", "Pune", "Imran Sheikh", [("LED panel light 36W 2x2", 120, "nos", 1450)]),
    ("PO-2026-0107", "V006", "2026-10-12", "2027-01-31", "Open", "One-time", "Pune", "Rohit Deshmukh", [("MS angle 50x50x6 mm", 10000, "kg", 62)]),
    ("PO-2026-0108", "V005", "2026-09-25", "2027-09-30", "Open", "Recurring", "Pune", "Meera Kulkarni", [("Housekeeping services, monthly", 12, "month", 85000)]),
    ("PO-2026-0109", "V002", "2026-12-02", "2027-02-28", "Open", "One-time", "Pune", "Rohit Deshmukh", [("Printed carton 5-ply", 2000, "nos", 48)]),
    ("PO-2026-0110", "V002", "2026-12-04", "2027-02-28", "Open", "One-time", "Nashik", "Kavya Pillai", [("Printed carton 5-ply", 2000, "nos", 48)]),
    ("PO-2026-0111", "V001", "2026-12-03", "2027-02-28", "Open", "One-time", "Pune", "Meera Kulkarni", [("Visitor chair, mesh back", 25, "nos", 3200)]),
    ("PO-2026-0112", "V007", "2026-08-02", "2026-10-31", "Closed", "One-time", "Pune", "Kavya Pillai", [("Container haulage JNPT to Pune", 3, "trip", 28000)]),
]

HISTORY = [  # invoice no, vendor, date, period, po, description, qty, net amount, status
    ("AST/26-27/311", "V006", "2026-11-04", "", "PO-2026-0107", "MS angle 50x50x6 mm", 4000, 248000, "Paid"),
    ("AST/26-27/342", "V006", "2026-11-27", "", "PO-2026-0107", "MS angle 50x50x6 mm", 3500, 217000, "Paid"),
    ("SE/2026/0187", "V004", "2026-12-08", "", "PO-2026-0105", "Copper cable 2.5 sq mm, 90 m coil", 20, 76000, "Paid"),
    ("RFM-2210", "V005", "2026-10-31", "October 2026", "PO-2026-0108", "Housekeeping services, monthly", 1, 85000, "Paid"),
    ("RFM-2274", "V005", "2026-11-30", "November 2026", "PO-2026-0108", "Housekeeping services, monthly", 1, 85000, "Paid"),
]


def write_workbook():
    wb = Workbook()
    sheets = {
        "Purchase Orders": (["PO Number", "Vendor ID", "PO Date", "Valid Until", "Status", "Type", "Ship To", "Requested By", "Line", "Description", "Qty", "Unit", "Unit Price", "Line Value", "GST %"],
                            [[*po[:8], i, *l, l[1] * l[3], 18] for po in POS for i, l in enumerate(po[8], 1)]),
        "Vendors": (["Vendor ID", "Vendor Name", "GSTIN", "Status", "Bank Account", "IFSC", "Phone", "Email"], [[k, *v] for k, v in VENDORS.items()]),
        "Invoice History": (["Invoice Number", "Vendor ID", "Invoice Date", "Period", "PO Number", "Description", "Qty", "Net Amount", "Status"], [list(h) for h in HISTORY]),
    }
    wb.remove(wb.active)
    for name, (head, rows) in sheets.items():
        ws = wb.create_sheet(name)
        ws.append(head)
        for r in rows:
            ws.append(r)
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A4D")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(42, max(len(str(c.value or "")) for c in col) + 3)
        ws.freeze_panes = "A2"
    wb.save(ROOT / "data" / "procurement.xlsx")


def money(x, dec=True):
    """Indian digit grouping: 1234567.5 -> 12,34,567.50"""
    whole, frac = f"{x:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(parts + [tail]) + (f".{frac}" if dec else "")


def draw(path, vendor, meta, lines, *, look="classic", accent="#1F3A4D", tax="intra", bundled_total=None, bank=None, notes=(), cur="Rs."):
    """Draw one invoice. `meta` is a list of (label, value) exactly as the vendor prints it."""
    name, gstin, _, acct, ifsc, phone, email = vendor
    acct, ifsc = bank or (acct, ifsc)
    c = canvas.Canvas(str(path), pagesize=A4)
    W, H = A4
    L, R = 48, W - 48
    ac = colors.HexColor(accent)
    y = H - 60
    c.setFillColor(ac)
    if look == "band":
        c.rect(0, H - 96, W, 96, fill=1, stroke=0)
        c.setFillColor(colors.white)
    c.setFont("Times-Bold" if look == "letter" else "Helvetica-Bold", 19)
    c.drawString(L, y, name)
    c.setFont("Helvetica", 9)
    if look != "band":
        c.setFillColor(colors.HexColor("#444444"))
    c.drawString(L, y - 16, f"GSTIN: {gstin}   |   {phone}   |   {email}")
    y = H - 126
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(L, y, "INVOICE" if look == "letter" else "TAX INVOICE")
    y -= 24
    # invoice details
    for i, (k, v) in enumerate(meta):
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(L, y, f"{k}:" if look != "letter" else k)
        c.setFont("Helvetica", 9.5)
        c.drawString(L + 105, y, v)
        y -= 15
    y -= 8
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(L, y, "Billed to")
    c.setFont("Helvetica", 9.5)
    for t in (BUYER[0], BUYER[1], f"GSTIN: {BUYER[2]}"):
        y -= 13
        c.drawString(L, y, t)
    y -= 32
    # line items
    cols = (L + 4, 350, 430, R - 4)
    c.setFillColor(ac if look != "letter" else colors.HexColor("#EEEEEE"))
    c.rect(L, y - 6, R - L, 20, fill=1, stroke=0)
    c.setFillColor(colors.white if look != "letter" else colors.black)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(cols[0], y, "Description")
    if bundled_total is None:
        c.drawRightString(cols[1], y, "Qty")
        c.drawRightString(cols[2], y, "Rate")
    c.drawRightString(cols[3], y, "Amount")
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 9.5)
    net = 0
    for l in lines:
        y -= 22
        c.drawString(cols[0], y, l[0])
        if bundled_total is None:
            _, q, u, p = l
            net += q * p
            c.drawRightString(cols[1], y, f"{q} {u}")
            c.drawRightString(cols[2], y, money(p))
            c.drawRightString(cols[3], y, money(q * p))
        else:
            c.drawRightString(cols[3], y, money(bundled_total))
        c.setStrokeColor(colors.HexColor("#CCCCCC"))
        c.line(L, y - 7, R, y - 7)
    # totals
    y -= 32
    if bundled_total is None:
        rows = [("Taxable value" if look == "band" else "Subtotal", net)]
        rows += [("CGST @ 9%", net * .09), ("SGST @ 9%", net * .09)] if tax == "intra" else [("IGST @ 18%", net * .18)]
        rows.append(("Grand Total" if look != "letter" else "Total amount due", net * 1.18))
    else:
        rows = [("Total payable (inclusive of 18% GST)", bundled_total)]
    for i, (k, v) in enumerate(rows):
        c.setFont("Helvetica-Bold" if i == len(rows) - 1 else "Helvetica", 10)
        c.drawRightString(430, y, k)
        c.drawRightString(R - 4, y, f"{cur} {money(v)}")
        y -= 17
    y -= 24
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(L, y, "Payment details")
    c.setFont("Helvetica", 9.5)
    y -= 14
    c.drawString(L, y, f"Account No: {acct}   IFSC: {ifsc}")
    for n in notes:
        y -= 18
        c.drawString(L, y, n)
    c.save()


def scan(path, angle=0.5):
    """Turn a PDF into a slightly crooked, noisy, image-only scan (no text layer)."""
    page = pdfium.PdfDocument(str(path))[0].render(scale=200 / 72).to_pil().convert("L")
    noise = Image.effect_noise(page.size, 22)
    img = Image.blend(page.rotate(angle, fillcolor=255, resample=Image.BICUBIC), noise, .13).filter(ImageFilter.GaussianBlur(.5))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=70)
    buf.seek(0)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawImage(ImageReader(buf), 0, 0, *A4)
    c.save()


def write_invoices():
    out = ROOT / "invoices"
    for f in out.glob("*.pdf"):
        f.unlink()
    V = VENDORS

    draw(out / "01_clean_match.pdf", V["V001"],
         [("Invoice No", "SOS/26-27/1184"), ("Invoice Date", "14 Dec 2026"), ("PO Number", "PO-2026-0101")],
         [("A4 copier paper 75 GSM", 200, "ream", 260), ("Laser toner cartridge 88A", 10, "nos", 4500)], accent="#22577A")

    p = out / "02_scanned_paper_invoice.pdf"
    draw(p, V["V002"], [("Bill No", "DPW-3306"), ("Dated", "11/12/2026"), ("Your PO", "PO-2026-0102")],
         [("Corrugated box 12x10x8 inch", 5000, "nos", 22), ("BOPP packing tape 48mm", 300, "roll", 85)], look="letter")
    scan(p)

    draw(out / "03_bundled_tax_inclusive.pdf", V["V003"],
         [("Invoice #", "BPIT-7741"), ("Date", "2026-12-10"), ("Purchase Order", "PO-2026-0103")],
         [("Network security package: maintenance, licences and support",)], look="band", accent="#3A3F8F",
         bundled_total=284970, cur="INR")

    draw(out / "04_missing_number_and_date.pdf", V["V004"], [("PO Ref", "PO-2026-0106")],
         [("LED panel light 36W 2x2", 120, "nos", 1450)], accent="#9A4A12", tax="inter")

    draw(out / "05_EDGE_split_po_overbilled.pdf", V["V006"],
         [("Invoice No", "AST/26-27/378"), ("Invoice Date", "18 Dec 2026"), ("PO Number", "PO-2026-0107")],
         [("MS angle 50x50x6 mm", 3000, "kg", 62)], accent="#4A4A4A", notes=["Third dispatch against the above order."])

    draw(out / "06_EDGE_resubmitted_new_number.pdf", V["V004"],
         [("Invoice Number", "SE-2026-187-R1"), ("Invoice Date", "08-12-2026"), ("PO Ref", "PO-2026-0105")],
         [("Copper cable 2.5 sq mm, 90 m coil", 20, "coil", 3800)], accent="#9A4A12", tax="inter",
         notes=["Payment reminder: kindly release at the earliest."])

    draw(out / "07_EDGE_monthly_lookalike.pdf", V["V005"],
         [("Invoice No", "RFM-2331"), ("Invoice Date", "28 Dec 2026"), ("Service period", "December 2026"), ("PO Number", "PO-2026-0108")],
         [("Housekeeping services, monthly", 1, "month", 85000)], look="band", accent="#1E6B52", cur="INR")

    draw(out / "08_EDGE_no_po_two_candidates.pdf", V["V002"],
         [("Bill No", "DPW-3341"), ("Dated", "21/12/2026"), ("Reference", "as per telephonic order")],
         [("Printed carton 5-ply", 2000, "nos", 48)], look="letter")

    draw(out / "09_no_po_clear_match.pdf", V["V001"],
         [("Invoice No", "SOS/26-27/1202"), ("Invoice Date", "19 Dec 2026"), ("Reference", "your order for visitor chairs")],
         [("Visitor chairs with mesh back", 25, "nos", 3200)], accent="#22577A")

    draw(out / "10_EDGE_changed_bank_account.pdf", V["V003"],
         [("Invoice #", "BPIT-7768"), ("Date", "2026-12-22"), ("Purchase Order", "PO-2026-0104")],
         [("Business laptop 14 inch 16GB 512GB", 6, "nos", 68000)], look="band", accent="#3A3F8F", tax="inter", cur="INR",
         bank=("20998417730065", "YESB0000917"), notes=["Please note our updated bank details for all future payments."])

    draw(out / "11_unknown_vendor.pdf",
         ("Zenwave Digital Media", "07AAQFZ8830C1Z5", "", "39014478221", "PUNB0112200", "+91 11 5550 0190", "hello@zenwave.example"),
         [("Invoice No", "ZDM-058"), ("Invoice Date", "15 Dec 2026")],
         [("Social media promotion package", 1, "lot", 45000)], accent="#7A2E63", tax="inter")


if __name__ == "__main__":
    write_workbook()
    write_invoices()
    print("Created data/procurement.xlsx and", len(list((ROOT / "invoices").glob("*.pdf"))), "invoices")
