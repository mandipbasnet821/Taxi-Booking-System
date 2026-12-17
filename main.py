import tkinter as tk
import os
import re
from PIL import Image, ImageTk

from tkinter import ttk, messagebox
from tkinter import simpledialog

from datetime import datetime, date
from database import connect_db
import webbrowser
from zoneinfo import ZoneInfo
from security import verify_password, hash_password
from customer_dashboard import show_customer_dashboard
from  driver_dashboard import show_driver_dashboard
from  admin_dashboard import show_admin_dashboard


root =tk.Tk()
root.title(" Nepal_Ride_Taxi Booking System")
root.geometry("1400x900")
root.resizable(False,False)
root.configure(bg ="yellow")

main_frame = tk.Frame(
    root,
    bg = "white",
    width = 1400,
    height = 900,

)
main_frame.place(
    relx = 0.5,
    rely = 0.5,
    anchor = "center"

)
#left section resize image


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

image_path = os.path.join(BASE_DIR, "D:/taxibookingsystem/1st layout.png")

image = Image.open(image_path)
image = image.resize((1400, 900))

bg_image = ImageTk.PhotoImage(
    image,
    master=root
)

image_label = tk.Label(
    main_frame,
    image=bg_image,
    bd=0
)
image_label.place(x=0, y=0)

image_label.image = bg_image

#right Section
right_frame = tk.Frame(
    main_frame,
    bg = "white",
    width = 500,
    height = 650
)
right_frame.place(x=899.99,y=100)
right_frame.pack_propagate(False)
#closed buttom
close_button = tk.Button(
    right_frame,
    text = "x",
    font =("Arial",10),
    bg = "red",
    fg ="green",
    relief = "flat",
    command = root.destroy,
    cursor = "hand2"
)
close_button.place(x=480,y=0)
# login and signup tabs win shi 6
def show_login():
   messagebox.showinfo(
       "Login",
       "Login tab Selected"
   )
def show_signup():
   messagebox.showinfo(
       "Sign Up",
       "Sign up tab selected"
   )

# LOGIN AND SIGNUP TABS

login_tab = tk.Button(
    right_frame,
    text="Login",
    font=("Arial", 12, "bold"),
    bg="#052950",
    fg="white",
    relief="flat",
    command= lambda:show_login()
)
login_tab.place(x=100, y=60, width=100, height=35)

signup_tab = tk.Button(
    right_frame,
    text="Sign Up",
    font=("Arial", 12, "bold"),
    bg="#052950",
    fg="white",
    relief="flat",
    command=lambda: show_signup()
)
signup_tab.place(x=210, y=60, width=100, height=35)


heading = tk.Label(
    right_frame,
    text="Welcome Back!",
    font=("Arial", 25, "bold"),
    fg="#052950",
    bg="white"
)
heading.place(x=120, y=160)

subheading = tk.Label(
    right_frame,
    text="Sign in to book your next ride",
    font=("Arial", 12),
    fg="#052950",
    bg="white"
)
subheading.place(x=150, y=130)


# FORM FRAME

form_frame = tk.Frame(
    right_frame,
    bg="white"
)
form_frame.place(x=60, y=200, width=420, height=500)


# CLEAR FORM

def clear_form():
    for widget in form_frame.winfo_children():
        widget.destroy()


# CREATE ENTRY FIELD

def create_entry(parent, label_text, row, show=None):
    label = tk.Label(
        parent,
        text=label_text,
        font=("Arial", 10),
        bg="white",
        fg="black"
    )
    label.grid(row=row, column=0, sticky="w", pady=5)

    entry = tk.Entry(
        parent,
        font=("Arial", 11),
        width=25,
        show=show
    )
    entry.grid(row=row, column=1, pady=5, sticky="w")

    return entry


# LOGIN FUNCTION

