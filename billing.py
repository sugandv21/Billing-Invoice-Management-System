import os, csv
from datetime import datetime
from tkinter import *
from tkinter import messagebox, ttk
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

def run_app():
    # === Folder & CSV setup ===
    if not os.path.exists("invoices"):
        os.makedirs("invoices")
    SALES_FILE = "sales_data.csv"
    if not os.path.exists(SALES_FILE):
        with open(SALES_FILE, "w", newline="") as f:
            csv.writer(f).writerow(["Date","Invoice No","Customer","Total","GST","Grand Total"])

    # === Tk ===
    root = Tk()
    root.title("Billing & Invoice Management System")
    root.geometry("950x600")
    root.configure(bg="#f0f4f7")

    # === State ===
    customer_name = StringVar()
    product_name  = StringVar()
    product_price = DoubleVar()
    product_qty   = IntVar()
    gst_percent   = DoubleVar(value=18.0)
    invoice_items = []
    invoice_counter = len(os.listdir("invoices")) + 1

    # === Helpers ===
    def calculate_totals():
        subtotal = sum(item[3] for item in invoice_items)
        gst_amt  = subtotal * gst_percent.get() / 100
        grand    = subtotal + gst_amt
        return subtotal, gst_amt, grand

    def update_table():
        # clear
        for row in tree.get_children():
            tree.delete(row)
        # items
        for i, item in enumerate(invoice_items, 1):
            tree.insert("", "end", values=(i, item[0], item[1], f"{item[2]:.2f}", f"{item[3]:.2f}"))
        # summary rows
        subtotal, gst_amt, grand = calculate_totals()
        if invoice_items:
            tree.insert("", "end", values=("", "", "", "Subtotal", f"{subtotal:.2f}"), tags=("sum",))
            tree.insert("", "end", values=("", "", "", f"GST ({gst_percent.get():.2f}%)", f"{gst_amt:.2f}"), tags=("sum",))
            tree.insert("", "end", values=("", "", "", "Grand Total", f"{grand:.2f}"), tags=("grand",))
        # style
        tree.tag_configure("sum", foreground="#333")
        tree.tag_configure("grand", foreground="#0b7", font=("TkDefaultFont", 10, "bold"))

    def add_item():
        try:
            if not product_name.get().strip() or product_price.get() <= 0 or product_qty.get() <= 0:
                raise ValueError
        except Exception:
            messagebox.showwarning("Invalid Input", "Please enter valid product details.")
            return
        total = product_price.get() * product_qty.get()
        invoice_items.append([product_name.get().strip(), product_qty.get(), product_price.get(), total])
        product_name.set(""); product_price.set(0.0); product_qty.set(0)
        update_table()

    def clear_invoice():
        nonlocal invoice_items, invoice_counter
        invoice_items = []
        customer_name.set("")
        invoice_counter += 1
        update_table()

    def generate_invoice():
        if not customer_name.get().strip():
            messagebox.showwarning("Missing Data", "Enter customer name.")
            return
        if not invoice_items:
            messagebox.showwarning("No Items", "Add at least one item.")
            return
        subtotal, gst_amt, grand = calculate_totals()
        invoice_no = f"INV{invoice_counter:04d}"
        filename = f"invoices/{invoice_no}.pdf"

        # PDF
        styles = getSampleStyleSheet()
        pdf = SimpleDocTemplate(filename, pagesize=A4)
        story = []
        story += [
            Paragraph("<b>Shop Name:</b> SDV Stores", styles["Normal"]),
            Paragraph(f"<b>Invoice No:</b> {invoice_no}", styles["Normal"]),
            Paragraph(f"<b>Date:</b> {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}", styles["Normal"]),
            Paragraph(f"<b>Customer:</b> {customer_name.get().strip()}", styles["Normal"]),
            Spacer(1, 12),
        ]
        data = [["S.No","Product","Qty","Price","Total"]]
        for i, item in enumerate(invoice_items, 1):
            data.append([i, item[0], item[1], f"{item[2]:.2f}", f"{item[3]:.2f}"])
        data += [["","","","Subtotal", f"{subtotal:.2f}"],
                 ["","","",f"GST ({gst_percent.get():.2f}%)", f"{gst_amt:.2f}"],
                 ["","","","Grand Total", f"{grand:.2f}"]]
        table = Table(data, hAlign="LEFT")
        table.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.gray),
            ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
            ('GRID',(0,0),(-1,-1),0.8,colors.black),
            ('ALIGN',(2,1),(-1,-1),'CENTER'),
            ('FONTNAME',(-2,-1),(-1,-1),'Helvetica-Bold'),
        ]))
        story += [table, Spacer(1, 12),
                  Paragraph(f"<b>Grand Total: ₹{grand:.2f}</b>", styles["Normal"])]
        pdf.build(story)
        messagebox.showinfo("Invoice Generated", f"Invoice saved as {filename}")

        # CSV append
        with open(SALES_FILE, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.now().strftime('%Y-%m-%d'),
                invoice_no, customer_name.get().strip(),
                f"{subtotal:.2f}", f"{gst_amt:.2f}", f"{grand:.2f}"
            ])
        clear_invoice()

    def view_sales_report(period="Daily"):
        today = datetime.now().strftime('%Y-%m-%d')
        recs = []
        with open(SALES_FILE, "r") as f:
            reader = csv.reader(f); next(reader, None)
            for row in reader:
                d = row[0]
                if (period=="Daily" and d==today) or (period=="Monthly" and d.startswith(today[:7])):
                    recs.append(row)
        if not recs:
            messagebox.showinfo("No Data", f"No {period.lower()} sales found.")
            return
        report = Toplevel(root); report.title(f"{period} Sales Report")
        cols = ["Date","Invoice No","Customer","Total","GST","Grand Total"]
        tr = ttk.Treeview(report, columns=cols, show="headings", height=15)
        for c in cols: tr.heading(c, text=c); tr.column(c, width=130)
        for r in recs: tr.insert("", "end", values=r)
        tr.pack(fill=BOTH, expand=True)

    # === UI ===
    frame_top = Frame(root, bg="#f0f4f7"); frame_top.pack(pady=10)
    Label(frame_top, text="Customer Name:", bg="#f0f4f7").grid(row=0, column=0, padx=5)
    Entry(frame_top, textvariable=customer_name, width=25).grid(row=0, column=1, padx=5)
    Label(frame_top, text="Product:", bg="#f0f4f7").grid(row=0, column=2)
    Entry(frame_top, textvariable=product_name, width=20).grid(row=0, column=3, padx=5)
    Label(frame_top, text="Price:", bg="#f0f4f7").grid(row=0, column=4)
    Entry(frame_top, textvariable=product_price, width=10).grid(row=0, column=5, padx=5)
    Label(frame_top, text="Qty:", bg="#f0f4f7").grid(row=0, column=6)
    Entry(frame_top, textvariable=product_qty, width=5).grid(row=0, column=7, padx=5)
    Button(frame_top, text="Add Item", command=add_item, bg="#4CAF50", fg="white").grid(row=0, column=8, padx=6)
    Label(frame_top, text="GST %:", bg="#f0f4f7").grid(row=0, column=9, padx=5)
    e_gst = Entry(frame_top, textvariable=gst_percent, width=6); e_gst.grid(row=0, column=10, padx=5)
    e_gst.bind("<KeyRelease>", lambda e: update_table())

    frame_table = Frame(root); frame_table.pack(pady=10, fill=BOTH, expand=True)
    cols = ("S.No","Product","Qty","Price","Total")
    tree = ttk.Treeview(frame_table, columns=cols, show="headings", height=12)
    for c in cols: tree.heading(c, text=c); tree.column(c, width=120)
    tree.pack(fill=BOTH, expand=True)

    frame_bottom = Frame(root, bg="#f0f4f7"); frame_bottom.pack(pady=10)
    Button(frame_bottom, text="Generate Invoice", command=generate_invoice, bg="#2196F3", fg="white").grid(row=0, column=0, padx=10)
    Button(frame_bottom, text="Daily Report", command=lambda: view_sales_report("Daily"), bg="#9C27B0", fg="white").grid(row=0, column=1, padx=10)
    Button(frame_bottom, text="Monthly Report", command=lambda: view_sales_report("Monthly"), bg="#FF5722", fg="white").grid(row=0, column=2, padx=10)
    Button(frame_bottom, text="Clear", command=clear_invoice, bg="#607D8B", fg="white").grid(row=0, column=3, padx=10)

    update_table()
    root.mainloop()

if __name__ == "__main__":
    run_app()
