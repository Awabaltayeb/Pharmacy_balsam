import sys
import traceback

try:
    import tkinter as tk
    from tkinter import messagebox, simpledialog
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    from datetime import datetime
    from PIL import Image, ImageTk 
    import os
    import platform
    import subprocess
    import glob

    import database
    import auth
    import drug_management as dm
    import sales_management as sm
    import alerts
    import reports
    import settings
    import analytics
    import expenses
except Exception as e:
    with open("crash_log.txt", "w", encoding="utf-8") as f: traceback.print_exc(file=f)
    print("فشل تشغيل النظام. راجع ملف crash_log.txt")
    sys.exit(1)

try: LANCZOS_FILTER = Image.Resampling.LANCZOS
except AttributeError:
    try: LANCZOS_FILTER = Image.ANTIALIAS
    except AttributeError: LANCZOS_FILTER = None

def print_file_cross_platform(filename):
    current_os = platform.system()
    try:
        if current_os == "Windows": os.startfile(filename, "print")
        elif current_os == "Darwin": subprocess.run(["lp", filename], check=True)
        else: subprocess.run(["lpr", filename], check=True)
    except: pass

PAYMENT_METHODS = ["كاش (Cash)", "تطبيق بنكك", "فوري", "مصرف السلام", "آجل (دين)"]

def format_qty_smart(qty, units_per_box):
    if units_per_box <= 1: return f"{int(qty)} علبة" if qty == int(qty) else f"{qty:.2f} علبة"
    boxes = int(qty)
    strips = round((qty - boxes) * units_per_box)
    if strips == units_per_box: boxes += 1; strips = 0
    parts = []
    if boxes > 0: parts.append(f"{boxes} علبة")
    if strips > 0: parts.append(f"{strips} شريط")
    return " و ".join(parts) if parts else "0 علبة"

