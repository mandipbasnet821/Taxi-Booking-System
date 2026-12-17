import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, timedelta, timezone

from database import connect_db
from security import hash_password


# ==========================================================
# DRIVER DASHBOARD
# ==========================================================

def show_driver_dashboard(root, username, show_login_callback=None):

    driver_window = tk.Toplevel(root)
    driver_window.title("Nepal Ride - Driver Dashboard")
    driver_window.geometry("1450x850")
    driver_window.minsize(1100, 700)
    driver_window.configure(bg="#252525")

    # ---------------- COLORS ----------------
    BG = "#252525"
    PANEL = "#303030"
    SIDEBAR = "#202020"
    WHITE = "#F5F5F5"
    MUTED = "#BDBDBD"
    BLUE = "#2878B8"
    GREEN = "#198754"
    RED = "#C94444"
    GOLD = "#D5A323"
    PURPLE = "#9B59B6"

    ACTIVE_STATUSES = ("ongoing", "accepted", "started", "booked")

    # ---------------- STYLE ----------------
    style = ttk.Style(driver_window)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        background="#292929",
        foreground=WHITE,
        fieldbackground="#292929",
        rowheight=30,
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

    # ---------------- DATABASE HELPERS ----------------
    def get_columns(table):
        connection = None
        cursor = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute(f"SHOW COLUMNS FROM `{table}`")
            return [row[0] for row in cursor.fetchall()]
        except Exception as error:
            print("Column error:", error)
            return []
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def fetch_all(sql, params=()):
        connection = None
        cursor = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Exception as error:
            messagebox.showerror(
                "Database Error", str(error), parent=driver_window
            )
            return []
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_sql(sql, params=()):
        connection = None
        cursor = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute(sql, params)
            connection.commit()
            return True
        except Exception as error:
            if connection:
                connection.rollback()
            messagebox.showerror(
                "Database Error", str(error), parent=driver_window
            )
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    # ---------------- USER INFORMATION ----------------
    user_columns = get_columns("user")
    booking_columns = get_columns("booking")

    if "user_name" not in user_columns:
        messagebox.showerror(
            "Database Error",
            "The user table must contain user_name.",
            parent=driver_window
        )
        driver_window.destroy()
        return

    user_rows = fetch_all(
        "SELECT * FROM `user` WHERE user_name=%s", (username,)
    )
    if not user_rows:
        messagebox.showerror(
            "Driver Not Found",
            "Could not find this driver account.",
            parent=driver_window
        )
        driver_window.destroy()
        return

    driver_data = user_rows[0]

    def get_user_value(column, default=""):
        if column in user_columns:
            return driver_data[user_columns.index(column)]
        return default

    driver_id_column = next(
        (column for column in ("user_id", "id") if column in user_columns),
        None
    )
    if not driver_id_column:
        messagebox.showerror(
            "Database Error",
            "Your user table needs user_id or id.",
            parent=driver_window
        )
        driver_window.destroy()
        return

    driver_id = get_user_value(driver_id_column)
    driver_name = get_user_value("full_name", username) or username

    # ---------------- ONLINE STATUS ----------------
    def update_online_status(status):
        if "is_online" in user_columns:
            execute_sql(
                "UPDATE `user` SET is_online=%s WHERE user_name=%s",
                (status, username)
            )

    update_online_status(1)

    # ---------------- MAIN LAYOUT ----------------
    main_frame = tk.Frame(driver_window, bg=BG)
    main_frame.pack(fill="both", expand=True)

    # ---------------- SIDEBAR ----------------
    sidebar = tk.Frame(main_frame, bg=SIDEBAR, width=250)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    tk.Label(
        sidebar, text="🚕", bg=SIDEBAR, fg=GOLD,
        font=("Arial", 38)
    ).pack(pady=(20, 3))

    tk.Label(
        sidebar, text="NEPAL RIDE", bg=SIDEBAR, fg=WHITE,
        font=("Arial", 17, "bold")
    ).pack()

    tk.Label(
        sidebar, text="DRIVER PANEL", bg=SIDEBAR, fg=MUTED,
        font=("Arial", 10)
    ).pack(pady=(2, 15))

    clock_label = tk.Label(
        sidebar, text="", bg=SIDEBAR, fg=WHITE,
        font=("Arial", 13, "bold")
    )
    clock_label.pack(pady=(0, 15))

    def update_clock():
        if not driver_window.winfo_exists():
            return
        nepal_time = datetime.now(
            timezone(timedelta(hours=5, minutes=45))
        )
        clock_label.config(text=nepal_time.strftime("%I:%M:%S %p"))
        driver_window.after(1000, update_clock)

    update_clock()

    booking_status_label = tk.Label(
        sidebar, text="Checking booking...", bg=SIDEBAR, fg=GOLD,
        font=("Arial", 11, "bold"), wraplength=210
    )
    booking_status_label.pack(pady=(0, 15), padx=10)

    completed_sidebar_label = tk.Label(
        sidebar, text="Completed Trips: 0", bg=SIDEBAR, fg=WHITE,
        font=("Arial", 11)
    )
    completed_sidebar_label.pack(pady=(0, 12))

    # ---------------- CONTENT / HEADER ----------------
    content = tk.Frame(main_frame, bg=BG)
    content.pack(side="left", fill="both", expand=True)

    header = tk.Frame(content, bg=PANEL, height=75)
    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header, text="Driver Dashboard", bg=PANEL, fg=WHITE,
        font=("Georgia", 23)
    ).pack(side="left", padx=25)

    tk.Label(
        header, text=f"Welcome, {driver_name}", bg=PANEL, fg=WHITE,
        font=("Georgia", 13, "bold")
    ).pack(side="right", padx=25)

    body = tk.Frame(content, bg=BG)
    body.pack(fill="both", expand=True, padx=18, pady=18)

    # ---------------- PAGE HELPERS ----------------
    def clear_body():
        for widget in body.winfo_children():
            widget.destroy()

    def page_header(title, subtitle=""):
        tk.Label(
            body, text=title, bg=BG, fg=WHITE,
            font=("Arial", 23, "bold")
        ).pack(anchor="w", pady=(0, 5))
        if subtitle:
            tk.Label(
                body, text=subtitle, bg=BG, fg=MUTED,
                font=("Arial", 10)
            ).pack(anchor="w", pady=(0, 15))

    # ---------------- BOOKING HELPERS ----------------
    def get_driver_bookings():
        if not booking_columns or "driver_id" not in booking_columns:
            return []
        return fetch_all(
            "SELECT * FROM booking WHERE driver_id=%s ORDER BY booking_id DESC",
            (driver_id,)
        )

    def get_booking_value(row, column, default=None):
        if column in booking_columns:
            return row[booking_columns.index(column)]
        return default

    def format_money(value):
        try:
            return f"Rs. {float(value or 0):,.2f}"
        except (TypeError, ValueError):
            return "Rs. 0.00"

    def format_distance(value):
        try:
            return f"{float(value or 0):,.2f} km"
        except (TypeError, ValueError):
            return "Not available"

    def format_minutes(value):
        try:
            number = float(value or 0)
            if number <= 0:
                return "Not available"
            return f"{number:g} minutes"
        except (TypeError, ValueError):
            return "Not available"

    def get_active_bookings():
        active = []
        if "status" not in booking_columns:
            return active
        for row in get_driver_bookings():
            status = str(
                get_booking_value(row, "status", "") or ""
            ).strip().lower()
            if status in ACTIVE_STATUSES:
                active.append(row)
        return active

    def get_completed_count():
        return sum(
            1 for row in get_driver_bookings()
            if str(get_booking_value(row, "status", "") or "").strip().lower()
            == "completed"
        )

    def get_cancelled_count():
        return sum(
            1 for row in get_driver_bookings()
            if str(get_booking_value(row, "status", "") or "").strip().lower()
            == "cancelled"
        )

    # ---------------- EARNINGS ----------------
    def convert_to_date(value):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if value:
            try:
                return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
            except ValueError:
                return None
        return None

    def get_driver_earnings():
        today = date.today()
        tomorrow = today + timedelta(days=1)
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        earnings = {
            "today": 0.0,
            "tomorrow": 0.0,
            "week": 0.0,
            "month": 0.0
        }

        for row in get_driver_bookings():
            booking_date = convert_to_date(
                get_booking_value(row, "booking_date")
            )
            status = str(
                get_booking_value(row, "status", "") or ""
            ).strip().lower()

            try:
                fare = float(get_booking_value(row, "fare", 0) or 0)
            except (TypeError, ValueError):
                fare = 0.0

            if not booking_date:
                continue

            if status == "completed":
                if booking_date == today:
                    earnings["today"] += fare
                if week_start <= booking_date <= today:
                    earnings["week"] += fare
                if month_start <= booking_date <= today:
                    earnings["month"] += fare
            elif booking_date == tomorrow and status in ACTIVE_STATUSES:
                earnings["tomorrow"] += fare

        return earnings

    def get_current_booking():
        active = get_active_bookings()
        return active[0] if active else None

    def refresh_sidebar_status():
        active = get_active_bookings()
        if active:
            booking_status_label.config(
                text="🔴 Currently Booked", fg=RED
            )
        else:
            booking_status_label.config(
                text="🟢 Available for Booking", fg=GREEN
            )
        completed_sidebar_label.config(
            text=f"Completed Trips: {get_completed_count()}"
        )

    # ---------------- COMPLETE TRIP ----------------
    def complete_trip():
        current_booking = get_current_booking()
        if not current_booking:
            messagebox.showinfo(
                "No Active Trip",
                "You do not have any active booking to complete.",
                parent=driver_window
            )
            return

        booking_id = get_booking_value(current_booking, "booking_id")
        pickup = get_booking_value(current_booking, "pickup_location", "")
        destination = get_booking_value(current_booking, "destination", "")
        distance = get_booking_value(current_booking, "distance_km", 0)
        estimated_time = get_booking_value(
            current_booking, "estimated_minutes", 0
        )
        fare = get_booking_value(current_booking, "fare", 0)

        confirm = messagebox.askyesno(
            "Complete Trip",
            f"Have you completed this trip?\n\n"
            f"Booking ID: {booking_id}\n"
            f"Pickup: {pickup}\n"
            f"Destination: {destination}\n"
            f"Distance: {format_distance(distance)}\n"
            f"Estimated Time: {format_minutes(estimated_time)}\n"
            f"Trip Fare: {format_money(fare)}",
            parent=driver_window
        )
        if not confirm:
            return

        success = execute_sql(
            """
            UPDATE booking
            SET status='Completed'
            WHERE booking_id=%s
            AND driver_id=%s
            AND LOWER(status) IN
            ('ongoing','accepted','started','booked')
            """,
            (booking_id, driver_id)
        )

        if success:
            messagebox.showinfo(
                "Trip Completed",
                "Your trip has been marked as completed.",
                parent=driver_window
            )
            refresh_sidebar_status()
            home_page()

    # ---------------- TABLE HELPER ----------------
    def create_booking_table(parent, rows, columns, height=None):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
            height=height if height else 10
        )
        vertical = ttk.Scrollbar(
            frame, orient="vertical", command=tree.yview
        )
        horizontal = ttk.Scrollbar(
            frame, orient="horizontal", command=tree.xview
        )
        tree.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        for column in columns:
            heading = column.replace("_", " ").title()
            if column == "fare":
                heading = "Trip Fare (Rs.)"
            elif column == "distance_km":
                heading = "Distance (km)"
            elif column == "estimated_minutes":
                heading = "Estimated Time (min)"

            tree.heading(column, text=heading)
            tree.column(column, width=145, minwidth=100, anchor="center")

        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        for row in rows:
            values = []
            for column in columns:
                value = get_booking_value(row, column, "")
                if column == "fare":
                    value = format_money(value)
                elif column == "distance_km":
                    value = format_distance(value)
                elif column == "estimated_minutes":
                    value = format_minutes(value)
                values.append(value)
            tree.insert("", "end", values=values)

        return tree

    # ---------------- TRIP HISTORY ----------------
    def trip_history():
        clear_body()
        page_header(
            "Trip History",
            "All bookings assigned to your driver account, including fare and route details."
        )
        rows = get_driver_bookings()
        if not rows:
            tk.Label(
                body, text="No trip history found.", bg=BG,
                fg=MUTED, font=("Arial", 14)
            ).pack(pady=40)
            return

        display_columns = [
            column for column in (
                "booking_id", "customer_id", "pickup_location",
                "destination", "distance_km", "estimated_minutes",
                "fare", "booking_date", "booking_time", "status"
            ) if column in booking_columns
        ]

        tree = create_booking_table(body, rows, display_columns)

        def show_selected_details(event=None):
            selection = tree.selection()
            if not selection:
                return

            item_values = tree.item(selection[0], "values")
            details = tk.Toplevel(driver_window)
            details.title("Trip Details")
            details.geometry("550x600")
            details.configure(bg=PANEL)

            tk.Label(
                details, text="Trip Details", bg=PANEL, fg=WHITE,
                font=("Arial", 20, "bold")
            ).pack(pady=15)

            for column, value in zip(display_columns, item_values):
                tk.Label(
                    details,
                    text=f"{column.replace('_', ' ').title()}: {value}",
                    bg=PANEL, fg=WHITE, font=("Arial", 11)
                ).pack(anchor="w", padx=25, pady=8)

        tree.bind("<Double-1>", show_selected_details)

        tk.Button(
            body, text="View Trip Details",
            command=show_selected_details,
            bg=BLUE, fg=WHITE, relief="flat",
            padx=15, pady=8
        ).pack(anchor="w", pady=10)

    # ---------------- PROFILE ----------------
    def show_profile():
        clear_body()
        page_header("My Profile", "Your personal and driver information.")

        profile_frame = tk.Frame(body, bg=PANEL)
        profile_frame.pack(fill="both", expand=True, padx=10, pady=5)

        excluded = {"password_hash", "salt", "password", "is_online"}
        for column in user_columns:
            if column.lower() in excluded:
                continue

            value = get_user_value(column, "")
            row = tk.Frame(profile_frame, bg=PANEL)
            row.pack(fill="x", padx=20, pady=8)

            tk.Label(
                row, text=column.replace("_", " ").title(),
                bg=PANEL, fg=WHITE, font=("Arial", 11, "bold"),
                width=22, anchor="w"
            ).pack(side="left")

            tk.Label(
                row, text=str(value if value is not None else ""),
                bg=PANEL, fg=MUTED, font=("Arial", 11), anchor="w"
            ).pack(side="left", fill="x", expand=True)

    # ---------------- CHANGE PASSWORD ----------------
    def change_password():
        clear_body()
        page_header(
            "Change Password",
            "Enter your new password and confirm it."
        )

        form = tk.Frame(body, bg=PANEL)
        form.pack(anchor="nw", fill="x", padx=15, pady=15)

        tk.Label(
            form, text="New Password", bg=PANEL, fg=WHITE,
            font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=20, pady=(20, 5))

        new_password = tk.Entry(
            form, show="*", font=("Arial", 12),
            bg="#1F1F1F", fg=WHITE, insertbackground=WHITE, width=35
        )
        new_password.pack(anchor="w", padx=20, pady=5)

        tk.Label(
            form, text="Re-enter New Password", bg=PANEL, fg=WHITE,
            font=("Arial", 12, "bold")
        ).pack(anchor="w", padx=20, pady=(15, 5))

        confirm_password = tk.Entry(
            form, show="*", font=("Arial", 12),
            bg="#1F1F1F", fg=WHITE, insertbackground=WHITE, width=35
        )
        confirm_password.pack(anchor="w", padx=20, pady=5)

        def update_password():
            password1 = new_password.get()
            password2 = confirm_password.get()

            if not password1 or not password2:
                messagebox.showwarning(
                    "Missing Information",
                    "Enter and confirm your new password.",
                    parent=driver_window
                )
                return

            if password1 != password2:
                messagebox.showerror(
                    "Password Mismatch",
                    "The passwords do not match.",
                    parent=driver_window
                )
                return

            if len(password1) < 6:
                messagebox.showwarning(
                    "Weak Password",
                    "Password must contain at least 6 characters.",
                    parent=driver_window
                )
                return

            if "password_hash" not in user_columns or "salt" not in user_columns:
                messagebox.showerror(
                    "Database Error",
                    "Your user table must contain password_hash and salt.",
                    parent=driver_window
                )
                return

            try:
                password_hash, salt = hash_password(password1)
            except Exception as error:
                messagebox.showerror(
                    "Password Error", str(error), parent=driver_window
                )
                return

            success = execute_sql(
                """
                UPDATE `user`
                SET password_hash=%s, salt=%s
                WHERE user_name=%s
                """,
                (password_hash, salt, username)
            )

            if success:
                messagebox.showinfo(
                    "Password Updated",
                    "Your password has been updated successfully.",
                    parent=driver_window
                )
                new_password.delete(0, tk.END)
                confirm_password.delete(0, tk.END)

        tk.Button(
            form, text="Update Password", command=update_password,
            bg=BLUE, fg=WHITE, font=("Arial", 12, "bold"),
            relief="flat", padx=20, pady=10
        ).pack(anchor="w", padx=20, pady=25)

    # ---------------- HOME DASHBOARD ----------------
    def home_page():
        clear_body()
        page_header(
            "Home",
            "Your earnings and current booking status. Fare values are read directly from the booking record."
        )

        rows = get_driver_bookings()
        active = get_active_bookings()
        earnings = get_driver_earnings()

        # Earnings cards
        earnings_frame = tk.Frame(body, bg=BG)
        earnings_frame.pack(fill="x", pady=10)

        earnings_cards = [
            ("Today's Earnings", earnings["today"], BLUE),
            ("Tomorrow Expected", earnings["tomorrow"], GOLD),
            ("This Week's Earnings", earnings["week"], GREEN),
            ("This Month's Earnings", earnings["month"], PURPLE)
        ]

        for title, amount, color in earnings_cards:
            card = tk.Frame(
                earnings_frame, 
                bg=PANEL, 
                height=115
                )
            card.pack(side="left", fill="both", expand=True, padx=5, pady=5)
            card.pack_propagate(False)

            tk.Label(
                card, 
                text=title, 
                bg=PANEL, 
                fg=MUTED,
                font=("Arial", 11)
            ).pack(pady=(15, 8))

            tk.Label(
                card, 
                text=f"Rs. {amount:,.2f}", 
                bg=PANEL,
                fg=color, 
                font=("Arial", 20, "bold")
            ).pack()

        # Current booking panel
        current_frame = tk.Frame(
            body, 
            bg=PANEL)
        current_frame.pack(fill="x", padx=5, pady=15)

        tk.Label(
            current_frame, 
            text="Current Booking", 
            bg=PANEL,
            fg=WHITE, 
            font=("Arial", 16, "bold")
        ).pack(anchor="w", padx=20, pady=(15, 10))

        if active:
            current = active[0]

            booking_id = get_booking_value(current, "booking_id")
            pickup = get_booking_value(current, "pickup_location", "")
            destination = get_booking_value(current, "destination", "")
            distance = get_booking_value(current, "distance_km", 0)
            estimated_time = get_booking_value(current, "estimated_minutes", 0)
            fare = get_booking_value(current, "fare", 0)

            details = [
                f"Booking ID: {booking_id}",
                f"Pickup: {pickup}",
                f"Destination: {destination}",
                f"Distance: {format_distance(distance)}",
                f"Estimated Time: {format_minutes(estimated_time)}"
            ]

            for detail in details:
                tk.Label(
                    current_frame, 
                    text=detail, 
                    bg=PANEL,
                    fg=WHITE, 
                    font=("Arial", 12)
                ).pack(anchor="w", padx=20, pady=5)

            # Highlight the saved fare for the driver
            tk.Label(
                current_frame,
                text=f"TRIP FARE: {format_money(fare)}",
                bg=PANEL,
                fg=GOLD,
                font=("Arial", 18, "bold")
            ).pack(anchor="w", padx=20, pady=(8, 5))

            tk.Button(
                current_frame, 
                text="Complete Trip",
                command=complete_trip, 
                bg=GREEN, 
                fg=WHITE,
                relief="flat", 
                font=("Arial", 11, "bold"),
                padx=20, 
                pady=8
            ).pack(anchor="w", padx=20, pady=15)

        else:
            tk.Label(
                current_frame,
                text="You are currently not booked.\n"
                     "You are available for a new booking.",
                bg=PANEL, 
                fg=GREEN, 
                font=("Arial", 13, "bold"),
                justify="left"
            ).pack(anchor="w", padx=20, pady=20)

        # Recent trips
        recent_frame = tk.Frame(
            body, 
            bg=PANEL
            )
        recent_frame.pack(fill="both", expand=True, padx=5, pady=10)

        tk.Label(
            recent_frame, 
            text="Recent Trips", 
            bg=PANEL,
            fg=WHITE, 
            font=("Arial", 16, "bold")
        ).pack(anchor="w", padx=15, pady=12)

        recent_columns = [
            column for column in (
                "booking_id", "pickup_location", "destination",
                "distance_km", "estimated_minutes", "fare",
                "booking_date", "booking_time", "status"
            ) if column in booking_columns
        ]

        create_booking_table(
            recent_frame, rows[:8], recent_columns, height=5
        )

        refresh_sidebar_status()

    # ---------------- SIDEBAR BUTTONS ----------------
    def sidebar_button(text, command, color=SIDEBAR):
        tk.Button(
            sidebar, 
            text=text, 
            bg=color, 
            fg=WHITE,
            activebackground=BLUE, 
            activeforeground=WHITE,
            relief="flat", 
            anchor="w",
            font=("Arial", 11, "bold"), 
            padx=18, pady=11,
            cursor="hand2", 
            command=command
        ).pack(fill="x", padx=8, pady=3)

    sidebar_button("🏠  Dashboard", home_page)
    sidebar_button("✔  Complete Trip", complete_trip)
    sidebar_button("🕘  Trip History", trip_history)
    sidebar_button("👤  My Profile", show_profile)
    sidebar_button("🔑  Change Password", change_password)

    # ---------------- LOGOUT ----------------
    def logout():
        confirm = messagebox.askyesno(
            "Logout",
            "Are you sure you want to logout?",
            parent=driver_window
        )
        if not confirm:
            return

        update_online_status(0)
        driver_window.destroy()
        root.deiconify()

        if show_login_callback:
            show_login_callback()

    sidebar_button("↪  Logout", logout, RED)

    # ---------------- WINDOW CLOSE ----------------
    driver_window.protocol("WM_DELETE_WINDOW", logout)

    # ---------------- START ----------------
    home_page()
