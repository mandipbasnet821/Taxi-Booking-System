import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
import hashlib
import os
import webbrowser
import math
import threading
from urllib.parse import quote_plus

import requests

from database import connect_db


# =========================================
# COLOURS AND FARE SETTINGS
# =========================================

BG = "#252525"
SIDEBAR_BG = "#202020"
HEADER_BG = "#303030"
CONTENT_BG = "#292929"

WHITE = "#F5F5F5"
GRAY = "#BDBDBD"

BLUE = "#2878B8"
BLUE_HOVER = "#368BD0"
RED = "#C0392B"

FARE_PER_KM = 100.0  # Rs. 100 per km = Rs. 10 per 100 metres


# =========================================
# ROUTE AND FARE CALCULATION
# =========================================

def get_coordinates(address):
    """Find a location in Nepal using OpenStreetMap Nominatim."""
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": address + ", Nepal",
            "format": "json",
            "limit": 1
        },
        headers={
            "User-Agent": "NepalRideTaxiBookingSystem/1.0 (student project)"
        },
        timeout=20
    )
    response.raise_for_status()
    results = response.json()

    if not results:
        raise ValueError(
            f'Could not find "{address}". Try a more complete location.'
        )

    return float(results[0]["lon"]), float(results[0]["lat"])


def calculate_route(pickup_address, drop_address):
    try:
        def get_coordinates(location):
            url = "https://nominatim.openstreetmap.org/search"

            params = {
                "q": f"{location}, Kathmandu, Nepal",
                "format": "json",
                "limit": 5,
                "countrycodes": "np"
            }

            headers = {
                "User-Agent": "NepalRideTaxiBookingSystem/1.0"
            }

            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=15
            )
            response.raise_for_status()

            results = response.json()

            if not results:
                return None

            return (
                float(results[0]["lat"]),
                float(results[0]["lon"])
            )

        pickup = get_coordinates(pickup_address)
        destination = get_coordinates(drop_address)

        if not pickup or not destination:
            return None

        lat1, lon1 = pickup
        lat2, lon2 = destination

        route_url = (
            f"https://router.project-osrm.org/route/v1/driving/"
            f"{lon1},{lat1};{lon2},{lat2}"
        )

        response = requests.get(
            route_url,
            params={"overview": "false"},
            timeout=20
        )
        response.raise_for_status()

        data = response.json()

        if data["code"] != "Ok" or not data["routes"]:
            return None

        route = data["routes"][0]

        distance_km = route["distance"] / 1000
        estimated_minutes = math.ceil(route["duration"] / 60)
        fare = round(distance_km * 100, 2)

        return distance_km, estimated_minutes, fare

    except Exception as e:
        print("Route calculation error:", e)
        return None


# =========================================
# CUSTOMER DASHBOARD
# =========================================

