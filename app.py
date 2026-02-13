from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from datetime import datetime
from num2words import num2words
import json
import os

app = Flask(__name__)
app.secret_key = "FGA_SUPER_SECRET_KEY_2026"


# -------------------------------------------------------
# DATABASE INIT (FRESH CLEAN DB)
# -------------------------------------------------------
import sqlite3
import os

def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # USERS TABLE
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT
        )
    """)

    # CUSTOMERS TABLE
    c.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            address TEXT,
            state TEXT,
            state_code TEXT,
            gst TEXT
        )
    """)

    # INVOICES TABLE
    c.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_no TEXT,
            date TEXT,
            customer_name TEXT,
            customer_address TEXT,
            state TEXT,
            state_code TEXT,
            customer_gst TEXT,
            items TEXT,
            subtotal REAL,
            cgst_percent REAL,
            cgst_amount REAL,
            sgst_percent REAL,
            sgst_amount REAL,
            igst_percent REAL,
            igst_amount REAL,
            total REAL,
            notes TEXT,
            summary TEXT
        )
    """)

    conn.commit()
    conn.close()


# -------------------------------------------------------
# AUTO INVOICE NUMBER GENERATION
# -------------------------------------------------------
def generate_invoice_number():
    now = datetime.now()
    year = now.strftime("%Y")
    month = now.strftime("%m")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM invoices WHERE invoice_no LIKE ?", (f"FGA/INV/{year}/{month}/%",))
    count = c.fetchone()[0] + 1
    conn.close()

    return f"FGA/INV/{year}/{month}/{count:03d}"


# -------------------------------------------------------
# LOGIN
# -------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form["username"]
        pwd = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=?", (user,))
        data = c.fetchone()
        conn.close()

        if data and check_password_hash(data[2], pwd):
            session["user"] = user
            return redirect("/dashboard")

        return "Invalid Credentials"

    return render_template("login.html")


# -------------------------------------------------------
# REGISTER
# -------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user = request.form["username"]
        pwd = generate_password_hash(request.form["password"])

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (user, pwd))
        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("register.html")


# -------------------------------------------------------
# DASHBOARD
# -------------------------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html")


# -------------------------------------------------------
# SAVE CUSTOMER
# -------------------------------------------------------
@app.route("/save_customer", methods=["POST"])
def save_customer():
    if "user" not in session:
        return redirect("/")

    name = request.form["customer_name"]
    address = request.form["customer_address"]
    state = request.form["state"]
    state_code = request.form["state_code"]
    gst = request.form["customer_gst"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""
        INSERT INTO customers(name, address, state, state_code, gst)
        VALUES (?, ?, ?, ?, ?)
    """, (name, address, state, state_code, gst))
    conn.commit()
    conn.close()

    return redirect("/create_invoice")