def login_user():
    user_name = user_name_entry.get().strip()
    password = password_entry.get()
    if not user_name or not password:
        messagebox.showwarning(
            "Missing Information", 
            "Please enter your username and password."
        )
        return
    connection = None
    cursor = None
    try:
        connection = connect_db()
        if connection is None:
            messagebox.showerror(
                "Database Error", 
                "Unable to connect to the database."
            )
            return
        cursor = connection.cursor()
        query = """
            SELECT password_hash, salt, role 
            FROM user 
            WHERE user_name = %s 
            """
        cursor.execute(query, (user_name,))
        result = cursor.fetchone()
        if result:
            stored_hash, stored_salt, role = result
            if verify_password(password, stored_hash, stored_salt):
                global current_user_name
                current_user_name = user_name
                if role.lower() == "pending_admin":
                    messagebox.showwarning( 
                    "Approval Pending" 
                    "Your administrator account is waiting for approval. " 
                    "Please contact the existing administrator." 
                    )
                    return
                elif role.lower() == "customer":
                    root.withdraw()
                    show_customer_dashboard(root, user_name, show_login)
                elif role.lower() == "driver":
                    root.withdraw()
                    show_driver_dashboard(root, user_name, show_login)

                elif role.lower() == "admin":
                    root.withdraw()
                    show_admin_dashboard(root, user_name, show_login, review_admin_signups)
                else:
                    messagebox.showerror(
                        "Login Failed", 
                        "This account has an invalid role."
                    )
            else:
                messagebox.showerror(
                    "Login Failed", 
                    "Incorrect password."
                )
        else:
            messagebox.showerror(
                "Login Failed", 
                "Username not found."
            )
    except Exception as e:
        messagebox.showerror(
            "Database Error",
            str(e)
        )
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()




def show_login():
    global user_name_entry, password_entry

    clear_form()

    heading.config(text="Welcome Back!")
    subheading.config(text="Sign in to book your next ride")

    # Username
    user_name_entry = create_entry(
        form_frame,
        "Username:",
        0
    )

    # Password
    password_entry = create_entry(
        form_frame,
        "Password:",
        1,
        show="*"
    )

    # Remember Me
    rememberme_var = tk.BooleanVar()

    remember = tk.Checkbutton(
        form_frame,
        text="Remember me",
        variable=rememberme_var,
        bg="white",
        font=("Arial", 10)
    )

    remember.place(x=200,y=90
    )

    # Login Button
    login_button = tk.Button(
        form_frame,
        text="LOGIN",
        font=("Arial", 12, "bold"),
        bg="yellow",
        fg="black",
        width=25,
        height=2,
        relief="flat",
        command=login_user
    )

    login_button.place(x= 70,y=150
    )

# DRIVER DETAILS
def show_driver_fields():

    global driver_details_frame

    if 'driver_details_frame' in globals():
        if driver_details_frame.winfo_exists():
            driver_details_frame.grid()
            return

    driver_details_frame = tk.Frame(
        form_frame,
        bg="white"
    )

    driver_details_frame.grid(
        row=9,
        column=0,
        columnspan=2,
        sticky="w"
    )

    global licence_entry, vehicle_entry, vehicle_number_entry

    licence_entry = create_entry(
        driver_details_frame, "Licence Number:", 0
    )

    vehicle_entry = create_entry(
        driver_details_frame, "Vehicle Model:", 1
    )

    vehicle_number_entry = create_entry(
        driver_details_frame, "Vehicle Number:", 2
    )



# REGISTER FUNCTION