class PharmacyApp:
    def __init__(self):
        self.root = tb.Window(themename="litera")
        self.root.title("نظام إدارة الصيدلية - Pharmacy Balsam")
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{int(sw*0.92)}x{int(sh*0.92)}"); self.root.minsize(900, 600)
        try:
            if os.path.exists("icon.ico"): self.root.iconbitmap("icon.ico")
        except: pass

        self.current_user = None
        self.cart = []
        self.alert_frame = None

        database.initialize_database()
        first_run = auth.seed_admin()
        self.check_automatic_backup()

        if first_run: self._show_first_run_notice()
        else: self.show_login_screen()
        self.root.mainloop()

    def clear_frame(self):
        for w in self.root.winfo_children(): w.destroy()
        self.alert_frame = None

    def set_background(self, image_name):
        if not os.path.exists(image_name): return
        try:
            img = Image.open(image_name)
            img = img.resize((self.root.winfo_screenwidth(), self.root.winfo_screenheight()), LANCZOS_FILTER) if LANCZOS_FILTER else img.resize((self.root.winfo_screenwidth(), self.root.winfo_screenheight()))
            self.bg_photo = ImageTk.PhotoImage(img)
            tk.Label(self.root, image=self.bg_photo).place(x=0, y=0, relwidth=1, relheight=1)
        except: pass

    def get_pharmacy_name(self): return settings.get_setting('pharmacy_name') or "صيدلية بلسم"

    def _show_first_run_notice(self):
        self.show_login_screen()
        messagebox.showinfo("مرحباً — أول تشغيل", "تم إنشاء حساب المدير الافتراضي:\n\nالاسم: admin\nكلمة المرور: Admin@1234\n\n⚠️ يُرجى تغيير كلمة المرور فور الدخول.", icon="info")

    def update_alert_banner(self):
        if self.alert_frame is not None:
            try: self.alert_frame.destroy()
            except: pass
            self.alert_frame = None

        low_stock = alerts.get_low_stock_drugs()
        expiring  = alerts.get_expiring_drugs()
        lic_days  = alerts.get_license_alert()

        msgs = []
        if low_stock: msgs.append(f"⚠️ {len(low_stock)} دواء منخفض المخزون")
        if expiring: msgs.append(f"📅 {len(expiring)} دواء قارب على الانتهاء")
        if lic_days is not None: msgs.append(f"🔴 ترخيص الصيدلية ينتهي خلال {lic_days} يوم" if lic_days >= 0 else "🔴 ترخيص الصيدلية منتهي!")

        if not msgs: return

        self.alert_frame = tb.Frame(self.root, bootstyle="danger")
        self.alert_frame.pack(fill="x", side="top")
        tb.Label(self.alert_frame, text="     |     ".join(msgs), bootstyle="inverse-danger", font=("Segoe UI", 11, "bold")).pack(pady=8)

    def check_automatic_backup(self):
        folder = "Backups"
        if not os.path.exists(folder) or not glob.glob(os.path.join(folder, "*.db")): self.perform_backup(silent=True); return
        files = glob.glob(os.path.join(folder, "*.db"))
        latest = max(files, key=os.path.getctime)
        days_diff = (datetime.now() - datetime.fromtimestamp(os.path.getctime(latest))).days
        setting_days = int(settings.get_setting('backup_days') or 7)
        if days_diff >= setting_days: self.perform_backup(silent=True)

    def perform_backup(self, silent=False):
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M"); folder = "Backups"
        os.makedirs(folder, exist_ok=True)
        if os.path.exists("pharmacy.db"):
            dest = os.path.join(folder, f"pharmacy_backup_{ts}.db")
            try:
                import sqlite3
                source = sqlite3.connect("pharmacy.db"); bck = sqlite3.connect(dest)
                with bck: source.backup(bck)
                bck.close(); source.close()
                if not silent: messagebox.showinfo("نسخ احتياطي", f"تم الحفظ الآمن بنجاح في:\n{dest}")
            except Exception as e:
                if not silent: messagebox.showerror("خطأ", f"فشل النسخ: {e}")

    def draw_header(self, back_cmd=None):
        self.header_frame = tb.Frame(self.root, bootstyle="primary")
        self.header_frame.pack(fill="x", side="top")
        if back_cmd: tb.Button(self.header_frame, text="🔙 القائمة", bootstyle="info", command=back_cmd).pack(side="left", padx=10, pady=12)
        ph_name = self.get_pharmacy_name()
        greeting = "صباح الخير" if 5 <= datetime.now().hour < 12 else "مساء الخير"
        user_txt = f"{greeting}، {self.current_user['username']}" if self.current_user else ph_name
        tb.Label(self.header_frame, text=f"🌿 {ph_name}   —   {user_txt}", font=("Segoe UI", 15, "bold"), bootstyle="inverse-primary").pack(side="left", padx=20, pady=12)
        tb.Button(self.header_frame, text="تسجيل خروج", bootstyle="danger", command=self.show_login_screen).pack(side="right", padx=20, pady=12)
        tb.Label(self.header_frame, text=datetime.now().strftime("%Y-%m-%d"), font=("Segoe UI", 11), bootstyle="inverse-primary").pack(side="right", padx=10)
        self.update_alert_banner()

    def show_login_screen(self):
        self.current_user = None; self.clear_frame(); self.set_background("login_bg.jpg")
        frame = tb.Frame(self.root, padding=40, bootstyle="light")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        tb.Label(frame, text=f"🌿 {self.get_pharmacy_name()}", font=("Segoe UI", 26, "bold"), bootstyle="primary").pack(pady=(0, 25))
        tb.Label(frame, text="اسم المستخدم", font=("Segoe UI", 12, "bold")).pack(anchor="e")
        self.entry_user = tb.Entry(frame, font=("Segoe UI", 12), width=30); self.entry_user.pack(pady=(0, 12))
        tb.Label(frame, text="كلمة المرور", font=("Segoe UI", 12, "bold")).pack(anchor="e")
        self.entry_pass = tb.Entry(frame, show="*", font=("Segoe UI", 12), width=30); self.entry_pass.pack(pady=(0, 20))
        self.entry_pass.bind('<Return>', lambda e: attempt_login()); self.entry_user.focus()

        def attempt_login():
            username, password = self.entry_user.get().strip(), self.entry_pass.get()
            if not username or not password: messagebox.showerror("خطأ", "يرجى إدخال البيانات"); return
            result = auth.login_user(username, password)
            if result:
                uid, role = result
                self.current_user = {'id': uid, 'role': role, 'username': username}
                if role == 'admin': self.show_admin_dashboard()
                else: self.setup_sales_tab(is_standalone=True)
            else:
                messagebox.showerror("خطأ", "بيانات الدخول غير صحيحة"); self.entry_pass.delete(0, tk.END)
        tb.Button(frame, text="تسجيل الدخول", bootstyle="success", width=30, command=attempt_login).pack()

    def show_admin_dashboard(self):
        self.clear_frame(); self.set_background("menu_bg.jpg"); self.draw_header()
        main_area = tb.Frame(self.root); main_area.pack(fill="both", expand=True)

        sidebar = tb.Frame(main_area, bootstyle="secondary", padding=10); sidebar.pack(side="right", fill="y")
        tb.Label(sidebar, text="القائمة الرئيسية", font=("Segoe UI", 15, "bold"), bootstyle="inverse-secondary").pack(pady=18)
        def sbtn(text, cmd, style="primary"): tb.Button(sidebar, text=text, bootstyle=style, width=23, command=cmd).pack(pady=4)

        sbtn("🛒 نقطة البيع", self.setup_sales_tab)
        sbtn("📦 إدارة المخزون", self.setup_inventory_tab)
        sbtn("📊 التقارير المالية", self.setup_reports_tab)
        sbtn("💳 سجل الديون", self.setup_debts_tab)
        sbtn("⚠️ التنبيهات والنواقص", self.setup_alerts_tab)
        sbtn("💊 الأدوية المراقبة", self.setup_controlled_report_tab, "danger")
        sbtn("⚙️ الإعدادات والمستخدمين", self.setup_settings_tab)
        tb.Separator(sidebar, orient="horizontal").pack(fill="x", pady=8)
        sbtn("💵 إضافة منصرف", self.add_expense_dialog, "warning")
        sbtn("⏱️ تقفيل الوردية", self.close_shift_dialog, "info")
        sbtn("💾 نسخة احتياطية", lambda: self.perform_backup(silent=False), "success")

        content = tb.Frame(main_area, padding=20); content.pack(side="left", fill="both", expand=True)
        fin = analytics.get_financial_summary()
        low = alerts.get_low_stock_drugs(); exp = alerts.get_expiring_drugs()

        row1 = tb.Frame(content); row1.pack(fill="x", pady=6)
        def card(parent, title, value, style):
            c = tb.Frame(parent, bootstyle=style, padding=15); c.pack(side="right", fill="both", expand=True, padx=5)
            tb.Label(c, text=title, font=("Segoe UI", 11), bootstyle=f"inverse-{style}").pack()
            tb.Label(c, text=str(value), font=("Segoe UI", 17, "bold"), bootstyle=f"inverse-{style}").pack()

        card(row1, "مبيعات اليوم", f"{fin['sales_today']:,.0f} SDG", "primary")
        card(row1, "إجمالي الأرباح", f"{fin['profit_today']:,.0f} SDG", "info")
        card(row1, "المنصرفات", f"{fin['expenses_today']:,.0f} SDG", "warning")
        card(row1, "الصافي النهائي", f"{fin['net_profit_today']:,.0f} SDG", "success")

        row2 = tb.Frame(content); row2.pack(fill="x", pady=6)
        card(row2, "فواتير اليوم", str(fin['invoices_today']), "secondary")
        card(row2, "أصناف منخفضة", str(len(low)), "warning")
        card(row2, "أصناف منتهية", str(len(exp)), "danger")
        card(row2, "ديون مستحقة", f"{fin['total_debt']:,.0f} SDG", "danger")

        row3 = tb.Frame(content); row3.pack(fill="both", expand=True, pady=6)
        def mini_table(parent, title, data, col_val):
            fr = tb.Labelframe(parent, text=title, padding=8); fr.pack(side="right", fill="both", expand=True, padx=5)
            t = tb.Treeview(fr, columns=("Name","Val"), show="headings", height=5)
            t.heading("Name", text="الدواء"); t.heading("Val", text=col_val)
            t.column("Name", width=130); t.column("Val", width=70)
            t.pack(fill="both", expand=True)
            for r in data: t.insert("", "end", values=(r[0], r[1]))

        mini_table(row3, "⭐ الأكثر مبيعاً", analytics.get_top_selling_drugs(5), "الكمية")
        mini_table(row3, f"⏳ راكدة", analytics.get_stagnant_drugs(30), "المخزون")

    def add_expense_dialog(self):
        dlg = tb.Toplevel(self.root); dlg.title("منصرف يومي"); dlg.geometry("400x300"); dlg.grab_set()
        tb.Label(dlg, text="💵 تسجيل منصرف", font=("Segoe UI", 16, "bold"), bootstyle="warning").pack(pady=18)
        f = tb.Frame(dlg); f.pack(fill="x", padx=30)
        tb.Label(f, text="المبلغ (SDG):").pack(anchor="e")
        amt_e = tb.Entry(f); amt_e.pack(fill="x", pady=(0,12))
        tb.Label(f, text="السبب:").pack(anchor="e")
        reason_e = tb.Entry(f); reason_e.pack(fill="x", pady=(0,18))
        def save():
            try:
                amt = float(amt_e.get())
                if amt <= 0: raise ValueError
                expenses.add_expense(amt, reason_e.get().strip(), self.current_user['id'])
                messagebox.showinfo("تم", "تم تسجيل المنصرف بنجاح", parent=dlg); dlg.destroy()
                if self.current_user['role'] == 'admin': self.show_admin_dashboard()
            except ValueError: messagebox.showerror("خطأ", "أدخل مبلغاً صحيحاً", parent=dlg)
        tb.Button(dlg, text="حفظ", bootstyle="success", command=save, width=20).pack()

    def close_shift_dialog(self):
        dlg = tb.Toplevel(self.root); dlg.title("تقفيل الوردية"); dlg.geometry("400x400"); dlg.grab_set()
        tb.Label(dlg, text="⏱️ ملخص الوردية", font=("Segoe UI", 16, "bold"), bootstyle="info").pack(pady=15)
        data = analytics.get_shift_summary(self.current_user['id']); total = 0
        f = tb.Frame(dlg); f.pack(fill="x", padx=40)
        for row in data:
            tb.Label(f, text=f"{row['payment_method']}: {row['total']:,.2f} SDG", font=("Segoe UI", 13, "bold")).pack(anchor="e", pady=4)
            total += row['total']
        exp = expenses.get_today_expenses()
        tb.Separator(dlg).pack(fill="x", padx=40, pady=8)
        tb.Label(dlg, text=f"المبيعات: {total:,.2f} SDG", font=("Segoe UI", 14, "bold"), bootstyle="primary").pack()
        tb.Label(dlg, text=f"المنصرفات: {exp:,.2f} SDG", font=("Segoe UI", 13), bootstyle="warning").pack()
        tb.Label(dlg, text=f"الصافي: {(total-exp):,.2f} SDG", font=("Segoe UI", 15, "bold"), bootstyle="success").pack(pady=5)
        tb.Button(dlg, text="إغلاق", bootstyle="secondary", command=dlg.destroy, width=20).pack(pady=15)

    def setup_sales_tab(self, is_standalone=False, back_function=None):
        self.clear_frame()
        self.draw_header(back_cmd=self.show_admin_dashboard if not is_standalone else None)
        main_f = tb.Frame(self.root, padding=15); main_f.pack(fill="both", expand=True)
        left = tb.Labelframe(main_f, text="إدخال الدواء", padding=12); left.pack(side="left", fill="both", expand=True, padx=(0,10))

        self.all_drugs = dm.get_all_active_drugs()
        drug_vals = [f"{d['barcode'] or ''} - {d['name']} | {d['price']} SDG" for d in self.all_drugs]
        self.drug_search_var = tk.StringVar()
        self.drug_combo = tb.Combobox(left, textvariable=self.drug_search_var, values=drug_vals, font=("Segoe UI", 11))
        self.drug_combo.pack(fill="x", pady=(0,8)); self.drug_combo.bind('<Return>', lambda e: self.add_to_cart())
        self.drug_combo.focus()

        self.sell_type_var = tk.StringVar(value="علبة كاملة")
        type_f = tb.Frame(left); type_f.pack(fill="x", pady=4)
        tb.Radiobutton(type_f, text="علبة كاملة", variable=self.sell_type_var, value="علبة كاملة").pack(side="right", padx=8)
        tb.Radiobutton(type_f, text="شريط / وحدة", variable=self.sell_type_var, value="شريط").pack(side="right", padx=8)

        tb.Label(left, text="الكمية:", font=("Segoe UI", 10, "bold")).pack(anchor="e")
        self.qty_entry = tb.Entry(left, font=("Segoe UI", 11)); self.qty_entry.insert(0, "1"); self.qty_entry.pack(fill="x", pady=(0,10))
        tb.Button(left, text="➕ إضافة للسلة", bootstyle="success", command=self.add_to_cart).pack(fill="x", pady=6)

        right = tb.Labelframe(main_f, text="🛒 سلة المشتريات", padding=12); right.pack(side="right", fill="both", expand=True)
        self.cart_tree = tb.Treeview(right, columns=("Drug","Price","Qty","Total"), show="headings", height=11)
        self.cart_tree.heading("Drug", text="الدواء"); self.cart_tree.heading("Price", text="السعر")
        self.cart_tree.heading("Qty", text="الكمية"); self.cart_tree.heading("Total", text="المجموع")
        self.cart_tree.pack(fill="both", expand=True)

        pay_f = tb.Frame(right); pay_f.pack(fill="x", pady=8)
        tb.Label(pay_f, text="الدفع:", font=("Segoe UI", 11, "bold")).pack(side="right")
        self.payment_var = tk.StringVar(value=PAYMENT_METHODS[0])
        tb.Combobox(pay_f, textvariable=self.payment_var, values=PAYMENT_METHODS, state="readonly").pack(side="right", padx=8)
        self.lbl_total = tb.Label(right, text="الإجمالي: 0.00 SDG", font=("Segoe UI", 18, "bold"), bootstyle="danger")
        self.lbl_total.pack(pady=6, anchor="e")
        tb.Button(right, text="✅ إتمام البيع (F5)", bootstyle="primary", command=self.checkout).pack(fill="x", pady=5)
        self.root.bind('<F5>', lambda e: self.checkout())

    def add_to_cart(self):
        term = self.drug_combo.get()
        found = next((d for d in self.all_drugs if term == f"{d['barcode'] or ''} - {d['name']} | {d['price']} SDG" or str(d['barcode'] or '') == term), None)
        if not found: messagebox.showerror("خطأ", "الدواء غير موجود"); return
        try:
            qty_input = float(self.qty_entry.get())
            if qty_input <= 0: raise ValueError
        except: messagebox.showerror("خطأ", "كمية غير صحيحة"); return

        sell_type = self.sell_type_var.get()
        u_box = found['units_per_box']
        act_qty = qty_input / u_box if sell_type == "شريط" and u_box > 1 else qty_input
        act_price = found['price'] / u_box if sell_type == "شريط" and u_box > 1 else found['price']

        if found['quantity'] < act_qty: messagebox.showwarning("تنبيه", "الكمية المتاحة لا تكفي"); return
        
        doc_name = ""
        if found['is_controlled'] == 1:
            doc_name = simpledialog.askstring("⚠️ دواء مراقب", "أدخل اسم الطبيب المعالج:", parent=self.root)
            if not doc_name: messagebox.showerror("مرفوض", "مطلوب اسم الطبيب"); return

        self.cart.append({'drug_id': found['drug_id'], 'name': f"{found['name']} ({sell_type})", 'price': act_price, 'qty': act_qty, 'display_qty': qty_input, 'total': act_price * qty_input, 'doctor_name': doc_name})
        self.cart_tree.insert("", "end", values=(self.cart[-1]['name'], f"{act_price:.2f}", qty_input, f"{self.cart[-1]['total']:.2f}"))
        self.lbl_total.config(text=f"الإجمالي: {sum(i['total'] for i in self.cart):,.2f} SDG")
        self.drug_search_var.set(""); self.qty_entry.delete(0, tk.END); self.qty_entry.insert(0, "1")

    def checkout(self):
        if not self.cart: return
        method = self.payment_var.get()
        customer_name = ""
        if method.startswith("آجل"):
            customer_name = simpledialog.askstring("تسجيل دين", "اسم العميل:", parent=self.root)
            if not customer_name: return
            method = f"آجل ({customer_name})"
            
        grand = sum(i['total'] for i in self.cart)
        msg, inv = sm.process_cart_sale(self.current_user['id'], self.cart, method, customer_name)
        if msg == "Success":
            messagebox.showinfo("تم", f"تم البيع! رقم الفاتورة: {inv}")
            self.cart = []; self.cart_tree.delete(*self.cart_tree.get_children())
            self.lbl_total.config(text="الإجمالي: 0.00 SDG")
            self.all_drugs = dm.get_all_active_drugs()
            self.drug_combo['values'] = [f"{d['barcode'] or ''} - {d['name']} | {d['price']} SDG" for d in self.all_drugs]
            self.update_alert_banner()
        else: messagebox.showerror("فشل البيع", msg)

    def setup_inventory_tab(self, back_function=None):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        t_f = tb.Frame(frame); t_f.pack(fill="x", pady=8)
        tb.Button(t_f, text="➕ إضافة دواء", bootstyle="success", command=self.add_drug_dialog).pack(side="left", padx=4)
        tb.Button(t_f, text="✎ تعديل", bootstyle="info", command=self.edit_drug_dialog).pack(side="left", padx=4)
        tb.Button(t_f, text="🗑 حذف", bootstyle="danger", command=self.delete_drug).pack(side="left", padx=4)

        cols = ("ID","Name","Barcode","Cost","Price","Qty","Units","Ctrl","Expiry")
        self.inv_tree = tb.Treeview(frame, columns=cols, show="headings", bootstyle="primary")
        heads = {"ID":"#","Name":"الدواء","Barcode":"الباركود","Cost":"شراء","Price":"بيع", "Qty":"الكمية","Units":"شرائط","Ctrl":"مراقب","Expiry":"الصلاحية"}
        for c in cols: self.inv_tree.heading(c, text=heads[c])
        self.inv_tree.pack(fill="both", expand=True)
        self.refresh_inv()

    def refresh_inv(self):
        self.inv_tree.delete(*self.inv_tree.get_children())
        for d in dm.get_all_active_drugs():
            self.inv_tree.insert("", "end", values=(d['drug_id'], d['name'], d['barcode'], d['cost_price'], d['price'], format_qty_smart(d['quantity'], d['units_per_box']), d['units_per_box'], "نعم" if d['is_controlled'] else "لا", d['expiry_date']))

    def _drug_form(self, title, iv=None):
        dlg = tb.Toplevel(self.root); dlg.title(title); dlg.geometry("450x550"); dlg.grab_set()
        frame = tb.Frame(dlg, padding=20); frame.pack(fill="both", expand=True)
        entries = {}; iv = iv or {}
        def row(lbl, key, default=""):
            f = tb.Frame(frame); f.pack(fill="x", pady=4); tb.Label(f, text=lbl, width=20).pack(side="left")
            e = tb.Entry(f); e.insert(0, str(default)); e.pack(side="left", fill="x", expand=True); entries[key] = e
        row("اسم الدواء", "name", iv.get('name','')); row("الباركود", "barcode", iv.get('barcode',''))
        row("سعر الشراء", "cost", iv.get('cost_price','')); row("سعر البيع", "price", iv.get('price',''))
        row("الكمية", "qty", iv.get('quantity','')); row("الشرائط/العلبة", "units", iv.get('units_per_box', 1))
        row("الصلاحية (YYYY-MM-DD)", "expiry", iv.get('expiry_date',''))
        ctrl_var = tk.IntVar(value=int(iv.get('is_controlled', 0)))
        tb.Checkbutton(frame, text="دواء مراقب", variable=ctrl_var).pack(pady=10)
        res = [None]
        def save():
            try:
                datetime.strptime(entries['expiry'].get().strip(), "%Y-%m-%d")
                res[0] = {'name': entries['name'].get(), 'barcode': entries['barcode'].get(), 'cost': entries['cost'].get(), 'price': entries['price'].get(), 'qty': entries['qty'].get(), 'units': entries['units'].get(), 'expiry': entries['expiry'].get(), 'controlled': ctrl_var.get()}
                dlg.destroy()
            except ValueError: messagebox.showerror("خطأ", "التاريخ غير صحيح", parent=dlg)
        tb.Button(frame, text="حفظ", command=save).pack(pady=15)
        dlg.wait_window(); return res[0]

    def add_drug_dialog(self):
        data = self._drug_form("إضافة دواء")
        if data:
            ok, msg = dm.add_drug(data['name'], data['barcode'], float(data['cost']), float(data['price']), float(data['qty']), int(data['units']), data['controlled'], data['expiry'], "", "")
            if ok: self.refresh_inv(); messagebox.showinfo("تم", "تمت الإضافة")
            else: messagebox.showerror("خطأ", msg)

    def edit_drug_dialog(self):
        sel = self.inv_tree.selection()
        if not sel: return
        did = self.inv_tree.item(sel)['values'][0]
        full = dm.get_drug_by_id(did)
        data = self._drug_form("تعديل", dict(full))
        if data:
            ok, msg = dm.update_drug(did, data['name'], data['barcode'], float(data['cost']), float(data['price']), float(data['qty']), int(data['units']), data['controlled'], data['expiry'], "", "")
            if ok: self.refresh_inv()
            else: messagebox.showerror("خطأ", msg)

    def delete_drug(self):
        sel = self.inv_tree.selection()
        if sel and messagebox.askyesno("حذف", "تأكيد الحذف؟"): dm.delete_drug(self.inv_tree.item(sel)['values'][0]); self.refresh_inv()

    def setup_reports_tab(self, back_function=None):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        self.rep_tree = tb.Treeview(frame, columns=("Inv", "Date", "Drug", "Qty", "Total", "Payment"), show="headings")
        for c in ("Inv", "Date", "Drug", "Qty", "Total", "Payment"): self.rep_tree.heading(c, text=c)
        self.rep_tree.pack(fill="both", expand=True)
        for r in reports.get_sales_report_data():
            qty_str = f"{int(round(r['quantity_sold'] * (r['units_per_box'] or 1)))} شريط" if abs(r['quantity_sold'] - round(r['quantity_sold'])) > 0.001 else f"{int(r['quantity_sold'])} علبة"
            self.rep_tree.insert("", "end", values=(r['invoice_ref'], r['sale_date'], r['name'], qty_str, r['total_amount'], r['payment_method']))

    def setup_debts_tab(self, back_function=None):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        tb.Label(frame, text="الديون تحت التطوير").pack()

    def setup_alerts_tab(self, back_function=None):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        tb.Label(frame, text="التنبيهات تحت التطوير").pack()

    def setup_settings_tab(self):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        tb.Label(frame, text="الإعدادات تحت التطوير").pack()

    def setup_controlled_report_tab(self, back_function=None):
        self.clear_frame(); self.draw_header(back_cmd=self.show_admin_dashboard)
        frame = tb.Frame(self.root, padding=15); frame.pack(fill="both", expand=True)
        tb.Label(frame, text="الأدوية المراقبة تحت التطوير").pack()

if __name__ == "__main__":
    PharmacyApp()