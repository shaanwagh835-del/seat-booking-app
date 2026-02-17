from datetime import datetime, timedelta
from flask import Flask, render_template_string, request, session, redirect, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "super-secret-key-change-this"


# ---------------------------------------------
# DATABASE SETUP
# ---------------------------------------------

def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        name TEXT,
        date TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()


# ---------------------------------------------
# LOGIN PAGE
# ---------------------------------------------

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Login</title>
<style>
body { font-family: Arial; background:#eef2f5; }
.box {
    width: 350px; margin: 100px auto; background:white; padding:25px;
    border-radius:10px; box-shadow:0 0 12px rgba(0,0,0,0.15);
    text-align:center;
}
input { width:90%; padding:10px; margin-top:10px; }
button { padding:10px 20px; background:#003366; color:white; border:none; }
.error { color:red; margin-top:10px; }
</style>
</head>
<body>
<div class="box">
<h2>Seat Booking Login</h2>
<form method="POST">
<input type="email" name="email" placeholder="Enter email" required>
<button type="submit">Login</button>
</form>
{% if error %}<p class="error">{{error}}</p>{% endif %}
</div>
</body>
</html>
"""


@app.route("/login", methods=["GET", "POST"])
def login():
    if "email" in session:
        return redirect("/")

    if request.method == "POST":
        email = request.form.get("email").strip().lower()
        if email == "":
            return render_template_string(LOGIN_HTML, error="Enter a valid email.")

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT OR IGNORE INTO users (email) VALUES (?)", (email,))
        conn.commit()
        conn.close()

        session["email"] = email
        return redirect("/")

    return render_template_string(LOGIN_HTML, error=None)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------------------------------------
# MAIN DASHBOARD HTML
# ---------------------------------------------

MAIN_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Seat Booking</title>
<style>
body { font-family:Arial; background:#f4f6f9; margin:0; padding:0; }
.container {
    width:75%; margin:30px auto; background:white; padding:20px;
    border-radius:10px; box-shadow:0 0 12px rgba(0,0,0,0.15);
}
h1 { text-align:center; color:#003366; }
form { text-align:center; margin-bottom:20px; }
select, button { padding:8px 12px; margin:6px; }
table { width:100%; border-collapse:collapse; margin-top:15px; }
th, td { border:1px solid #ddd; padding:8px; text-align:center; }
th { background:#003366; color:white; }
.edit-btn, .delete-btn {
    padding:5px 10px; font-size:12px; border:none; color:white; cursor:pointer;
}
.edit-btn { background:#008CBA; }
.delete-btn { background:#d9534f; }
.userbar {
    text-align:right; font-size:14px; margin-bottom:10px;
}
.userbar a { color:#003366; }
</style>
</head>
<body>

<div class="container">

<div class="userbar">
Logged in as {{email}} | <a href="/logout">Logout</a>
</div>

<h1>Hybrid Seat Booking</h1>

<form method="POST">
<select name="name" required>
{% for member in members %}
<option value="{{member}}">{{member}}</option>
{% endfor %}
</select>

<select name="date" required>
{% for d,val in days.items() %}
<option value="{{val}}">{{d}} - {{val}}</option>
{% endfor %}
</select>

<button type="submit">Book Seat</button>
</form>

<h2>Weekly Overview</h2>

{% for day, actual_date in days.items() %}
<h3>{{day}} - {{actual_date}} ({{counts[actual_date]}} / 10)</h3>

<table>
<tr><th>Name</th><th>Actions</th></tr>

{% for entry in bookings[actual_date] %}
<tr>
<td>{{entry.name}}</td>
<td>

{% if entry.email == email %}
<a href="/edit/{{entry.id}}"><button class="edit-btn">Edit</button></a>
<a href="/delete/{{entry.id}}"><button class="delete-btn">Delete</button></a>
{% else %}
-
{% endif %}
</td>
</tr>
{% endfor %}

</table>
{% endfor %}

</div>

</body>
</html>
"""


# ---------------------------------------------
# HOME PAGE
# ---------------------------------------------

TEAM_MEMBERS = [
    "Suresh", "Avishek", "Yashodip", "Shantanu", "Sanju",
    "Akshay", "Abhishek", "Kamakhya", "Ashesh", "Nibedita",
    "Robby", "Manish", "Dhiraj", "Mohini"
]


@app.route("/", methods=["GET", "POST"])
def home():
    if "email" not in session:
        return redirect("/login")

    email = session["email"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Handle booking
    if request.method == "POST":
        name = request.form["name"]
        selected_date = request.form["date"]

        # Check seat limit
        c.execute("SELECT COUNT(*) FROM bookings WHERE date=?", (selected_date,))
        count_today = c.fetchone()[0]

        if count_today >= 10:
            conn.close()
            return "Seats full for " + selected_date

        # Insert booking
        c.execute("INSERT INTO bookings (email, name, date) VALUES (?, ?, ?)",
                  (email, name, selected_date))
        conn.commit()

    # Generate Monday–Friday dates
    today = datetime.today()
    start = today - timedelta(days=today.weekday())

    days = {}
    for i in range(5):
        d = start + timedelta(days=i)
        days[d.strftime("%A")] = d.strftime("%d-%m-%y")

    # Fetch all bookings
    bookings = {date: [] for date in days.values()}
    counts = {}

    for d in days.values():
        c.execute("SELECT id, email, name FROM bookings WHERE date=?", (d,))
        rows = c.fetchall()
        bookings[d] = [{"id": r[0], "email": r[1], "name": r[2]} for r in rows]
        counts[d] = len(rows)

    conn.close()

    return render_template_string(
        MAIN_HTML,
        email=email,
        members=TEAM_MEMBERS,
        days=days,
        bookings=bookings,
        counts=counts
    )


# ---------------------------------------------
# EDIT BOOKING
# ---------------------------------------------

EDIT_HTML = """
<!DOCTYPE html>
<html>
<head><title>Edit Booking</title></head>
<body>
<h2>Edit Booking</h2>
<form method="POST">
<select name="date" required>
{% for d,val in days.items() %}
<option value="{{val}}">{{d}} - {{val}}</option>
{% endfor %}
</select>
<button type="submit">Save</button>
</form>
</body>
</html>
"""


@app.route("/edit/<int:booking_id>", methods=["GET", "POST"])
def edit_booking(booking_id):
    if "email" not in session:
        return redirect("/login")

    email = session["email"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Check ownership
    c.execute("SELECT email FROM bookings WHERE id=?", (booking_id,))
    row = c.fetchone()

    if not row or row[0] != email:
        conn.close()
        return "Not authorized."

    # Build week calendar again
    today = datetime.today()
    start = today - timedelta(days=today.weekday())
    days = {}
    for i in range(5):
        d = start + timedelta(days=i)
        days[d.strftime("%A")] = d.strftime("%d-%m-%y")

    if request.method == "POST":
        new_date = request.form["date"]
        c.execute("UPDATE bookings SET date=? WHERE id=?", (new_date, booking_id))
        conn.commit()
        conn.close()
        return redirect("/")

    conn.close()
    return render_template_string(EDIT_HTML, days=days)


# ---------------------------------------------
# DELETE BOOKING
# ---------------------------------------------

@app.route("/delete/<int:booking_id>")
def delete_booking(booking_id):
    if "email" not in session:
        return redirect("/login")

    email = session["email"]

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT email FROM bookings WHERE id=?", (booking_id,))
    row = c.fetchone()

    if not row or row[0] != email:
        conn.close()
        return "Not authorized."

    c.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()

    return redirect("/")


# ---------------------------------------------
# RUN APP
# ---------------------------------------------

if __name__ == "__main__":
    app.run(debug=False)