def register_user():
    full_name = full_name_entry.get().strip()
    user_name = username_entry.get().strip()
    email = email_entry.get().strip()
    phone = phone_entry.get().strip()
    address = address_entry.get().strip()
    gender = gender_var.get()
    role = role_var.get()
    password = reg_password_entry.get()
    confirm_password = confirm_password_entry.get()

    # Required personal and account details
    if not all([full_name, user_name, email, phone, address, password, confirm_password]):
        messagebox.showwarning(
            "Missing Information",
            "Please complete all required fields, including your address."
        )
        return

    # Check that the name contains letters, not numbers or symbols only.
    if not re.fullmatch(r"[^\W\d_]+(?:[ .'-][^\W\d_]+)*", full_name, flags=re.UNICODE):
        messagebox.showerror(
            "Invalid Name",
            "Enter a valid full name using letters and normal name separators only."
        )
        return

    # Username: 3-20 letters, numbers or underscores.
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", user_name):
        messagebox.showerror(
            "Invalid Username",
            "Username must be 3-20 characters and contain only letters, numbers or underscores."
        )
        return

    # Basic email format validation.
    if not re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
        messagebox.showerror("Invalid Email", "Enter a valid email address, for example name@example.com.")
        return

    # Nepal mobile number: 10 digits beginning 96, 97 or 98; +977 is optional.
    phone_digits = re.sub(r"[\s-]", "", phone)
    if not re.fullmatch(r"(?:\+977)?9[678]\d{8}", phone_digits):
        messagebox.showerror(
            "Invalid Phone Number",
            "Enter a valid Nepali mobile number (10 digits, or +977 followed by 10 digits)."
        )
        return

    if password != confirm_password:
        messagebox.showerror(
            "Password Error",
            "Passwords do not match."
        )
        return

    if len(password) < 8:
        messagebox.showwarning(
            "Weak Password",
            "Password must contain at least 8 characters."
        )
        return

    licence = ""
    vehicle_model = ""
    vehicle_number = ""

    if role == "driver":
        licence = licence_entry.get().strip()
        vehicle_model = vehicle_entry.get().strip()
        vehicle_number = vehicle_number_entry.get().strip()

        if not all([licence, vehicle_model, vehicle_number]):
            messagebox.showwarning(
                "Driver Details",
                "Driving licence number, vehicle model and vehicle number are all required for driver registration."
            )
            return

        if len(licence) < 4 or not re.fullmatch(r"[A-Za-z0-9/-]+", licence):
            messagebox.showerror("Invalid Licence", "Enter a valid-looking driving licence number (letters, numbers, / or -).")
            return

        if len(vehicle_model) < 2:
            messagebox.showerror("Invalid Vehicle Model", "Enter a valid vehicle model.")
            return

        if len(vehicle_number) < 4 or not re.fullmatch(r"[A-Za-z0-9 -]+", vehicle_number):
            messagebox.showerror("Invalid Vehicle Number", "Enter a valid vehicle registration number.")
            return

    # Admin registrations must be approved by an existing administrator.
    database_role = "pending_admin" if role == "admin" else role

    password_hash, salt = hash_password(password)

    connection = None
    cursor = None

    try:
        connection = connect_db()

        if connection is None:
            messagebox.showerror(
                "Database Error",
                "Unable to connect to the database."
            )
            return

        cursor = connection.cursor()

        # Prevent duplicate usernames, email addresses and phone numbers.
        cursor.execute(
            "SELECT id FROM user WHERE user_name = %s OR email = %s OR phone = %s LIMIT 1",
            (user_name, email, phone)
        )
        if cursor.fetchone():
            messagebox.showerror(
                "Already Registered",
                "This username, email address or phone number is already registered. Please use different details."
            )
            return

        if role == "driver":
            cursor.execute(
                "SELECT id FROM user WHERE licence_number = %s OR vehicle_number = %s LIMIT 1",
                (licence, vehicle_number)
            )
            if cursor.fetchone():
                messagebox.showerror(
                    "Driver Details Already Registered",
                    "This driving licence or vehicle number is already registered."
                )
                return

        query = """
            INSERT INTO user
            (
                full_name,user_name, email, phone,
                address, gender, password_hash, salt,
                role, licence_number, vehicle_model,
                vehicle_number
            )
            VALUES (%s, %s,%s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s)
        """

        values = (
            full_name,user_name,  email, phone,
            address, gender, password_hash, salt,
            database_role, licence, vehicle_model, vehicle_number
        )


        cursor.execute(query, values)
        connection.commit()

        if role == "admin":
            messagebox.showinfo(
                "Registration Submitted",
                "Your admin registration has been submitted. "
                "You can log in after an existing administrator approves it."
            )
        else:
            messagebox.showinfo(
                "Registration Successful",
                "Your account has been created!"
            )

        show_login()

    except Exception as e:
        if connection:
            connection.rollback()

        messagebox.showerror(
            "Registration Error",
            str(e)
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# SHOW SIGNUP FORM

def show_signup():
    global signup_button
    clear_form()
    heading.config(text="Create Account")
    subheading.config(text="Register to start your journey")

    global full_name_entry
    global username_entry
    global email_entry
    global phone_entry
    global address_entry
    global gender_var
    global role_var
    global reg_password_entry
    global confirm_password_entry

    full_name_entry = create_entry(
        form_frame, "Full Name:", 0
    )
    username_entry = create_entry(
        form_frame, "Username:", 1
    )

   
    email_entry = create_entry(
        form_frame, "Email:", 2
    )

    phone_entry = create_entry(
        form_frame, "Phone Number:", 3
    )

    address_entry = create_entry(
        form_frame, "Address:", 4
    )

    # Gender selection

    tk.Label(
        form_frame,
        text="Gender:",
        font=("Arial", 10),
        bg="white"
    ).grid(row=5, column=0, sticky="w", pady=5)

    gender_var = tk.StringVar(value="Prefer not to say")

    gender_menu = tk.OptionMenu(
        form_frame,
        gender_var,
        "Male",
        "Female",
        "Prefer not to say"
    )
    gender_menu.grid(row=5, column=1, sticky="w")

    # Account type selection

    tk.Label(
        form_frame,
        text="Account Type:",
        font=("Arial", 10),
        bg="white"
    ).grid(row=6, column=0, sticky="w", pady=5)

    role_var = tk.StringVar(value="customer")

    role_menu = tk.OptionMenu(
        form_frame,
        role_var,
        "customer",
        "driver",
        "admin",
        command=lambda value: update_driver_fields(value)
    )
    role_menu.grid(row=6, column=1, sticky="w")

    reg_password_entry = create_entry(
        form_frame, "Password:", 7, show="*"
    )

    confirm_password_entry = create_entry(
        form_frame, "Confirm Password:", 8, show="*"
    )

    signup_button = tk.Button(
        form_frame,
        text="CREATE ACCOUNT",
        font=("Arial", 11, "bold"),
        bg="yellow",
        fg="black",
        width=25,
        height=2,
        relief="flat",
        command=register_user
    )
    signup_button.place(x=90,y=280)

# UPDATE DRIVER FIELDS
def update_driver_fields(value):

    if value == "driver":

        right_frame.config(height=850)
        right_frame.place(x=899.99, y=30)

        form_frame.config(height=700)

        show_driver_fields()

        signup_button.place(x=90, y=400)
        footer.place(x=120, y=780)

    else:

        right_frame.config(height=650)
        right_frame.place(x=899.99, y=100)

        form_frame.config(height=500)

        if 'driver_details_frame' in globals():
            if driver_details_frame.winfo_exists():
                driver_details_frame.grid_remove()

        signup_button.place(x=90, y=280)
        footer.place(x=120, y=550)



# =====================================
# ADMIN SIGNUP APPROVAL
# Add a button in admin_dashboard.py that calls review_admin_signups()
# =====================================

def review_admin_signups():
    """Allow a logged-in administrator to approve or reject admin requests."""
    approval_window = tk.Toplevel(root)
    approval_window.title("Admin Signup Requests")
    approval_window.geometry("1050x500")
    approval_window.configure(bg="white")

    tk.Label(
        approval_window,
        text="Pending Administrator Registrations",
        font=("Arial", 18, "bold"),
        bg="white",
        fg="#052950"
    ).pack(pady=15)

    table_frame = tk.Frame(
        approval_window,
        bg="white"
        )
    table_frame.pack(fill="both", expand=True, padx=15, pady=10)

    columns = ("id", "full_name", "user_name", "email", "phone")
    tree = ttk.Treeview(
        table_frame, 
        columns=columns, 
        show="headings"
        )
    headings = {
        "id": "User ID",
        "full_name": "Full Name",
        "user_name": "Username",
        "email": "Email",
        "phone": "Phone"
    }
    widths = {"id": 70, "full_name": 210, "user_name": 160,
              "email": 260, "phone": 150}

    for column in columns:
        tree.heading(column, text=headings[column])
        tree.column(column, width=widths[column], anchor="center")

    scrollbar = ttk.Scrollbar(
        table_frame, 
        orient="vertical", 
        command=tree.yview
        )
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def load_pending_admins():
        for item in tree.get_children():
            tree.delete(item)

        connection = None
        cursor = None
        try:
            connection = connect_db()
            cursor = connection.cursor()
            cursor.execute("""
                SELECT id, full_name, user_name, email, phone
                FROM user
                WHERE role = 'pending_admin'
                ORDER BY id DESC
            """)
            for record in cursor.fetchall():
                tree.insert("", "end", values=record)
        except Exception as error:
            messagebox.showerror("Database Error", str(error),
                                 parent=approval_window)
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def update_request(approve):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning(
                "Select Request",
                "Please select an admin registration first.",
                parent=approval_window
            )
            return

        record = tree.item(selected[0], "values")
        user_id = record[0]
        username = record[2]
        action = "approve" if approve else "reject"

        if not messagebox.askyesno(
            "Confirm Decision",
            f"Do you want to {action} the admin request for {username}?",
            parent=approval_window
        ):
            return

        connection = None
        cursor = None
        try:
            connection = connect_db()
            cursor = connection.cursor()

            if approve:
                cursor.execute("""
                    UPDATE user
                    SET role = 'admin'
                    WHERE id = %s AND role = 'pending_admin'
                """, (user_id,))
            else:
                cursor.execute("""
                    DELETE FROM user
                    WHERE id = %s AND role = 'pending_admin'
                """, (user_id,))

            connection.commit()

            if cursor.rowcount:
                messagebox.showinfo(
                    "Request Updated",
                    f"Admin request for {username} was {action}d.",
                    parent=approval_window
                )
            else:
                messagebox.showwarning(
                    "Request Not Found",
                    "This request may already have been processed.",
                    parent=approval_window
                )
            load_pending_admins()

        except Exception as error:
            if connection:
                connection.rollback()
            messagebox.showerror("Database Error", str(error),
                                 parent=approval_window)
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    button_frame = tk.Frame(
        approval_window, 
        bg="white"
        )
    button_frame.pack(pady=12)

    tk.Button(
        button_frame, 
        text="APPROVE", 
        width=16,
        bg="#198754", 
        fg="white", 
        font=("Arial", 10, "bold"),
        command=lambda: update_request(True)
    ).pack(side="left", padx=8)

    tk.Button(
        button_frame, 
        text="REJECT", 
        width=16,
        bg="#dc3545", 
        fg="white", 
        font=("Arial", 10, "bold"),
        command=lambda: update_request(False)
    ).pack(side="left", padx=8)

    tk.Button(
        button_frame, 
        text="REFRESH", 
        width=16,
        bg="#052950", 
        fg="white", 
        font=("Arial", 10, "bold"),
        command=load_pending_admins
    ).pack(side="left", padx=8)

    load_pending_admins()


# VIEW DRIVER BOOKINGS

def view_driver_bookings():

    try:
        connection = connect_db()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT booking_id, pickup_location,
                   destination, booking_date,
                   booking_time, status
            FROM booking
            ORDER BY booking_id DESC
        """)

        records = cursor.fetchall()

        cursor.close()
        connection.close()

        show_records_window(
            "Driver Booking Requests",
            records
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


# ACCEPT OR REJECT BOOKING

def update_booking_status(new_status):

    from tkinter import simpledialog

    booking_id = simpledialog.askstring(
        "Booking ID",
        "Enter the Booking ID:"
    )

    if not booking_id:
        return

    try:
        connection = connect_db()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE booking
            SET status = %s
            WHERE booking_id = %s
        """, (new_status, booking_id))

        connection.commit()

        if cursor.rowcount > 0:
            messagebox.showinfo(
                "Booking Updated",
                f"Booking {booking_id} is now {new_status}."
            )
        else:
            messagebox.showwarning(
                "Not Found",
                "Booking ID was not found."
            )

        cursor.close()
        connection.close()

    except Exception as e:
        messagebox.showerror("Error", str(e))




