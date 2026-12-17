
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timezone, timedelta

from database import connect_db
from security import hash_password


def update_user_online_status(username, online_status):
    connection = None
    try:
        connection = connect_db()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE `user` SET is_online=%s WHERE user_name=%s",
            (online_status, username)
        )
        connection.commit()
    except Exception as error:
        print("Online status error:", error)
    finally:
        if connection:
            connection.close()


def show_admin_dashboard(root, username, show_login_callback,
                         review_admin_signups=None):

    win = tk.Toplevel(root)
    win.title("Nepal Ride - Admin Dashboard")
    win.geometry("1450x850")
    win.minsize(1100, 700)
    win.configure(bg="#252525")

    BG = "#252525"
    PANEL = "#303030"
    SIDEBAR = "#202020"
    WHITE = "#F5F5F5"
    MUTED = "#BDBDBD"
    BLUE = "#2878B8"
    GREEN = "#198754"
    RED = "#C94444"
    GOLD = "#D5A323"

    # ---------------- STYLE ----------------

    style = ttk.Style(win)

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        background="#292929",
        foreground=WHITE,
        fieldbackground="#292929",
        rowheight=27,
        font=("Arial", 10)
    )

    style.configure(
        "Treeview.Heading",
        background="#555A63",
        foreground=WHITE,
        font=("Arial", 10, "bold")
    )

    style.map(
        "Treeview",
        background=[("selected", BLUE)],
        foreground=[("selected", WHITE)]
    )

    # ---------------- MAIN LAYOUT ----------------

    sidebar = tk.Frame(win, bg=SIDEBAR, width=245)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    main = tk.Frame(win, bg=BG)
    main.pack(side="right", fill="both", expand=True)

    top = tk.Frame(main, bg=PANEL, height=78)
    top.pack(fill="x")
    top.pack_propagate(False)

    tk.Label(
        top,
        text="Admin Dashboard",
        bg=PANEL,
        fg=WHITE,
        font=("Georgia", 24)
    ).pack(side="left", padx=25, pady=15)

    tk.Label(
        top,
        text=f"Welcome, {username}",
        bg=PANEL,
        fg=WHITE,
        font=("Georgia", 13, "bold")
    ).pack(side="right", padx=25)

    tabs = tk.Frame(main, bg="#262626")
    tabs.pack(fill="x")

    body = tk.Frame(main, bg=BG)
    body.pack(fill="both", expand=True, padx=15, pady=15)

    # ---------------- SIDEBAR HEADER ----------------

    tk.Label(
        sidebar,
        text="🚕",
        bg=SIDEBAR,
        fg=GOLD,
        font=("Arial", 34)
    ).pack(pady=(20, 2))

    tk.Label(
        sidebar,
        text="NEPAL RIDE",
        bg=SIDEBAR,
        fg=WHITE,
        font=("Arial", 16, "bold")
    ).pack()

    tk.Label(
        sidebar,
        text="ADMIN PANEL",
        bg=SIDEBAR,
        fg=MUTED,
        font=("Arial", 10)
    ).pack(pady=(2, 15))

    clock = tk.Label(
        sidebar,
        text="",
        bg=SIDEBAR,
        fg=WHITE,
        font=("Arial", 12)
    )
    clock.pack(pady=(0, 14))

    def tick():
        if not win.winfo_exists():
            return

        nepal_time = datetime.now(
            timezone(timedelta(hours=5, minutes=45))
        )

        clock.config(text=nepal_time.strftime("%I:%M:%S %p"))
        win.after(1000, tick)

    tick()

    # ---------------- DATABASE FUNCTIONS ----------------

    def tables():
        connection = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute("SHOW TABLES")
            return {str(row[0]).lower() for row in cursor.fetchall()}
        except Exception as error:
            messagebox.showerror(
                "Database Error", str(error), parent=win
            )
            return set()
        finally:
            if connection:
                connection.close()

    def cols(table):
        allowed = {
            "user", "booking", "payment", "vehicle"
        }

        if table not in allowed:
            return []

        connection = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute(f"SHOW COLUMNS FROM `{table}`")
            return [row[0] for row in cursor.fetchall()]
        except Exception as error:
            print("Column error:", error)
            return []
        finally:
            if connection:
                connection.close()

    def query(sql, params=(), fetch=True):
        connection = None
        try:
            connection = connect_db()

            if connection is None:
                raise Exception("Database connection failed!")

            cursor = connection.cursor()
            cursor.execute(sql, params)

            if fetch:
                return cursor.fetchall()

            connection.commit()
            return True

        except Exception as error:
            messagebox.showerror(
                "Database Error", str(error), parent=win
            )
            return None
        finally:
            if connection:
                connection.close()

    def get_count(table, where=None, params=()):
        if table not in tables():
            return 0

        sql = f"SELECT COUNT(*) FROM `{table}`"

        if where:
            sql += " WHERE " + where

        result = query(sql, params)
        return result[0][0] if result else 0

    def revenue():
        if "payment" not in tables():
            return 0

        payment_columns = cols("payment")

        amount_column = next(
            (
                c for c in (
                    "amount", "total_amount",
                    "payment_amount", "fare"
                )
                if c in payment_columns
            ),
            None
        )

        if not amount_column:
            return 0

        result = query(
            f"SELECT COALESCE(SUM(`{amount_column}`),0) "
            "FROM `payment`"
        )

        return result[0][0] if result else 0

    def clear():
        for widget in body.winfo_children():
            widget.destroy()

    def header(title, subtitle=""):
        tk.Label(
            body,
            text=title,
            bg=BG,
            fg=WHITE,
            font=("Arial", 22, "bold")
        ).pack(anchor="w", pady=(0, 3))

        if subtitle:
            tk.Label(
                body,
                text=subtitle,
                bg=BG,
                fg=MUTED,
                font=("Arial", 10)
            ).pack(anchor="w", pady=(0, 12))

    def display_value(value):
        if value is None or value == "":
            return "Not calculated"
        return str(value)

    def money(value):
        try:
            return f"Rs. {float(value):,.2f}"
        except (ValueError, TypeError):
            return "Not calculated"

    # ---------------- FARE SETTINGS ----------------

    def create_settings_table():
        result = query("""
            CREATE TABLE IF NOT EXISTS system_settings (
                setting_key VARCHAR(100) PRIMARY KEY,
                setting_value VARCHAR(255) NOT NULL
            )
        """, fetch=False)

        if result:
            query("""
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES ('fare_per_km', '100')
                ON DUPLICATE KEY UPDATE
                setting_key=setting_key
            """, fetch=False)

        return result

    def get_fare_rate():
        create_settings_table()

        result = query(
            "SELECT setting_value FROM system_settings "
            "WHERE setting_key='fare_per_km'"
        )

        try:
            return float(result[0][0]) if result else 100.0
        except (ValueError, TypeError, IndexError):
            return 100.0

    def save_fare_rate(rate):
        create_settings_table()

        return query("""
            INSERT INTO system_settings
            (setting_key, setting_value)
            VALUES ('fare_per_km', %s)
            ON DUPLICATE KEY UPDATE
            setting_value=%s
        """, (str(rate), str(rate)), fetch=False)

    def fare_discount_page():
        clear()

        header(
            "Fare & Discount Management",
            "Manage fare per kilometre and booking discounts."
        )

        if "booking" not in tables():
            tk.Label(
                body,
                text="Booking table not found.",
                bg=BG,
                fg=RED
            ).pack()
            return

        booking_columns = cols("booking")

        if "booking_id" not in booking_columns:
            tk.Label(
                body,
                text="Booking ID column not found.",
                bg=BG,
                fg=RED
            ).pack()
            return

        settings_panel = tk.Frame(body, bg=PANEL)
        settings_panel.pack(fill="x", pady=8)

        tk.Label(
            settings_panel,
            text="FARE SETTINGS",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 14, "bold")
        ).pack(anchor="w", padx=12, pady=8)

        fare_rate_var = tk.StringVar(
            value=str(get_fare_rate())
        )

        tk.Label(
            settings_panel,
            text="Fare per KM (Rs.):",
            bg=PANEL,
            fg=WHITE
        ).pack(side="left", padx=12, pady=10)

        tk.Entry(
            settings_panel,
            textvariable=fare_rate_var,
            width=15
        ).pack(side="left", padx=5)

        def update_rate():
            try:
                rate = float(fare_rate_var.get())

                if rate <= 0:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid Fare",
                    "Enter a valid fare greater than zero.",
                    parent=win
                )
                return

            if save_fare_rate(rate):
                messagebox.showinfo(
                    "Fare Updated",
                    f"Fare per KM updated to Rs. {rate:.2f}",
                    parent=win
                )

        tk.Button(
            settings_panel,
            text="Save Fare Rate",
            command=update_rate,
            bg=GREEN,
            fg=WHITE,
            relief="flat",
            padx=12,
            pady=6
        ).pack(side="left", padx=10)

        required_columns = [
            "distance_km",
            "fare",
            "discount_percent",
            "discount_amount",
            "final_fare"
        ]

        missing = [
            column for column in required_columns
            if column not in booking_columns
        ]

        if "distance_km" not in booking_columns:
            tk.Label(
                body,
                text="Your booking table needs a distance_km column.",
                bg=BG,
                fg=RED
            ).pack(pady=10)
            return

        if "fare" not in booking_columns:
            tk.Label(
                body,
                text="Your booking table needs a fare column.",
                bg=BG,
                fg=RED
            ).pack(pady=10)
            return

        if missing:
            tk.Label(
                body,
                text="Missing booking columns: " + ", ".join(missing),
                bg=BG,
                fg=RED,
                wraplength=800
            ).pack(anchor="w", pady=8)

            tk.Label(
                body,
                text=(
                    "Add the missing columns in MySQL Workbench "
                    "before using discount management."
                ),
                bg=BG,
                fg=MUTED
            ).pack(anchor="w")

            return

        discount_panel = tk.Frame(body, bg=PANEL)
        discount_panel.pack(fill="x", pady=8)

        tk.Label(
            discount_panel,
            text="BOOKING DISCOUNT",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 13, "bold")
        ).pack(anchor="w", padx=12, pady=8)

        discount_var = tk.StringVar(value="0")

        tk.Label(
            discount_panel,
            text="Discount percentage (%):",
            bg=PANEL,
            fg=WHITE
        ).pack(side="left", padx=12, pady=10)

        tk.Entry(
            discount_panel,
            textvariable=discount_var,
            width=12
        ).pack(side="left", padx=5)

        table_frame = tk.Frame(body, bg=BG)
        table_frame.pack(fill="both", expand=True, pady=8)

        view_columns = [
            c for c in (
                "booking_id",
                "pickup_location",
                "destination",
                "distance_km",
                "estimated_minutes",
                "fare",
                "discount_percent",
                "discount_amount",
                "final_fare",
                "status"
            )
            if c in booking_columns
        ]

        tree = ttk.Treeview(
            table_frame,
            columns=view_columns,
            show="headings"
        )

        sy = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=tree.yview
        )

        sx = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set
        )

        for column in view_columns:
            tree.heading(
                column,
                text=column.replace("_", " ").title()
            )
            tree.column(
                column,
                width=135,
                minwidth=100,
                anchor="center"
            )

        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        def load_bookings():
            for item in tree.get_children():
                tree.delete(item)

            rows = query(
                "SELECT * FROM booking ORDER BY booking_id DESC"
            ) or []

            for row in rows:
                values = [
                    display_value(row[booking_columns.index(c)])
                    for c in view_columns
                ]
                tree.insert("", "end", values=values)

        def apply_discount():
            selection = tree.selection()

            if not selection:
                messagebox.showwarning(
                    "Select Booking",
                    "Select a booking first.",
                    parent=win
                )
                return

            try:
                percentage = float(discount_var.get())

                if percentage < 0 or percentage > 100:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid Discount",
                    "Discount must be between 0 and 100.",
                    parent=win
                )
                return

            selected_values = tree.item(
                selection[0], "values"
            )

            booking_id = selected_values[
                view_columns.index("booking_id")
            ]

            result = query(
                "SELECT * FROM booking WHERE booking_id=%s",
                (booking_id,)
            )

            if not result:
                return

            row = result[0]

            try:
                distance = float(
                    row[booking_columns.index("distance_km")]
                )

                if distance < 0:
                    raise ValueError

            except (ValueError, TypeError):
                messagebox.showerror(
                    "Distance Error",
                    "This booking does not have a valid distance.",
                    parent=win
                )
                return

            base_fare = distance * get_fare_rate()
            discount_amount = base_fare * percentage / 100
            final_fare = base_fare - discount_amount

            update_values = {
                "fare": round(base_fare, 2),
                "discount_percent": round(percentage, 2),
                "discount_amount": round(discount_amount, 2),
                "final_fare": round(final_fare, 2)
            }

            available = [
                c for c in update_values
                if c in booking_columns
            ]

            assignments = ", ".join(
                f"`{c}`=%s" for c in available
            )

            success = query(
                f"UPDATE booking SET {assignments} "
                "WHERE booking_id=%s",
                tuple(update_values[c] for c in available)
                + (booking_id,),
                fetch=False
            )

            if success:
                messagebox.showinfo(
                    "Fare Updated",
                    f"Distance: {distance:.2f} KM\n"
                    f"Fare: {money(base_fare)}\n"
                    f"Discount: {percentage:.2f}%\n"
                    f"Discount Amount: {money(discount_amount)}\n"
                    f"Final Fare: {money(final_fare)}",
                    parent=win
                )
                load_bookings()

        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill="x", pady=8)

        tk.Button(
            buttons,
            text="Apply Discount",
            command=apply_discount,
            bg=GREEN,
            fg=WHITE,
            relief="flat",
            padx=15,
            pady=8
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="Refresh",
            command=load_bookings,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=15,
            pady=8
        ).pack(side="left", padx=5)

        load_bookings()

    # ---------------- DETAILS WINDOW ----------------

    def show_details(columns, values, title):
        if values is None:
            return

        detail = tk.Toplevel(win)
        detail.title(title)
        detail.geometry("600x650")
        detail.configure(bg=PANEL)

        tk.Label(
            detail,
            text=title,
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 18, "bold")
        ).pack(pady=15)

        outer = tk.Frame(detail, bg=PANEL)
        outer.pack(fill="both", expand=True, padx=20)

        canvas = tk.Canvas(
            outer, bg=PANEL, highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            outer, orient="vertical", command=canvas.yview
        )

        inner = tk.Frame(canvas, bg=PANEL)

        inner.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for column, value in zip(columns, values):
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill="x", pady=6)

            tk.Label(
                row,
                text=column.replace("_", " ").title() + ":",
                width=20,
                anchor="w",
                bg=PANEL,
                fg=WHITE,
                font=("Arial", 10, "bold")
            ).pack(side="left")

            tk.Label(
                row,
                text=display_value(value),
                anchor="w",
                wraplength=320,
                bg=PANEL,
                fg=MUTED,
                font=("Arial", 10)
            ).pack(side="left", fill="x", expand=True)

        tk.Button(
            detail,
            text="Close",
            command=detail.destroy,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=18
        ).pack(pady=12)

    # ---------------- GENERAL TABLE PAGE ----------------

    def tree_page(title, table, where=None, params=(),
                  extra_buttons=None, clear_first=True):

        if clear_first:
            clear()

        header(
            title,
            "Select a record. Double-click to view full details."
        )

        if table not in tables():
            tk.Label(
                body,
                text=f"Table '{table}' is not available.",
                bg=BG,
                fg=RED
            ).pack(pady=25)
            return

        columns = cols(table)

        if not columns:
            tk.Label(
                body,
                text="No columns found.",
                bg=BG,
                fg=RED
            ).pack()
            return

        sql = f"SELECT * FROM `{table}`"

        if where:
            sql += " WHERE " + where

        rows = query(sql, params) or []

        frame = tk.Frame(body, bg=BG)
        frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            frame, columns=columns, show="headings"
        )

        sy = ttk.Scrollbar(
            frame, orient="vertical", command=tree.yview
        )

        sx = ttk.Scrollbar(
            frame, orient="horizontal", command=tree.xview
        )

        tree.configure(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set
        )

        for column in columns:
            tree.heading(
                column,
                text=column.replace("_", " ").title()
            )
            tree.column(
                column,
                width=140,
                minwidth=95,
                anchor="center"
            )

        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")

        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        for row in rows:
            tree.insert(
                "", "end",
                values=[display_value(value) for value in row]
            )

        def selected():
            selection = tree.selection()
            return (
                tree.item(selection[0], "values")
                if selection else None
            )

        tree.bind(
            "<Double-1>",
            lambda event: show_details(
                columns, selected(), title + " Details"
            ) if selected() else None
        )

        bar = tk.Frame(body, bg=BG)
        bar.pack(fill="x", pady=8)

        tk.Button(
            bar,
            text="View Details",
            command=lambda: (
                show_details(columns, selected(), title + " Details")
                if selected()
                else messagebox.showwarning(
                    "Select", "Select a record first.", parent=win
                )
            ),
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=12,
            pady=7
        ).pack(side="left", padx=(0, 6))

        if extra_buttons:
            for label, command, color in extra_buttons:
                tk.Button(
                    bar,
                    text=label,
                    command=lambda cmd=command: cmd(selected()),
                    bg=color,
                    fg=WHITE,
                    relief="flat",
                    padx=12,
                    pady=7
                ).pack(side="left", padx=5)

        return tree

    # ---------------- ADD CUSTOMER / DRIVER ----------------

    def open_form(title, table, role=None, existing=None):
        table_columns = cols(table)

        if not table_columns:
            messagebox.showerror(
                "Missing Table",
                f"Cannot find columns for {table}.",
                parent=win
            )
            return

        form = tk.Toplevel(win)
        form.title(title)
        form.geometry("570x700")
        form.configure(bg=PANEL)

        tk.Label(
            form,
            text=title,
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 18, "bold")
        ).pack(pady=15)

        wrap = tk.Frame(form, bg=PANEL)
        wrap.pack(fill="both", expand=True, padx=22)

        canvas = tk.Canvas(
            wrap, bg=PANEL, highlightthickness=0
        )

        scroll = ttk.Scrollbar(
            wrap, orient="vertical", command=canvas.yview
        )

        fields = tk.Frame(canvas, bg=PANEL)

        fields.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window((0, 0), window=fields, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        skip = {
            "id", "user_id", "customer_id", "driver_id",
            "booking_id", "payment_id", "vehicle_id",
            "password_hash", "salt", "is_online", "last_login"
        }

        inputs = {}

        choice_options = {
            "gender": ["Male", "Female", "Other"],
            "vehicle_type": ["Standard", "Premium", "XL"],
            "vehicle_status": [
                "Available", "Unavailable", "Maintenance"
            ],
            "payment_method": ["Cash", "Online", "Card", "Wallet"],
            "payment_status": ["Pending", "Paid", "Refunded"],
            "status": ["Pending", "Accepted", "Completed", "Cancelled"]
        }

        for column in table_columns:
            if column in skip or column == "role":
                continue

            tk.Label(
                fields,
                text=column.replace("_", " ").title(),
                bg=PANEL,
                fg=WHITE,
                font=("Arial", 10, "bold")
            ).pack(anchor="w", pady=(7, 2))

            current_value = ""

            if existing:
                current_value = str(
                    existing[table_columns.index(column)] or ""
                )

            if column in choice_options:
                var = tk.StringVar(
                    value=current_value or choice_options[column][0]
                )

                widget = ttk.Combobox(
                    fields,
                    textvariable=var,
                    values=choice_options[column],
                    state="readonly",
                    width=42
                )

                widget.pack(anchor="w", fill="x", pady=2)
                inputs[column] = var

            else:
                entry = tk.Entry(
                    fields,
                    width=45,
                    font=("Arial", 10),
                    bg="#1F1F1F",
                    fg=WHITE,
                    insertbackground=WHITE
                )

                entry.pack(anchor="w", fill="x", pady=2)

                if existing:
                    entry.insert(0, current_value)

                inputs[column] = entry

        if table == "user" and not existing:
            tk.Label(
                fields,
                text="Temporary password (required)",
                bg=PANEL,
                fg=WHITE,
                font=("Arial", 10, "bold")
            ).pack(anchor="w", pady=(7, 2))

            password_entry = tk.Entry(
                fields,
                show="*",
                width=45,
                bg="#1F1F1F",
                fg=WHITE,
                insertbackground=WHITE
            )

            password_entry.pack(fill="x")
            inputs["__password"] = password_entry

        def save():
            values = {}

            for column, widget in inputs.items():
                if column == "__password":
                    continue

                value = widget.get().strip()

                if value != "":
                    values[column] = value

            if role and "role" in table_columns:
                values["role"] = role

            if table == "user" and not existing:
                password = inputs["__password"].get()

                if not password:
                    messagebox.showerror(
                        "Validation", "Enter a password.", parent=form
                    )
                    return

                password_hash, salt = hash_password(password)

                if "password_hash" in table_columns:
                    values["password_hash"] = password_hash

                if "salt" in table_columns:
                    values["salt"] = salt

            if not values:
                messagebox.showwarning(
                    "Validation", "Enter details first.", parent=form
                )
                return

            if existing:
                key = next(
                    (
                        c for c in ("user_id", "id", "vehicle_id")
                        if c in table_columns
                    ),
                    None
                )

                if not key:
                    messagebox.showerror(
                        "Update",
                        "Cannot identify record ID column.",
                        parent=form
                    )
                    return

                key_value = existing[table_columns.index(key)]

                assignments = ", ".join(
                    f"`{column}`=%s" for column in values
                )

                result = query(
                    f"UPDATE `{table}` SET {assignments} "
                    f"WHERE `{key}`=%s",
                    tuple(values.values()) + (key_value,),
                    fetch=False
                )

            else:
                keys = list(values)
                placeholders = ",".join(["%s"] * len(keys))

                result = query(
                    f"INSERT INTO `{table}` "
                    f"({','.join(f'`{key}`' for key in keys)}) "
                    f"VALUES ({placeholders})",
                    tuple(values[key] for key in keys),
                    fetch=False
                )

            if result:
                messagebox.showinfo(
                    "Saved", "Record saved successfully.", parent=form
                )
                form.destroy()

                if table == "user" and role:
                    record_page()

        tk.Button(
            form,
            text="Save Details",
            command=save,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=18,
            pady=9
        ).pack(pady=15)

    def add_customer():
        open_form("Add Customer", "user", "customer")

    def add_driver():
        open_form("Add Driver", "user", "driver")

    # ---------------- ASSIGN DRIVER ----------------

    def assign_drivers():
        clear()

        header(
            "Assign Driver",
            "Select a pending booking and assign a driver."
        )

        if "booking" not in tables():
            tk.Label(
                body,
                text="Booking table not found.",
                bg=BG,
                fg=RED
            ).pack()
            return

        booking_columns = cols("booking")

        required = {
            "booking_id", "customer_id", "driver_id", "status"
        }

        if not required.issubset(set(booking_columns)):
            tk.Label(
                body,
                text="Booking table requires booking_id, customer_id, driver_id and status.",
                bg=BG,
                fg=RED
            ).pack()
            return

        panel = tk.Frame(body, bg=PANEL)
        panel.pack(fill="x", pady=(0, 12), padx=15)

        tk.Label(
            panel,
            text="BOOKING ASSIGNMENT",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 15, "bold")
        ).pack(anchor="w", pady=10, padx=10)

        booking_var = tk.StringVar()
        driver_var = tk.StringVar()

        booking_combo = ttk.Combobox(
            panel,
            textvariable=booking_var,
            state="readonly",
            width=70
        )
        booking_combo.pack(anchor="w", padx=10, pady=5)

        driver_combo = ttk.Combobox(
            panel,
            textvariable=driver_var,
            state="readonly",
            width=55
        )
        driver_combo.pack(anchor="w", padx=10, pady=5)

        detail_label = tk.Label(
            panel,
            text="Select a booking.",
            bg=PANEL,
            fg=MUTED,
            justify="left"
        )
        detail_label.pack(anchor="w", padx=10, pady=8)

        booking_rows = []
        driver_rows = []
        user_columns = cols("user")

        def update_booking(event=None):
            index = booking_combo.current()

            if index < 0 or index >= len(booking_rows):
                return

            row = booking_rows[index]
            details = []

            detail_columns = [
                "booking_id", "customer_id",
                "pickup_location", "destination",
                "booking_date", "booking_time",
                "distance_km", "estimated_minutes",
                "fare", "discount_percent",
                "discount_amount", "final_fare", "status"
            ]

            for column in detail_columns:
                if column in booking_columns:
                    value = row[booking_columns.index(column)]

                    if column == "distance_km" and value is not None:
                        value = f"{value} km"

                    elif column == "estimated_minutes" and value is not None:
                        value = f"{value} minutes"

                    elif column in (
                        "fare", "discount_amount", "final_fare"
                    ) and value is not None:
                        value = money(value)

                    details.append(
                        f"{column.replace('_', ' ').title()}: "
                        f"{display_value(value)}"
                    )

            detail_label.config(text="\n".join(details))

        def load_bookings():
            nonlocal booking_rows

            booking_rows = query(
                "SELECT * FROM booking "
                "WHERE driver_id IS NULL "
                "AND LOWER(status)='pending' "
                "ORDER BY booking_id DESC"
            ) or []

            options = []

            for row in booking_rows:
                bid = row[booking_columns.index("booking_id")]

                pickup = (
                    row[booking_columns.index("pickup_location")]
                    if "pickup_location" in booking_columns else ""
                )

                destination = (
                    row[booking_columns.index("destination")]
                    if "destination" in booking_columns else ""
                )

                options.append(f"{bid} | {pickup} → {destination}")

            booking_combo["values"] = options

            if options:
                booking_combo.current(0)
                update_booking()
            else:
                detail_label.config(
                    text="No pending unassigned bookings."
                )

        def load_drivers():
            nonlocal driver_rows

            driver_rows = query(
                "SELECT * FROM `user` WHERE LOWER(role)='driver'"
            ) or []

            options = []

            id_column = next(
                (c for c in ("user_id", "id") if c in user_columns),
                None
            )

            for row in driver_rows:
                driver_id = (
                    row[user_columns.index(id_column)]
                    if id_column else "?"
                )

                name_column = (
                    "full_name"
                    if "full_name" in user_columns
                    else "user_name"
                )

                name = (
                    row[user_columns.index(name_column)]
                    if name_column in user_columns
                    else driver_id
                )

                online = (
                    row[user_columns.index("is_online")]
                    if "is_online" in user_columns
                    else None
                )

                label = f"{driver_id} | {name}"

                if str(online).lower() in ("1", "true", "yes"):
                    label += " | Online"

                options.append(label)

            driver_combo["values"] = options

            if options:
                driver_combo.current(0)

        def assign():
            booking_index = booking_combo.current()
            driver_index = driver_combo.current()

            if booking_index < 0 or driver_index < 0:
                messagebox.showwarning(
                    "Select",
                    "Choose a booking and driver.",
                    parent=win
                )
                return

            id_column = next(
                (c for c in ("user_id", "id") if c in user_columns),
                None
            )

            if not id_column:
                messagebox.showerror(
                    "Driver", "Driver ID column not found.", parent=win
                )
                return

            driver_id = driver_rows[driver_index][
                user_columns.index(id_column)
            ]

            booking_id = booking_rows[booking_index][
                booking_columns.index("booking_id")
            ]

            result = query(
                "UPDATE booking SET driver_id=%s, status='Accepted' "
                "WHERE booking_id=%s AND driver_id IS NULL "
                "AND LOWER(status)='pending'",
                (driver_id, booking_id),
                fetch=False
            )

            if result:
                messagebox.showinfo(
                    "Assigned",
                    "Driver assigned successfully.",
                    parent=win
                )
                load_bookings()
                home()

        buttons = tk.Frame(panel, bg=PANEL)
        buttons.pack(anchor="w", padx=10, pady=10)

        tk.Button(
            buttons,
            text="Load Drivers",
            command=load_drivers,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=12,
            pady=7
        ).pack(side="left", padx=4)

        tk.Button(
            buttons,
            text="Assign Driver",
            command=assign,
            bg=GREEN,
            fg=WHITE,
            relief="flat",
            padx=12,
            pady=7
        ).pack(side="left", padx=4)

        booking_combo.bind(
            "<<ComboboxSelected>>", update_booking
        )

        load_bookings()
        load_drivers()

    # ---------------- MANAGE ORDERS ----------------

    def manage_orders():
        clear()

        header(
            "Manage Orders",
            "View bookings and update their order status."
        )

        if "booking" not in tables():
            tk.Label(
                body,
                text="Booking table not found.",
                bg=BG,
                fg=RED
            ).pack(pady=20)
            return

        booking_columns = cols("booking")

        if (
            "booking_id" not in booking_columns
            or "status" not in booking_columns
        ):
            tk.Label(
                body,
                text="Booking table must contain booking_id and status.",
                bg=BG,
                fg=RED
            ).pack(pady=20)
            return

        control = tk.Frame(body, bg=PANEL)
        control.pack(fill="x", padx=10, pady=(0, 10))

        tk.Label(
            control,
            text="Order Status:",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=(10, 6), pady=10)

        status_var = tk.StringVar(value="Pending")

        status_combo = ttk.Combobox(
            control,
            textvariable=status_var,
            values=["Pending", "Accepted", "Completed", "Cancelled"],
            state="readonly",
            width=18
        )
        status_combo.pack(side="left", padx=5, pady=10)

        table_frame = tk.Frame(body, bg=BG)
        table_frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            table_frame,
            columns=booking_columns,
            show="headings"
        )

        y_scroll = ttk.Scrollbar(
            table_frame, orient="vertical", command=tree.yview
        )

        x_scroll = ttk.Scrollbar(
            table_frame, orient="horizontal", command=tree.xview
        )

        tree.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )

        for column in booking_columns:
            tree.heading(
                column,
                text=column.replace("_", " ").title()
            )
            tree.column(
                column,
                width=140,
                minwidth=95,
                anchor="center"
            )

        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        def load_orders():
            for item in tree.get_children():
                tree.delete(item)

            rows = query(
                "SELECT * FROM booking ORDER BY booking_id DESC"
            ) or []

            for row in rows:
                tree.insert(
                    "", "end",
                    values=[display_value(value) for value in row]
                )

        def selected_order():
            selection = tree.selection()

            if not selection:
                messagebox.showwarning(
                    "Select Order",
                    "Please select a booking first.",
                    parent=win
                )
                return None

            return tree.item(selection[0], "values")

        def update_status():
            row = selected_order()

            if row is None:
                return

            booking_id = row[
                booking_columns.index("booking_id")
            ]

            new_status = status_var.get()

            result = query(
                "UPDATE booking SET status=%s WHERE booking_id=%s",
                (new_status, booking_id),
                fetch=False
            )

            if result:
                messagebox.showinfo(
                    "Order Updated",
                    f"Booking #{booking_id} status changed to {new_status}.",
                    parent=win
                )
                load_orders()

        def cancel_order():
            row = selected_order()

            if row is None:
                return

            booking_id = row[
                booking_columns.index("booking_id")
            ]

            if not messagebox.askyesno(
                "Cancel Order",
                f"Cancel booking #{booking_id}?",
                parent=win
            ):
                return

            result = query(
                "UPDATE booking SET status='Cancelled' "
                "WHERE booking_id=%s",
                (booking_id,),
                fetch=False
            )

            if result:
                status_var.set("Cancelled")

                messagebox.showinfo(
                    "Order Cancelled",
                    f"Booking #{booking_id} has been cancelled.",
                    parent=win
                )
                load_orders()

        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill="x", pady=10)

        tk.Button(
            buttons,
            text="Update Status",
            command=update_status,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=14,
            pady=8
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="Cancel Order",
            command=cancel_order,
            bg=RED,
            fg=WHITE,
            relief="flat",
            padx=14,
            pady=8
        ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="Refresh",
            command=load_orders,
            bg="#555A63",
            fg=WHITE,
            relief="flat",
            padx=14,
            pady=8
        ).pack(side="left", padx=5)

        def on_select(event=None):
            row = selected_order()

            if row is not None:
                status_var.set(
                    str(row[booking_columns.index("status")]).title()
                )

        tree.bind("<<TreeviewSelect>>", on_select)

        tree.bind(
            "<Double-1>",
            lambda event: (
                show_details(
                    booking_columns,
                    selected_order(),
                    "Booking Details"
                )
                if tree.selection() else None
            )
        )

        load_orders()

    # ---------------- PAYMENT / BILLING ----------------

    def payment_page():
        clear()

        header(
            "Payment / Billing",
            "View ride distance, estimated time, fare and payment details."
        )

        if "payment" not in tables():
            tk.Label(
                body,
                text="Payment table is missing.",
                bg=BG,
                fg=RED
            ).pack()
            return

        payment_columns = cols("payment")
        booking_columns = cols("booking")

        bookings = query(
            "SELECT booking_id FROM booking ORDER BY booking_id DESC"
        ) or []

        form = tk.Frame(body, bg=PANEL)
        form.pack(fill="x", padx=15, pady=10)

        booking_var = tk.StringVar()
        method_var = tk.StringVar(value="Cash")
        status_var = tk.StringVar(value="Paid")
        fare_var = tk.StringVar()
        discount_var = tk.StringVar(value="0")

        ride_detail_var = tk.StringVar(
            value="Select a booking to view ride details."
        )

        def field(label, widget, row, column):
            tk.Label(
                form,
                text=label,
                bg=PANEL,
                fg=WHITE
            ).grid(
                row=row,
                column=column,
                padx=8,
                pady=8,
                sticky="w"
            )

            widget.grid(
                row=row + 1,
                column=column,
                padx=8,
                pady=5,
                sticky="ew"
            )

        booking_combo = ttk.Combobox(
            form,
            textvariable=booking_var,
            values=[str(row[0]) for row in bookings],
            state="readonly",
            width=18
        )

        field("Booking ID", booking_combo, 0, 0)

        field(
            "Payment Method",
            ttk.Combobox(
                form,
                textvariable=method_var,
                values=["Cash", "Online", "Card", "Wallet"],
                state="readonly",
                width=18
            ),
            0, 1
        )

        field(
            "Payment Status",
            ttk.Combobox(
                form,
                textvariable=status_var,
                values=["Paid", "Pending", "Refunded"],
                state="readonly",
                width=18
            ),
            0, 2
        )

        field(
            "Fare (Rs.)",
            tk.Entry(form, textvariable=fare_var, width=18),
            0, 3
        )

        field(
            "Discount (Rs.)",
            tk.Entry(form, textvariable=discount_var, width=18),
            2, 0
        )

        tk.Label(
            form,
            textvariable=ride_detail_var,
            bg=PANEL,
            fg=MUTED,
            justify="left",
            anchor="w"
        ).grid(
            row=4,
            column=0,
            columnspan=4,
            padx=8,
            pady=8,
            sticky="w"
        )

        final_label = tk.Label(
            form,
            text="Final Amount: Rs. 0.00",
            bg=PANEL,
            fg=GOLD,
            font=("Arial", 11, "bold")
        )

        final_label.grid(
            row=5,
            column=0,
            columnspan=4,
            padx=8,
            pady=8
        )

        def calculate(*args):
            try:
                fare = float(fare_var.get() or 0)
                discount = float(discount_var.get() or 0)

                final_label.config(
                    text=f"Final Amount: {money(max(0, fare-discount))}"
                )
            except ValueError:
                final_label.config(
                    text="Enter valid fare and discount"
                )

        fare_var.trace_add("write", calculate)
        discount_var.trace_add("write", calculate)

        def load_booking_details(event=None):
            if not booking_var.get():
                return

            result = query(
                "SELECT * FROM booking WHERE booking_id=%s",
                (booking_var.get(),)
            )

            if not result:
                return

            row = result[0]

            def get_booking_value(column):
                if column in booking_columns:
                    return row[booking_columns.index(column)]
                return None

            distance = get_booking_value("distance_km")
            minutes = get_booking_value("estimated_minutes")
            fare = get_booking_value("fare")
            discount_amount = get_booking_value("discount_amount")
            final_fare = get_booking_value("final_fare")

            ride_detail_var.set(
                f"Distance: {display_value(distance)} KM     "
                f"Estimated Time: {display_value(minutes)} minutes\n"
                f"Fare: {money(fare)}     "
                f"Final Fare: {money(final_fare)}"
            )

            if final_fare is not None:
                fare_var.set(str(final_fare))
            elif fare is not None:
                fare_var.set(str(fare))

            if discount_amount is not None:
                discount_var.set(str(discount_amount))

        booking_combo.bind(
            "<<ComboboxSelected>>",
            load_booking_details
        )

        def save_payment():
            try:
                fare = float(fare_var.get())
                discount = float(discount_var.get() or 0)
            except ValueError:
                messagebox.showerror(
                    "Invalid",
                    "Fare and discount must be numbers.",
                    parent=win
                )
                return

            if not booking_var.get():
                messagebox.showwarning(
                    "Booking", "Select a booking.", parent=win
                )
                return

            if fare < 0 or discount < 0 or discount > fare:
                messagebox.showerror(
                    "Invalid",
                    "Discount must be between zero and fare.",
                    parent=win
                )
                return

            values = {
                "booking_id": int(booking_var.get()),
                "amount": round(fare - discount, 2),
                "payment_method": method_var.get(),
                "payment_status": status_var.get(),
                "payment_date": datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            }

            if "discount" in payment_columns:
                values["discount"] = round(discount, 2)

            keys = [
                key for key in values
                if key in payment_columns
            ]

            if "booking_id" not in keys or "amount" not in keys:
                messagebox.showerror(
                    "Schema",
                    "Payment table needs booking_id and amount columns.",
                    parent=win
                )
                return

            exists = query(
                "SELECT booking_id FROM payment WHERE booking_id=%s",
                (values["booking_id"],)
            )

            if exists:
                update_keys = [
                    key for key in keys if key != "booking_id"
                ]

                result = query(
                    "UPDATE payment SET "
                    + ", ".join(
                        f"`{key}`=%s" for key in update_keys
                    )
                    + " WHERE booking_id=%s",
                    tuple(values[key] for key in update_keys)
                    + (values["booking_id"],),
                    fetch=False
                )
            else:
                result = query(
                    "INSERT INTO payment ("
                    + ",".join(f"`{key}`" for key in keys)
                    + ") VALUES ("
                    + ",".join(["%s"] * len(keys))
                    + ")",
                    tuple(values[key] for key in keys),
                    fetch=False
                )

            if result:
                messagebox.showinfo(
                    "Payment", "Payment saved.", parent=win
                )
                payment_page()

        tk.Button(
            form,
            text="Save Payment",
            command=save_payment,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=15,
            pady=8
        ).grid(
            row=6,
            column=0,
            columnspan=2,
            pady=10
        )

        tree_page(
            "Billing History",
            "payment",
            clear_first=False
        )

    # ---------------- SYSTEM REPORT ----------------

    def reports():
        clear()

        header(
            "System Report",
            "Current totals from your database."
        )

        report_frame = tk.Frame(body, bg=PANEL)
        report_frame.pack(fill="x", padx=20, pady=20)

        report_data = [
            (
                "Customers",
                get_count("user", "LOWER(role)=%s", ("customer",))
            ),
            (
                "Drivers",
                get_count("user", "LOWER(role)=%s", ("driver",))
            ),
            ("Bookings", get_count("booking")),
            (
                "Pending",
                get_count("booking", "LOWER(status)=%s", ("pending",))
            ),
            (
                "Accepted",
                get_count("booking", "LOWER(status)=%s", ("accepted",))
            ),
            (
                "Completed",
                get_count("booking", "LOWER(status)=%s", ("completed",))
            ),
            (
                "Cancelled",
                get_count("booking", "LOWER(status)=%s", ("cancelled",))
            ),
            ("Total Revenue", money(revenue()))
        ]

        for label, value in report_data:
            row = tk.Frame(report_frame, bg=PANEL)
            row.pack(fill="x", pady=7)

            tk.Label(
                row,
                text=label,
                bg=PANEL,
                fg=WHITE,
                font=("Arial", 11)
            ).pack(side="left")

            tk.Label(
                row,
                text=str(value),
                bg=PANEL,
                fg=GOLD,
                font=("Arial", 11, "bold")
            ).pack(side="right")

    # ---------------- SEARCH ----------------

    def search_page():
        clear()

        header(
            "Search",
            "Search customers or drivers by any available user detail."
        )

        search_panel = tk.Frame(body, bg=PANEL)
        search_panel.pack(fill="x", pady=10)

        role_var = tk.StringVar(value="All")
        keyword_var = tk.StringVar()

        tk.Label(
            search_panel,
            text="Category",
            bg=PANEL,
            fg=WHITE
        ).grid(row=0, column=0, padx=10, pady=12)

        role_combo = ttk.Combobox(
            search_panel,
            textvariable=role_var,
            values=["All", "Customer", "Driver"],
            state="readonly",
            width=18
        )
        role_combo.grid(row=0, column=1, padx=10)

        tk.Label(
            search_panel,
            text="Search",
            bg=PANEL,
            fg=WHITE
        ).grid(row=0, column=2, padx=10)

        entry = tk.Entry(
            search_panel,
            textvariable=keyword_var,
            font=("Arial", 11),
            bg="#1F1F1F",
            fg=WHITE,
            insertbackground=WHITE,
            width=30
        )
        entry.grid(row=0, column=3, padx=10)

        result_frame = tk.Frame(body, bg=BG)
        result_frame.pack(fill="both", expand=True)

        def perform_search():
            for widget in result_frame.winfo_children():
                widget.destroy()

            if "user" not in tables():
                messagebox.showerror(
                    "Database", "User table not found.", parent=win
                )
                return

            user_columns = cols("user")

            if "role" not in user_columns:
                messagebox.showerror(
                    "Database", "Role column not found.", parent=win
                )
                return

            selected_role = role_var.get().lower()

            sql = "SELECT * FROM `user`"
            params = []

            if selected_role != "all":
                sql += " WHERE LOWER(role)=%s"
                params.append(selected_role)

            rows = query(sql, tuple(params)) or []

            keyword = keyword_var.get().strip().lower()

            if keyword:
                rows = [
                    row for row in rows
                    if any(
                        keyword in str(value or "").lower()
                        for value in row
                    )
                ]

            tree = ttk.Treeview(
                result_frame,
                columns=user_columns,
                show="headings"
            )

            sy = ttk.Scrollbar(
                result_frame, orient="vertical", command=tree.yview
            )

            sx = ttk.Scrollbar(
                result_frame, orient="horizontal", command=tree.xview
            )

            tree.configure(
                yscrollcommand=sy.set,
                xscrollcommand=sx.set
            )

            for column in user_columns:
                tree.heading(
                    column,
                    text=column.replace("_", " ").title()
                )
                tree.column(
                    column,
                    width=140,
                    minwidth=100,
                    anchor="center"
                )

            tree.grid(row=0, column=0, sticky="nsew")
            sy.grid(row=0, column=1, sticky="ns")
            sx.grid(row=1, column=0, sticky="ew")

            result_frame.rowconfigure(0, weight=1)
            result_frame.columnconfigure(0, weight=1)

            for row in rows:
                tree.insert(
                    "", "end",
                    values=[display_value(value) for value in row]
                )

            def view_selected(event=None):
                selected = tree.selection()

                if selected:
                    show_details(
                        user_columns,
                        tree.item(selected[0], "values"),
                        "User Details"
                    )

            tree.bind("<Double-1>", view_selected)

            tk.Label(
                result_frame,
                text=f"Total Results: {len(rows)}",
                bg=BG,
                fg=GOLD,
                font=("Arial", 11, "bold")
            ).grid(row=2, column=0, sticky="w", pady=8)

        tk.Button(
            search_panel,
            text="Search",
            command=perform_search,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=18,
            pady=7
        ).grid(row=0, column=4, padx=10)

        entry.bind("<Return>", lambda event: perform_search())

        perform_search()

    # ---------------- RECORDS ----------------

    def record_page():
        clear()

        header(
            "Records",
            "Browse records and reports for each user category."
        )

        report_frame = tk.Frame(body, bg=PANEL)
        report_frame.pack(fill="x", pady=10)

        counts = [
            (
                "Customers",
                get_count("user", "LOWER(role)=%s", ("customer",))
            ),
            (
                "Drivers",
                get_count("user", "LOWER(role)=%s", ("driver",))
            )
        ]

        for label, count in counts:
            card = tk.Frame(report_frame, bg="#292929")
            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=8,
                pady=10
            )

            tk.Label(
                card,
                text=label,
                bg="#292929",
                fg=MUTED,
                font=("Arial", 11)
            ).pack(pady=(10, 3))

            tk.Label(
                card,
                text=str(count),
                bg="#292929",
                fg=GOLD,
                font=("Arial", 20, "bold")
            ).pack(pady=(3, 10))

        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill="x", pady=10)

        for label, role in (
            ("Customer Records", "customer"),
            ("Driver Records", "driver")
        ):
            tk.Button(
                buttons,
                text=label,
                command=lambda r=role: tree_page(
                    r.title() + " Records",
                    "user",
                    "LOWER(role)=%s",
                    (r,)
                ),
                bg=BLUE,
                fg=WHITE,
                relief="flat",
                padx=14,
                pady=8
            ).pack(side="left", padx=5)

        tk.Button(
            buttons,
            text="System Report",
            command=reports,
            bg=GREEN,
            fg=WHITE,
            relief="flat",
            padx=14,
            pady=8
        ).pack(side="left", padx=5)

    # ---------------- HOME DASHBOARD ----------------

    def home():
        clear()

        header(
            "Home",
            "Nepal Ride Admin Dashboard overview."
        )

        stats = tk.Frame(body, bg=BG)
        stats.pack(fill="x", pady=10)

        cards = [
            (
                "Total Customers",
                get_count("user", "LOWER(role)=%s", ("customer",)),
                BLUE
            ),
            ("Total Bookings", get_count("booking"), GOLD),
            (
                "Total Drivers",
                get_count("user", "LOWER(role)=%s", ("driver",)),
                GREEN
            ),
            ("Total Revenue", money(revenue()), GOLD)
        ]

        for label, value, color in cards:
            card = tk.Frame(stats, bg="#303030")
            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=4,
                pady=15
            )

            tk.Label(
                card,
                text=label,
                bg="#303030",
                fg=MUTED,
                font=("Arial", 10)
            ).pack(pady=(8, 0))

            tk.Label(
                card,
                text=str(value),
                bg="#303030",
                fg=color,
                font=("Arial", 17, "bold")
            ).pack(pady=6)

        status_frame = tk.Frame(body, bg=PANEL)
        status_frame.pack(fill="x", pady=10, padx=15)

        tk.Label(
            status_frame,
            text="Booking Status",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 14, "bold")
        ).pack(anchor="w", pady=(0, 8))

        status_items = [
            ("Pending", "pending", GOLD),
            ("Accepted", "accepted", BLUE),
            ("Completed", "completed", GREEN),
            ("Cancelled", "cancelled", RED)
        ]

        for label, status, color in status_items:
            row = tk.Frame(status_frame, bg=PANEL)
            row.pack(fill="x", pady=3)

            tk.Label(
                row,
                text=label,
                bg=PANEL,
                fg=WHITE
            ).pack(side="left")

            tk.Label(
                row,
                text=str(
                    get_count(
                        "booking",
                        "LOWER(status)=%s",
                        (status,)
                    )
                ),
                bg=PANEL,
                fg=color,
                font=("Arial", 10, "bold")
            ).pack(side="right")

        recent = tk.Frame(body, bg=PANEL)
        recent.pack(
            fill="both",
            expand=True,
            pady=8,
            padx=10
        )

        recent_header = tk.Frame(recent, bg=PANEL)
        recent_header.pack(fill="x")

        tk.Label(
            recent_header,
            text="Recent Bookings",
            bg=PANEL,
            fg=WHITE,
            font=("Arial", 14, "bold")
        ).pack(side="left", pady=(0, 8))

        tk.Button(
            recent_header,
            text="Refresh",
            command=home,
            bg=BLUE,
            fg=WHITE,
            relief="flat",
            padx=10,
            pady=4
        ).pack(side="right", pady=(0, 8))

        booking_columns = cols("booking")

        if booking_columns:
            rows = query(
                "SELECT * FROM booking "
                "ORDER BY booking_id DESC LIMIT 10"
            ) or []

            preferred_columns = [
                "booking_id",
                "pickup_location",
                "destination",
                "booking_date",
                "booking_time",
                "distance_km",
                "estimated_minutes",
                "fare",
                "discount_percent",
                "discount_amount",
                "final_fare",
                "status",
                "customer_id",
                "driver_id"
            ]

            view_columns = [
                column for column in preferred_columns
                if column in booking_columns
            ]

            tree_frame = tk.Frame(recent, bg=PANEL)
            tree_frame.pack(fill="both", expand=True)

            tree = ttk.Treeview(
                tree_frame,
                columns=view_columns,
                show="headings",
                height=6
            )

            sy = ttk.Scrollbar(
                tree_frame, orient="vertical", command=tree.yview
            )

            sx = ttk.Scrollbar(
                tree_frame, orient="horizontal", command=tree.xview
            )

            tree.configure(
                yscrollcommand=sy.set,
                xscrollcommand=sx.set
            )

            for column in view_columns:
                tree.heading(
                    column,
                    text=column.replace("_", " ").title()
                )
                tree.column(
                    column,
                    width=135,
                    minwidth=100,
                    anchor="center"
                )

            tree.grid(row=0, column=0, sticky="nsew")
            sy.grid(row=0, column=1, sticky="ns")
            sx.grid(row=1, column=0, sticky="ew")

            tree_frame.rowconfigure(0, weight=1)
            tree_frame.columnconfigure(0, weight=1)

            for row in rows:
                values = []

                for column in view_columns:
                    value = row[booking_columns.index(column)]

                    if column == "distance_km" and value is not None:
                        value = f"{value} km"

                    elif column == "estimated_minutes" and value is not None:
                        value = f"{value} minutes"

                    elif column in (
                        "fare", "discount_amount", "final_fare"
                    ) and value is not None:
                        value = money(value)

                    values.append(display_value(value))

                tree.insert("", "end", values=values)

        else:
            tk.Label(
                recent,
                text="Booking table not found.",
                bg=PANEL,
                fg=RED
            ).pack()

    # ---------------- LOGOUT ----------------

    def logout():
        if messagebox.askyesno(
            "Logout",
            "Are you sure you want to logout?",
            parent=win
        ):
            update_user_online_status(username, 0)
            win.destroy()
            root.deiconify()
            show_login_callback()

    # ---------------- NAVIGATION BUTTONS ----------------

    def nav_button(text, command):
        tk.Button(
            sidebar,
            text=text,
            bg=SIDEBAR,
            fg=WHITE,
            activebackground=BLUE,
            activeforeground=WHITE,
            relief="flat",
            anchor="w",
            font=("Arial", 11),
            padx=18,
            pady=12,
            cursor="hand2",
            command=command
        ).pack(fill="x", padx=6, pady=2)

    def tab_button(text, command):
        tk.Button(
            tabs,
            text=text,
            bg="#262626",
            fg=WHITE,
            activebackground=BLUE,
            activeforeground=WHITE,
            relief="flat",
            font=("Arial", 11, "bold"),
            padx=25,
            pady=12,
            cursor="hand2",
            command=command
        ).pack(side="left", padx=4)

    # ---------------- TOP TABS ----------------

    tab_button("Home", home)
    tab_button("Search", search_page)
    tab_button("Record", record_page)

    # ---------------- SIDEBAR MENU ----------------

    nav_button("⌂  Dashboard", home)
    nav_button("🚕  Assign Driver", assign_drivers)
    nav_button("▣  Manage Order", manage_orders)
    nav_button("▣  Payment / Billing", payment_page)
    nav_button("💰  Fare & Discount", fare_discount_page)
    nav_button("＋  Add Customer", add_customer)
    nav_button("＋  Add Driver", add_driver)

    nav_button(
        "▦  Active Booking",
        lambda: tree_page(
            "Active Booking",
            "booking",
            "LOWER(status)='accepted'"
        )
    )

    nav_button("⇥  Logout", logout)

    # ---------------- START DASHBOARD ----------------

    win.protocol("WM_DELETE_WINDOW", logout)

    update_user_online_status(username, 1)

    home()