def show_customer_dashboard(root, username, show_login_callback=None):

    root.withdraw()

    win = tk.Toplevel(root)
    win.title("Customer Dashboard | Taxi Booking System")
    win.geometry("1400x850")
    win.configure(bg=BG)

    try:
        win.state("zoomed")
    except tk.TclError:
        pass

    # -------------------------------------
    # LOAD CUSTOMER INFORMATION
    # -------------------------------------

    conn = cursor = None

    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, user_name, full_name, email, phone, address
            FROM user
            WHERE user_name = %s
            """,
            (username,)
        )
        user = cursor.fetchone()

    except Exception as error:
        messagebox.showerror("Database Error", str(error), parent=win)
        win.destroy()
        root.deiconify()
        return

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if not user:
        messagebox.showerror(
            "Error", "Customer account not found.", parent=win
        )
        win.destroy()
        root.deiconify()
        return

    customer_id = user[0]
    user_name = user[1]
    full_name = user[2] or user_name

    # =====================================
    # HEADER
    # =====================================

    header = tk.Frame(win, bg=HEADER_BG, height=75)
    header.pack(fill="x", padx=10, pady=10)
    header.pack_propagate(False)

    tk.Label(
        header,
        text="TAXI BOOKING SYSTEM",
        font=("Georgia", 24, "bold"),
        bg=HEADER_BG,
        fg=WHITE
    ).pack(side="left", padx=20)

    tk.Label(
        header,
        text=f"Welcome: {full_name}",
        font=("Georgia", 20, "bold"),
        bg=HEADER_BG,
        fg=WHITE
    ).pack(side="right", padx=20)

    # =====================================
    # BODY, SIDEBAR AND CONTENT
    # =====================================

    body = tk.Frame(win, bg=BG)
    body.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    sidebar = tk.Frame(body, bg=SIDEBAR_BG, width=280)
    sidebar.pack(side="left", fill="y", padx=(0, 10))
    sidebar.pack_propagate(False)

    content = tk.Frame(body, bg=CONTENT_BG)
    content.pack(side="right", fill="both", expand=True)

    # =====================================
    # LIVE CURRENT TIME
    # =====================================

    clock_frame = tk.Frame(sidebar, bg=SIDEBAR_BG)
    clock_frame.pack(fill="x", padx=15, pady=(15, 10))

    tk.Label(
        clock_frame,
        text="CURRENT TIME",
        font=("Arial", 11, "bold"),
        bg=SIDEBAR_BG,
        fg=GRAY
    ).pack()

    clock_label = tk.Label(
        clock_frame,
        text="",
        font=("Arial", 18, "bold"),
        bg=SIDEBAR_BG,
        fg=WHITE
    )
    clock_label.pack(pady=5)

    def update_clock():
        if not win.winfo_exists():
            return
        clock_label.config(text=datetime.now().strftime("%I:%M:%S %p"))
        win.after(1000, update_clock)

    update_clock()

    # =====================================
    # CONTENT HELPERS
    # =====================================

    def clear_content():
        for widget in content.winfo_children():
            widget.destroy()

    def heading(text):
        tk.Label(
            content,
            text=text,
            font=("Georgia", 23, "bold"),
            bg=CONTENT_BG,
            fg=WHITE
        ).pack(anchor="w", padx=30, pady=(25, 20))

    def label(parent, text):
        return tk.Label(
            parent,
            text=text,
            font=("Georgia", 13),
            bg=CONTENT_BG,
            fg=WHITE
        )

    def entry(parent, width=25):
        return tk.Entry(
            parent,
            width=width,
            font=("Arial", 13),
            bg="#333333",
            fg=WHITE,
            insertbackground=WHITE,
            relief="solid",
            bd=1
        )

    # =====================================
    # NAVIGATION
    # =====================================

    nav = {}

    def open_page(name, function):
        for button in nav.values():
            button.configure(bg=SIDEBAR_BG, fg=WHITE)
        if name in nav:
            nav[name].configure(bg=BLUE, fg=WHITE)
        function()

    def nav_button(name, icon, function):
        button = tk.Button(
            sidebar,
            text=f"{icon}   {name}",
            font=("Georgia", 14),
            bg=SIDEBAR_BG,
            fg=WHITE,
            activebackground=BLUE,
            activeforeground=WHITE,
            anchor="w",
            relief="flat",
            bd=0,
            padx=20,
            pady=12,
            cursor="hand2",
            command=lambda: open_page(name, function)
        )
        button.pack(fill="x", padx=12, pady=3)
        nav[name] = button

    # =====================================
    # DASHBOARD / NEW BOOKING
    # =====================================

    def show_dashboard():
        clear_content()
        heading("Customer Dashboard")

        hour = datetime.now().hour
        if hour < 12:
            greeting = "Good Morning"
        elif hour < 17:
            greeting = "Good Afternoon"
        else:
            greeting = "Good Evening"

        tk.Label(
            content,
            text=f"{greeting} {full_name}!",
            font=("Georgia", 20, "bold"),
            bg=CONTENT_BG,
            fg=WHITE
        ).pack(anchor="w", padx=30, pady=10)

        form = tk.Frame(content, bg=CONTENT_BG)
        form.pack(anchor="nw", padx=30, pady=12)

        # Pickup address
        label(form, "Pick up address:").grid(
            row=0, column=0, sticky="w", pady=10
        )
        pickup = entry(form, width=35)
        pickup.grid(row=0, column=1, padx=12, pady=10)

        # Pickup date
        label(form, "Pick up date:").grid(
            row=1, column=0, sticky="w", pady=10
        )
        date_entry = entry(form)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        date_entry.grid(row=1, column=1, padx=12, pady=10, sticky="w")

        # Pickup time
        label(form, "Pickup time:").grid(
            row=2, column=0, sticky="w", pady=10
        )
        time_entry = entry(form)
        time_entry.insert(0, datetime.now().strftime("%H:%M"))
        time_entry.grid(row=2, column=1, padx=12, pady=10, sticky="w")

        # Drop address
        label(form, "Drop off address:").grid(
            row=3, column=0, sticky="w", pady=10
        )
        destination = entry(form, width=35)
        destination.grid(row=3, column=1, padx=12, pady=10)

        # Vehicle
        label(form, "Vehicle:").grid(
            row=4, column=0, sticky="w", pady=10
        )
        vehicle = tk.StringVar(value="Standard")
        vehicle_menu = tk.OptionMenu(
            form, vehicle, "Standard", "Premium", "XL"
        )
        vehicle_menu.configure(
            font=("Arial", 12),
            bg="#333333",
            fg=WHITE,
            highlightthickness=0
        )
        vehicle_menu["menu"].configure(bg="#333333", fg=WHITE)
        vehicle_menu.grid(
            row=4, column=1, sticky="w", padx=12, pady=10
        )

        # Automatic route and fare information
        distance_var = tk.StringVar(value="Distance: Enter both locations")
        time_var = tk.StringVar(value="Estimated Time: --")
        fare_var = tk.StringVar(value="Estimated Fare: --")

        tk.Label(
            form,
            textvariable=distance_var,
            font=("Arial", 12, "bold"),
            bg=CONTENT_BG,
            fg=WHITE
        ).grid(row=5, column=1, sticky="w", padx=12, pady=(12, 3))

        tk.Label(
            form,
            textvariable=time_var,
            font=("Arial", 12),
            bg=CONTENT_BG,
            fg=WHITE
        ).grid(row=6, column=1, sticky="w", padx=12, pady=3)

        tk.Label(
            form,
            textvariable=fare_var,
            font=("Arial", 15, "bold"),
            bg=CONTENT_BG,
            fg="#2ECC71"
        ).grid(row=7, column=1, sticky="w", padx=12, pady=3)

        tk.Label(
            form,
            text="Fare rate: Rs. 100 per km (Rs. 10 per 100 metres)",
            font=("Arial", 10),
            bg=CONTENT_BG,
            fg=GRAY
        ).grid(row=8, column=1, sticky="w", padx=12, pady=(2, 8))

        # Route result is saved only after a successful calculation.
        route_result = {
            "pickup": None,
            "destination": None,
            "distance_km": None,
            "estimated_minutes": None,
            "fare": None
        }

        route_lock = threading.Lock()
        calculation_number = {"value": 0}
        debounce_id = {"value": None}

        def set_route_text(distance, minutes, fare):
            distance_var.set(f"Distance: {distance:.2f} km")
            time_var.set(f"Estimated Time: {minutes} minutes")
            fare_var.set(f"Estimated Fare: Rs. {fare:.2f}")

        def start_route_calculation():
            p = pickup.get().strip()
            d = destination.get().strip()

            # A new attempt invalidates any earlier result.
            with route_lock:
                calculation_number["value"] += 1
                this_calculation = calculation_number["value"]
                route_result.update({
                    "pickup": None,
                    "destination": None,
                    "distance_km": None,
                    "estimated_minutes": None,
                    "fare": None
                })

            if not p or not d:
                distance_var.set("Distance: Enter both locations")
                time_var.set("Estimated Time: --")
                fare_var.set("Estimated Fare: --")
                return

            if p.casefold() == d.casefold():
                distance_var.set("Distance: Locations must be different")
                time_var.set("Estimated Time: --")
                fare_var.set("Estimated Fare: --")
                return

            distance_var.set("Distance: Calculating road distance...")
            time_var.set("Estimated Time: Please wait...")
            fare_var.set("Estimated Fare: Calculating...")

            def worker():
                try:
                    distance, minutes, fare = calculate_route(p, d)

                    def update_ui():
                        if not win.winfo_exists():
                            return

                        with route_lock:
                            if this_calculation != calculation_number["value"]:
                                return

                            # Do not display a result if the customer changed
                            # either address while the request was running.
                            if pickup.get().strip() != p or destination.get().strip() != d:
                                return

                            route_result.update({
                                "pickup": p,
                                "destination": d,
                                "distance_km": distance,
                                "estimated_minutes": minutes,
                                "fare": fare
                            })

                        set_route_text(distance, minutes, fare)

                    if win.winfo_exists():
                        win.after(0, update_ui)

                except Exception as error:
                    def show_error():
                        if not win.winfo_exists():
                            return
                        with route_lock:
                            if this_calculation != calculation_number["value"]:
                                return
                        distance_var.set("Distance: Could not calculate")
                        time_var.set("Estimated Time: --")
                        fare_var.set("Estimated Fare: --")
                        messagebox.showwarning(
                            "Route Calculation",
                            str(error),
                            parent=win
                        )

                    if win.winfo_exists():
                        win.after(0, show_error)

            threading.Thread(target=worker, daemon=True).start()

        def schedule_route_calculation(event=None):
            # Wait until the customer pauses typing before calling the
            # geocoding/routing services. This avoids a request per keystroke.
            if debounce_id["value"] is not None:
                try:
                    win.after_cancel(debounce_id["value"])
                except tk.TclError:
                    pass

            debounce_id["value"] = win.after(
                1200, start_route_calculation
            )

        pickup.bind("<KeyRelease>", schedule_route_calculation)
        destination.bind("<KeyRelease>", schedule_route_calculation)

        # Also calculate when the customer leaves either location field.
        pickup.bind("<FocusOut>", start_route_calculation)
        destination.bind("<FocusOut>", start_route_calculation)

        # Google Maps link for checking the locations visually.
        def maps():
            pickup_address = pickup.get().strip()
            drop_address = destination.get().strip()

            if pickup_address and drop_address:
                query = f"{pickup_address} to {drop_address}"
            else:
                query = pickup_address or drop_address or "Kathmandu Nepal"

            url = (
                "https://www.google.com/maps/dir/?api=1&destination="
                + quote_plus(query)
            )
            webbrowser.open(url)

        tk.Button(
            form,
            text="Open Google Maps",
            font=("Arial", 11),
            bg="#444444",
            fg=WHITE,
            cursor="hand2",
            command=maps
        ).grid(row=9, column=1, sticky="w", padx=12, pady=8)

        # =================================
        # REQUEST BOOKING
        # =================================

        def request_booking():
            p = pickup.get().strip()
            d = destination.get().strip()
            booking_date = date_entry.get().strip()
            booking_time = time_entry.get().strip()
            vehicle_type = vehicle.get()

            if not p or not d:
                messagebox.showwarning(
                    "Missing Information",
                    "Enter pickup and drop-off locations.",
                    parent=win
                )
                return

            if p.casefold() == d.casefold():
                messagebox.showwarning(
                    "Invalid Locations",
                    "Pickup and drop-off cannot be the same.",
                    parent=win
                )
                return

            try:
                booking_datetime = datetime.strptime(
                    booking_date + " " + booking_time,
                    "%Y-%m-%d %H:%M"
                )
                if booking_datetime < datetime.now():
                    messagebox.showwarning(
                        "Invalid Date",
                        "Choose a future date and time.",
                        parent=win
                    )
                    return
            except ValueError:
                messagebox.showwarning(
                    "Invalid Date or Time",
                    "Use YYYY-MM-DD and HH:MM.",
                    parent=win
                )
                return

            # Require a route calculation for the exact current addresses.
            with route_lock:
                valid_route = (
                    route_result["pickup"] == p
                    and route_result["destination"] == d
                    and route_result["distance_km"] is not None
                    and route_result["fare"] is not None
                )
                distance = route_result["distance_km"]
                minutes = route_result["estimated_minutes"]
                fare = route_result["fare"]

            if not valid_route:
                messagebox.showwarning(
                    "Fare Not Calculated",
                    "Please wait for the distance and fare to calculate. "
                    "If they do not appear, check the locations and try again.",
                    parent=win
                )
                start_route_calculation()
                return

            confirmation = messagebox.askyesno(
                "Confirm Booking",
                f"Pickup: {p}\n"
                f"Destination: {d}\n"
                f"Date: {booking_date}\n"
                f"Time: {booking_time}\n"
                f"Vehicle: {vehicle_type}\n"
                f"Distance: {distance:.2f} km\n"
                f"Estimated time: {minutes} minutes\n"
                f"Estimated fare: Rs. {fare:.2f}\n\n"
                "Confirm booking?",
                parent=win
            )

            if not confirmation:
                return

            db = cur = None
            try:
                db = connect_db()
                cur = db.cursor()
                cur.execute(
                    """
                    INSERT INTO booking
                    (
                        customer_id,
                        pickup_location,
                        destination,
                        booking_date,
                        booking_time,
                        status,
                        vehicle_type,
                        fare,
                        distance_km,
                        estimated_minutes
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        customer_id,
                        p,
                        d,
                        booking_date,
                        booking_time,
                        "Pending",
                        vehicle_type,
                        fare,
                        distance,
                        minutes
                    )
                )
                db.commit()

                messagebox.showinfo(
                    "Booking Successful",
                    "Your booking and estimated fare have been saved.",
                    parent=win
                )
                show_my_bookings()

            except Exception as error:
                if db:
                    db.rollback()
                messagebox.showerror(
                    "Booking Error",
                    str(error),
                    parent=win
                )

            finally:
                if cur:
                    cur.close()
                if db:
                    db.close()

        tk.Button(
            form,
            text="Request Booking",
            font=("Arial", 14, "bold"),
            bg=BLUE,
            fg=WHITE,
            activebackground=BLUE_HOVER,
            relief="flat",
            padx=15,
            pady=8,
            cursor="hand2",
            command=request_booking
        ).grid(row=10, column=1, sticky="w", padx=12, pady=15)

    # =====================================
    # MY PROFILE
    # =====================================

    def show_profile():
        clear_content()
        heading("My Profile")

        profile_details = [
            ("Full Name", user[2]),
            ("Username", user[1]),
            ("Email", user[3]),
            ("Phone", user[4]),
            ("Address", user[5])
        ]

        for title, value in profile_details:
            row = tk.Frame(content, bg=CONTENT_BG)
            row.pack(anchor="w", padx=40, pady=12)

            tk.Label(
                row,
                text=title + ":",
                font=("Arial", 14, "bold"),
                bg=CONTENT_BG,
                fg=WHITE,
                width=15,
                anchor="w"
            ).pack(side="left")

            tk.Label(
                row,
                text=str(value or ""),
                font=("Arial", 14),
                bg=CONTENT_BG,
                fg=WHITE
            ).pack(side="left")

    # =====================================
    # BOOKING HISTORY
    # =====================================

    def show_my_bookings():
        clear_content()
        heading("Booking History")

        frame = tk.Frame(content, bg=CONTENT_BG)
        frame.pack(fill="both", expand=True, padx=25, pady=10)

        columns = (
            "ID", "Pickup", "Destination", "Date", "Time",
            "Vehicle", "Distance (km)", "Est. Minutes",
            "Fare (Rs.)", "Status"
        )

        table = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
            height=15
        )

        widths = {
            "ID": 55,
            "Pickup": 145,
            "Destination": 145,
            "Date": 95,
            "Time": 75,
            "Vehicle": 85,
            "Distance (km)": 95,
            "Est. Minutes": 95,
            "Fare (Rs.)": 95,
            "Status": 95
        }

        for column in columns:
            table.heading(column, text=column)
            table.column(
                column,
                width=widths.get(column, 100),
                anchor="center"
            )

        y_scroll = ttk.Scrollbar(
            frame, orient="vertical", command=table.yview
        )
        x_scroll = ttk.Scrollbar(
            content, orient="horizontal", command=table.xview
        )
        table.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )

        table.pack(side="left", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(fill="x", padx=25)

        db = cur = None
        try:
            db = connect_db()
            cur = db.cursor()
            cur.execute(
                """
                SELECT
                    booking_id,
                    pickup_location,
                    destination,
                    booking_date,
                    booking_time,
                    vehicle_type,
                    distance_km,
                    estimated_minutes,
                    fare,
                    status
                FROM booking
                WHERE customer_id = %s
                ORDER BY booking_id DESC
                """,
                (customer_id,)
            )
            rows = cur.fetchall()

            for row in rows:
                table.insert("", "end", values=row)

            if not rows:
                tk.Label(
                    content,
                    text="You have no bookings yet.",
                    font=("Arial", 14),
                    bg=CONTENT_BG,
                    fg=WHITE
                ).pack(pady=15)

        except Exception as error:
            messagebox.showerror(
                "Booking History Error", str(error), parent=win
            )
            return

        finally:
            if cur:
                cur.close()
            if db:
                db.close()

        # ---------------------------------
        # CANCEL BOOKING
        # ---------------------------------

        def cancel():
            selected = table.selection()
            if not selected:
                messagebox.showwarning(
                    "Select Booking",
                    "Select a booking from the table.",
                    parent=win
                )
                return

            values = table.item(selected[0], "values")
            booking_id = values[0]
            status = str(values[9]).strip().lower()

            if status in ("completed", "cancelled"):
                messagebox.showwarning(
                    "Cannot Cancel",
                    "Completed or already cancelled bookings cannot be cancelled.",
                    parent=win
                )
                return

            if not messagebox.askyesno(
                "Cancel Booking",
                f"Cancel booking #{booking_id}?",
                parent=win
            ):
                return

            db = cur = None
            try:
                db = connect_db()
                cur = db.cursor()
                cur.execute(
                    """
                    UPDATE booking
                    SET status = 'Cancelled'
                    WHERE booking_id = %s
                    AND customer_id = %s
                    AND LOWER(status) NOT IN ('completed','cancelled')
                    """,
                    (booking_id, customer_id)
                )
                db.commit()

                if cur.rowcount:
                    messagebox.showinfo(
                        "Booking Cancelled",
                        f"Booking #{booking_id} cancelled.",
                        parent=win
                    )
                else:
                    messagebox.showwarning(
                        "Cannot Cancel",
                        "Booking is completed or already cancelled.",
                        parent=win
                    )

                show_my_bookings()

            except Exception as error:
                if db:
                    db.rollback()
                messagebox.showerror(
                    "Cancel Booking Error", str(error), parent=win
                )

            finally:
                if cur:
                    cur.close()
                if db:
                    db.close()

        tk.Button(
            content,
            text="Cancel Selected Booking",
            font=("Arial", 13, "bold"),
            bg=RED,
            fg=WHITE,
            activebackground="#E74C3C",
            relief="flat",
            padx=15,
            pady=10,
            cursor="hand2",
            command=cancel
        ).pack(anchor="w", padx=35, pady=15)

    # =====================================
    # BILLING
    # =====================================

    def show_billing():
        clear_content()
        heading("Billing")

        tk.Label(
            content,
            text="Your Payment History",
            font=("Arial", 17, "bold"),
            bg=CONTENT_BG,
            fg=WHITE
        ).pack(anchor="w", padx=35, pady=10)

        db = cur = None
        try:
            db = connect_db()
            cur = db.cursor()
            cur.execute(
                """
                SELECT
                    payment.amount,
                    payment.payment_method,
                    payment.payment_status,
                    payment.payment_date,
                    booking.booking_id,
                    booking.distance_km,
                    booking.estimated_minutes,
                    booking.fare
                FROM payment
                JOIN booking
                    ON payment.booking_id = booking.booking_id
                WHERE booking.customer_id = %s
                ORDER BY payment.payment_date DESC
                """,
                (customer_id,)
            )
            payments = cur.fetchall()

            if not payments:
                tk.Label(
                    content,
                    text="No billing records found.",
                    font=("Arial", 14),
                    bg=CONTENT_BG,
                    fg=WHITE
                ).pack(anchor="w", padx=35, pady=20)
                return

            total = 0
            for amount, method, status, pdate, bid, distance, minutes, fare in payments:
                total += float(amount or 0)

                tk.Label(
                    content,
                    text=(
                        f"Booking #{bid} | "
                        f"Distance: {distance or 0} km | "
                        f"Estimated time: {minutes or 0} min | "
                        f"Fare: Rs. {float(fare or 0):.2f} | "
                        f"Paid amount: Rs. {float(amount or 0):.2f} | "
                        f"{method} | {status} | {pdate}"
                    ),
                    font=("Arial", 11),
                    bg="#333333",
                    fg=WHITE,
                    padx=15,
                    pady=12,
                    justify="left",
                    anchor="w",
                    wraplength=1000
                ).pack(fill="x", padx=35, pady=5)

            tk.Label(
                content,
                text=f"Total Amount: Rs. {total:.2f}",
                font=("Arial", 17, "bold"),
                bg=CONTENT_BG,
                fg=WHITE
            ).pack(anchor="w", padx=35, pady=20)

        except Exception as error:
            messagebox.showerror(
                "Billing Error",
                "Check payment and booking table columns.\n\n" + str(error),
                parent=win
            )

        finally:
            if cur:
                cur.close()
            if db:
                db.close()

    # =====================================
    # CHANGE PASSWORD
    # =====================================

    def show_change_password():
        clear_content()
        heading("Change Password")

        form = tk.Frame(content, bg=CONTENT_BG)
        form.pack(anchor="w", padx=40, pady=20)

        def field(text, row):
            tk.Label(
                form,
                text=text,
                font=("Arial", 13),
                bg=CONTENT_BG,
                fg=WHITE
            ).grid(row=row, column=0, sticky="w", pady=12)

            password_entry = tk.Entry(
                form,
                show="*",
                font=("Arial", 13),
                width=30,
                bg="#333333",
                fg=WHITE,
                insertbackground=WHITE
            )
            password_entry.grid(row=row, column=1, padx=15, pady=12)
            return password_entry

        old_password = field("Current Password:", 0)
        new_password = field("New Password:", 1)
        confirm_password = field("Confirm Password:", 2)

        def update_password():
            old = old_password.get()
            new = new_password.get()
            confirm = confirm_password.get()

            if not old or not new or not confirm:
                messagebox.showwarning(
                    "Missing Information", "Fill in all fields.", parent=win
                )
                return

            if new != confirm:
                messagebox.showwarning(
                    "Password Error",
                    "New passwords do not match.",
                    parent=win
                )
                return

            if len(new) < 8:
                messagebox.showwarning(
                    "Password Error",
                    "Password must be at least 8 characters.",
                    parent=win
                )
                return

            db = cur = None
            try:
                db = connect_db()
                cur = db.cursor()
                cur.execute(
                    """
                    SELECT password_hash, salt
                    FROM user
                    WHERE id = %s
                    """,
                    (customer_id,)
                )
                result = cur.fetchone()

                if not result:
                    messagebox.showerror(
                        "Error", "Customer account not found.", parent=win
                    )
                    return

                stored_hash, salt = result
                old_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    old.encode("utf-8"),
                    salt,
                    200000
                ).hex()

                if old_hash != stored_hash:
                    messagebox.showerror(
                        "Password Error",
                        "Current password is incorrect.",
                        parent=win
                    )
                    return

                new_salt = os.urandom(16)
                new_hash = hashlib.pbkdf2_hmac(
                    "sha256",
                    new.encode("utf-8"),
                    new_salt,
                    200000
                ).hex()

                cur.execute(
                    """
                    UPDATE user
                    SET password_hash = %s,
                        salt = %s
                    WHERE id = %s
                    """,
                    (new_hash, new_salt, customer_id)
                )
                db.commit()

                messagebox.showinfo(
                    "Success",
                    "Password changed successfully.",
                    parent=win
                )
                show_dashboard()

            except Exception as error:
                if db:
                    db.rollback()
                messagebox.showerror(
                    "Password Error", str(error), parent=win
                )

            finally:
                if cur:
                    cur.close()
                if db:
                    db.close()

        tk.Button(
            form,
            text="Update Password",
            font=("Arial", 13, "bold"),
            bg=BLUE,
            fg=WHITE,
            padx=15,
            pady=8,
            command=update_password,
            cursor="hand2"
        ).grid(row=3, column=1, sticky="w", pady=20)

    # =====================================
    # LOGOUT
    # =====================================

    def logout():
        answer = messagebox.askyesno(
            "Logout",
            "Are you sure you want to logout?",
            parent=win
        )
        if answer:
            win.destroy()
            root.deiconify()
            if show_login_callback:
                show_login_callback()

    # =====================================
    # SIDEBAR MENU
    # =====================================

    tk.Label(
        sidebar,
        text="CUSTOMER MENU",
        font=("Arial", 12, "bold"),
        bg=SIDEBAR_BG,
        fg=GRAY
    ).pack(anchor="w", padx=22, pady=(15, 15))

    nav_button("Dashboard", "⌂", show_dashboard)
    nav_button("My Profile", "▣", show_profile)
    nav_button("Booking History", "♙", show_my_bookings)
    nav_button("Billing", "▤", show_billing)
    nav_button("Change Password", "⚿", show_change_password)
    nav_button("Logout", "↪", logout)

    # =====================================
    # APPEARANCE MODE
    # =====================================

    tk.Label(
        sidebar,
        text="Appearance Mode",
        font=("Arial", 11),
        bg=SIDEBAR_BG,
        fg=WHITE
    ).pack(anchor="w", padx=20, pady=(25, 5))

    appearance = tk.StringVar(value="Dark")
    appearance_menu = tk.OptionMenu(
        sidebar, appearance, "Dark", "Light"
    )
    appearance_menu.configure(
        bg="#444444",
        fg=WHITE,
        font=("Arial", 11),
        highlightthickness=0
    )
    appearance_menu.pack(anchor="w", padx=20)

    def change_appearance(*args):
        global BG, SIDEBAR_BG, HEADER_BG, CONTENT_BG
        global WHITE, GRAY

        if appearance.get() == "Light":
            BG = "#F2F4F8"
            SIDEBAR_BG = "#E2E6ED"
            HEADER_BG = "#FFFFFF"
            CONTENT_BG = "#FFFFFF"
            WHITE = "#202020"
            GRAY = "#555555"
        else:
            BG = "#252525"
            SIDEBAR_BG = "#202020"
            HEADER_BG = "#303030"
            CONTENT_BG = "#292929"
            WHITE = "#F5F5F5"
            GRAY = "#BDBDBD"

        win.configure(bg=BG)
        header.configure(bg=HEADER_BG)
        body.configure(bg=BG)
        sidebar.configure(bg=SIDEBAR_BG)
        content.configure(bg=CONTENT_BG)
        clock_frame.configure(bg=SIDEBAR_BG)
        clock_label.configure(bg=SIDEBAR_BG, fg=WHITE)

        for widget in sidebar.winfo_children():
            if isinstance(widget, tk.Label):
                widget.configure(bg=SIDEBAR_BG, fg=WHITE)
            elif isinstance(widget, tk.Button):
                widget.configure(bg=SIDEBAR_BG, fg=WHITE)

        if "Dashboard" in nav:
            show_dashboard()

    appearance.trace_add("write", change_appearance)

    # =====================================
    # CLOSE WINDOW
    # =====================================

    def close_window():
        win.destroy()
        root.deiconify()

    win.protocol("WM_DELETE_WINDOW", close_window)

    # =====================================
    # OPEN DASHBOARD
    # =====================================

    open_page("Dashboard", show_dashboard)