# VIEW CUSTOMERS

def view_all_customers():

    try:
        connection = connect_db()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, user_name, full_name,
                   email, phone
            FROM user
            WHERE role = 'customer'
        """)

        records = cursor.fetchall()

        cursor.close()
        connection.close()

        show_records_window(
            "All Customers",
            records
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


# VIEW DRIVERS

def view_all_drivers():

    try:
        connection = connect_db()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, user_name, full_name,
                   email, phone, licence_number,
                   vehicle_model, vehicle_number
            FROM user
            WHERE role = 'driver'
        """)

        records = cursor.fetchall()

        cursor.close()
        connection.close()

        show_records_window(
            "All Drivers",
            records
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


# VIEW ALL BOOKINGS

def view_all_bookings():

    try:
        connection = connect_db()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT booking_id, pickup_location,
                   destination, booking_date,
                   booking_time, status
            FROM booking
            ORDER BY booking_id DESC
        """)

        records = cursor.fetchall()

        cursor.close()
        connection.close()

        show_records_window(
            "All Bookings",
            records
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))

# =====================================
# DISPLAY DATABASE RECORDS
# =====================================

def show_records_window(window_title, records):

    records_window = tk.Toplevel(root)
    records_window.title(window_title)
    records_window.geometry("1000x600")
    records_window.configure(bg="white")

    tk.Label(
        records_window,
        text=window_title,
        font=("Arial", 20, "bold"),
        bg="white",
        fg="#052950"
    ).pack(pady=15)

    text_frame = tk.Frame(records_window)
    text_frame.pack(
        fill="both",
        expand=True,
        padx=20,
        pady=20
    )

    scrollbar = tk.Scrollbar(text_frame)
    scrollbar.pack(side="right", fill="y")

    records_text = tk.Text(
        text_frame,
        font=("Consolas", 10),
        yscrollcommand=scrollbar.set
    )
    records_text.pack(fill="both", expand=True)

    scrollbar.config(command=records_text.yview)

    if records:
        for record in records:
            records_text.insert(
                tk.END,
                str(record) + "\n\n"
            )
    else:
        records_text.insert(
            tk.END,
            "No records found."
        )

    records_text.config(state="disabled")






footer = tk.Label(
    right_frame,
    text="Your Trusted Taxi Booking Service in Nepal",
    font=("Areal",8),
    fg="black",
    bg="white"
)
footer.place(x=120,y=550)
show_login()
root.mainloop()