# -------------------------------------------------------
# CREATE INVOICE
# -------------------------------------------------------
@app.route("/create_invoice", methods=["GET", "POST"])
def create_invoice():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        invoice_no = generate_invoice_number()
        date = datetime.now().strftime("%Y-%m-%d")

        customer_name = request.form["customer_name"]
        customer_address = request.form["customer_address"]
        state = request.form["state"]
        state_code = request.form["state_code"]
        customer_gst = request.form["customer_gst"]

        product_names = request.form.getlist("product_name")
        hsns = request.form.getlist("hsn")
        units = request.form.getlist("units")
        prices = request.form.getlist("unit_price")

        subtotal = 0
        items = []

        for i in range(len(product_names)):
            qty = int(units[i])
            price = float(prices[i])
            total_line = qty * price
            subtotal += total_line

            items.append({
                "product": product_names[i],
                "hsn": hsns[i],
                "units": qty,
                "unit_price": price,
                "total": total_line
            })

        cgst_p = float(request.form["cgst_percent"])
        sgst_p = float(request.form["sgst_percent"])
        igst_p = float(request.form["igst_percent"])

        cgst_amt = subtotal * cgst_p / 100
        sgst_amt = subtotal * sgst_p / 100
        igst_amt = subtotal * igst_p / 100

        total = subtotal + cgst_amt + sgst_amt + igst_amt
        notes = request.form["notes"]

        # summary field
        summary = f"{customer_name} — ₹{total:.2f}"

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        c.execute("""
            INSERT INTO invoices
            (invoice_no, date, customer_name, customer_address, state, state_code, customer_gst,
             items, subtotal, cgst_percent, cgst_amount, sgst_percent, sgst_amount,
             igst_percent, igst_amount, total, notes, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            invoice_no, date, customer_name, customer_address, state, state_code, customer_gst,
            json.dumps(items), subtotal, cgst_p, cgst_amt, sgst_p, sgst_amt,
            igst_p, igst_amt, total, notes, summary
        ))
        conn.commit()
        conn.close()

        return redirect("/view_invoices")

    # Fetch customers
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM customers ORDER BY name ASC")
    customers = c.fetchall()
    conn.close()

    return render_template("create_invoice.html", customers=customers)


# -------------------------------------------------------
# VIEW + SEARCH INVOICES
# -------------------------------------------------------
@app.route("/view_invoices")
def view_invoices():
    if "user" not in session:
        return redirect("/")

    inv_no = request.args.get("inv_no", "").strip()
    customer = request.args.get("customer", "").strip()
    from_date = request.args.get("from_date", "")
    to_date = request.args.get("to_date", "")

    query = "SELECT * FROM invoices WHERE 1=1"
    params = []

    if inv_no:
        query += " AND invoice_no LIKE ?"
        params.append("%" + inv_no + "%")

    if customer:
        query += " AND customer_name LIKE ?"
        params.append("%" + customer + "%")

    if from_date:
        query += " AND date >= ?"
        params.append(from_date)

    if to_date:
        query += " AND date <= ?"
        params.append(to_date)

    query += " ORDER BY id DESC"

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute(query, params)
    data = c.fetchall()
    conn.close()

    return render_template("view_invoices.html", invoices=data)


# -------------------------------------------------------
# DELETE INVOICE
# -------------------------------------------------------
@app.route("/delete_invoice/<int:id>")
def delete_invoice(id):
    if "user" not in session:
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM invoices WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/view_invoices")


# -------------------------------------------------------
# PDF GENERATION
# -------------------------------------------------------
@app.route("/invoice_pdf/<int:id>")
def invoice_pdf(id):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase import pdfmetrics

    # Load fonts (ensure fonts folder contains these)
    pdfmetrics.registerFont(TTFont("DejaVu", "fonts/DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DejaVuBold", "fonts/DejaVuSans-Bold.ttf"))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM invoices WHERE id=?", (id,))
    bill = c.fetchone()
    conn.close()

    # unpack
    invoice_no = bill[1]
    date = bill[2]
    cust_name = bill[3]
    cust_address = bill[4]
    cust_state = bill[5]
    cust_state_code = bill[6]
    cust_gst = bill[7]
    items = json.loads(bill[8])

    subtotal = bill[9]
    cgst_p = bill[10]
    cgst_amt = bill[11]
    sgst_p = bill[12]
    sgst_amt = bill[13]
    igst_p = bill[14]
    igst_amt = bill[15]
    total_amount = bill[16]
    notes = bill[17]

    filename = f"invoice_{invoice_no.replace('/', '_')}.pdf"
    pdf = canvas.Canvas(filename, pagesize=A4)
    width, height = A4

    BLUE = colors.HexColor("#003E7E")
    LIGHT_BG = colors.HexColor("#EAF3FF")
    LIGHT_GREY = colors.HexColor("#F2F2F2")
    DARK = colors.black

    y = height - 50

    # ---------------- PAGE BORDER ----------------
    pdf.setStrokeColor(colors.HexColor("#B0C4DE"))
    pdf.setLineWidth(2)
    pdf.rect(20, 20, width - 40, height - 40)

    # ---------------- WATERMARK ----------------
    pdf.saveState()
    pdf.setFont("DejaVuBold", 60)
    pdf.setFillColorRGB(0.90, 0.90, 0.90)
    pdf.translate(width / 2, height / 2)
    pdf.rotate(45)
    pdf.drawCentredString(0, 0, "FGA ENGINEERING")
    pdf.restoreState()

    # ---------------- HEADER BLOCK ----------------
    pdf.setFillColor(LIGHT_BG)
    pdf.roundRect(40, y - 110, width - 80, 100, 10, fill=1, stroke=0)

    # left white block
    pdf.setFillColor(colors.white)
    pdf.roundRect(40, y - 110, (width / 2) - 60, 100, 10, fill=1, stroke=0)

    # right white block
    pdf.roundRect((width / 2) + 20, y - 110, (width / 2) - 60, 100, 10, fill=1, stroke=0)

    # Logo circle
    logo_path = "static/logo.png"
    if os.path.exists(logo_path):
        pdf.setFillColor(colors.white)
        pdf.circle(90, y - 40, 28, fill=1, stroke=1)
        pdf.drawImage(logo_path, 62, y - 68, width=56, height=56, mask='auto')

    # Company Name
    pdf.setFillColor(BLUE)
    pdf.setFont("DejaVuBold", 26)
    pdf.drawCentredString(width / 2, y - 20, "FGA ENGINEERING")

    # underline
    pdf.setStrokeColor(BLUE)
    pdf.setLineWidth(2)
    pdf.line((width/2) - 120, y - 28, (width/2) + 120, y - 28)

    # Address text
    pdf.setFillColor(DARK)
    pdf.setFont("DejaVu", 10)
    pdf.drawString(60, y - 55, "Plot no. 82, Block-I, DSIIDC Bawana Industrial Area")
    pdf.drawString(60, y - 70, "New Delhi – 110039")
    pdf.drawString(60, y - 85, "GST No: 07AEHPZ7564F1ZW")
    pdf.drawString(60, y - 100, "Email: fgaengineerig@gmail.com  |  Phone: 9899774817")

    # Invoice info
    pdf.setFont("DejaVuBold", 12)
    pdf.drawString((width/2)+40, y - 50, "Invoice No:")
    pdf.drawString((width/2)+40, y - 75, "Date:")

    pdf.setFont("DejaVu", 12)
    pdf.drawString((width/2)+140, y - 50, invoice_no)
    pdf.drawString((width/2)+140, y - 75, date)

    # ---------------- SOLD BY ----------------
    y -= 130
    pdf.setFillColor(BLUE)
    pdf.rect(40, y, 180, 22, fill=1)
    pdf.setFillColor("white")
    pdf.drawString(50, y + 6, "SOLD BY")

    pdf.setFillColor(DARK)
    pdf.setFont("DejaVu", 10)
    pdf.drawString(50, y - 15, "FGA ENGINEERING")
    pdf.drawString(50, y - 30, "Plot no. 82, Block-I")
    pdf.drawString(50, y - 45, "DSIIDC Bawana Industrial Area")
    pdf.drawString(50, y - 60, "New Delhi – 110039")
    pdf.drawString(50, y - 75, "GST: 07AEHPZ7564F1ZW")

    # ---------------- BILL TO ----------------
    pdf.setFillColor(BLUE)
    pdf.rect(260, y, 180, 22, fill=1)
    pdf.setFillColor("white")
    pdf.drawString(270, y + 6, "BILL TO")

    pdf.setFillColor(DARK)
    pdf.drawString(270, y - 15, cust_name)
    pdf.drawString(270, y - 30, cust_address)
    pdf.drawString(270, y - 45, f"State: {cust_state}")
    pdf.drawString(270, y - 60, f"State Code: {cust_state_code}")
    pdf.drawString(270, y - 75, f"GST: {cust_gst}")

    y -= 110

    # ---------------- ITEM HEADER ----------------
    pdf.setFillColor(BLUE)
    pdf.rect(40, y, width - 80, 24, fill=1)
    pdf.setFillColor("white")
    pdf.setFont("DejaVuBold", 11)

    pdf.drawString(50, y + 7, "PRODUCT")
    pdf.drawString(220, y + 7, "HSN")
    pdf.drawString(300, y + 7, "UNITS")
    pdf.drawString(360, y + 7, "PRICE")
    pdf.drawString(450, y + 7, "TOTAL")

    # ---------------- ITEMS ----------------
    y -= 28
    pdf.setFont("DejaVu", 10)

    for item in items:
        pdf.setFillColor(LIGHT_GREY)
        pdf.rect(40, y, width - 80, 22, fill=1)

        pdf.setFillColor(DARK)
        pdf.drawString(50, y + 5, item["product"])
        pdf.drawString(220, y + 5, item["hsn"])
        pdf.drawString(300, y + 5, str(item["units"]))
        pdf.drawString(360, y + 5, f"₹{item['unit_price']}")
        pdf.drawString(450, y + 5, f"₹{item['total']}")

        y -= 24

    # ---------------- SUMMARY ----------------
    y -= 30
    pdf.setFont("DejaVuBold", 12)
    pdf.drawRightString(width - 60, y, f"Subtotal: ₹{subtotal}")
    y -= 18
    pdf.drawRightString(width - 60, y, f"CGST ({cgst_p}%): ₹{cgst_amt}")
    y -= 18
    pdf.drawRightString(width - 60, y, f"SGST ({sgst_p}%): ₹{sgst_amt}")
    y -= 18
    pdf.drawRightString(width - 60, y, f"IGST ({igst_p}%): ₹{igst_amt}")

    y -= 30
    pdf.setFont("DejaVuBold", 14)
    pdf.drawRightString(width - 60, y, f"Grand Total: ₹{total_amount}")

    # ---------------- NOTES ----------------
    y -= 50
    pdf.setFont("DejaVuBold", 12)
    pdf.drawString(40, y, "Notes:")
    pdf.setFont("DejaVu", 10)

    for line in notes.split("\n"):
        y -= 15
        pdf.drawString(40, y, line)

    # ---------------- SIGNATURE ----------------
    pdf.setFont("DejaVuBold", 12)
    pdf.drawString(width - 210, 70, "____________________________")
    pdf.drawString(width - 170, 55, "Authorized Signatory")

    pdf.save()
    return send_file(filename, as_attachment=True)






# -------------------------------------------------------
# Excel export
# -------------------------------------------------------

@app.route("/export_excel")
def export_excel():
    import pandas as pd

    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query("SELECT * FROM invoices", conn)
    conn.close()

    file_path = "all_invoices.xlsx"
    df.to_excel(file_path, index=False)

    return send_file(file_path, as_attachment=True)


# -------------------------------------------------------
# Export Pdf
# -------------------------------------------------------

@app.route("/export_pdf")
def export_pdf():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT invoice_no, date, customer_name, total FROM invoices ORDER BY id DESC")
    data = c.fetchall()
    conn.close()

    file_name = "all_invoices.pdf"
    pdf = canvas.Canvas(file_name, pagesize=A4)

    width, height = A4
    y = height - 40

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(40, y, "FGA ENGINEERING — Invoice Report")
    y -= 40

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(40, y, "Invoice No")
    pdf.drawString(180, y, "Date")
    pdf.drawString(280, y, "Customer")
    pdf.drawString(460, y, "Total")
    y -= 20

    pdf.setFont("Helvetica", 11)

    for row in data:
        if y < 40:
            pdf.showPage()
            y = height - 40

        pdf.drawString(40, y, row[0])
        pdf.drawString(180, y, row[1])
        pdf.drawString(280, y, row[2])
        pdf.drawString(460, y, f"₹ {row[3]}")
        y -= 20

    pdf.save()
    return send_file(
        file_name,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=file_name
)  


# -------------------------------------------------------
# Logout Route
# -------------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# -------------------------------------------------------
# pdf preview route
# -------------------------------------------------------
@app.route("/preview_invoice/<int:id>")
def preview_invoice(id):
    return render_template("pdf_preview.html", id=id)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
