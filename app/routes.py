from __future__ import annotations

from flask import Flask, render_template, request, redirect, url_for, session, flash
from .db import get_connection

app = Flask(__name__)


@app.context_processor
def inject_global_data():
    return dict(user_authenticated="user_id" in session)


@app.route("/")
def index():
    return render_template("index.html", active_page="index")


@app.route("/hikes")
def hikes():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, slug, name, location, difficulty, duration_hours_min AS durationMin,
                   duration_hours_max AS durationMax, price, description, image_url
            FROM hikes
            ORDER BY name
            """
        )
        hikes = cur.fetchall()
    return render_template("hikes.html", active_page="hikes", hikes=hikes)


@app.route("/about")
def about():
    return render_template("about.html", active_page="about")


@app.route("/book", methods=["GET", "POST"])
def book():
    message = None
    status = None
    selected_slug = request.args.get("hike")

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, slug, name, price, image_url FROM hikes ORDER BY name"
        )
        all_hikes = cur.fetchall()
    selected_hike = None
    if selected_slug:
        for h in all_hikes:
            if h["slug"] == selected_slug:
                selected_hike = h
                break

    if request.method == "POST":
        hike_slug = request.form.get("hike_slug")
        name = request.form.get("name")
        email = request.form.get("email")
        date = request.form.get("date")
        guests = request.form.get("guests")

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, slug, name, price, image_url FROM hikes WHERE slug=?", (hike_slug,))
            selected_hike = cur.fetchone()

        if not selected_hike:
            message = "Error: Please select a valid hike."
            status = "error"
        else:
            try:
                guests_count = int(guests)
                total_price = selected_hike["price"] * guests_count

                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute(
                        """
                        INSERT INTO bookings (hike_id, customer_name, customer_email, date, guests, total_price)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            selected_hike["id"],
                            name,
                            email,
                            date,
                            guests_count,
                            total_price,
                        ),
                    )
                    conn.commit()

                message = (
                    f"Booking Confirmed! You have successfully booked {selected_hike['name']} for {guests} guests on {date}. "
                    f"Total estimated fee: PHP {total_price}. We look forward to seeing you!"
                )
                status = "success"
                selected_slug = None
            except ValueError:
                message = "Error: Invalid number of guests."
                status = "error"

    return render_template(
        "book.html",
        active_page="book",
        hikes=all_hikes,
        message=message,
        status=status,
        selected_slug=selected_slug,
        selected_hike=selected_hike,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        flash("You are already logged in.", "success")
        return redirect(url_for("profile"))

    message = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        # Check if fields are not empty
        if not email or not password:
            message = "Please enter both email and password."
        # Accept any email and password combination
        elif email and password:
            session["user_id"] = email
            session.permanent = True  # Make session persistent
            flash(f"Welcome back, {email}!", "success")
            return redirect(url_for("profile"))
        else:
            message = "Please enter valid email and password."

    return render_template("login.html", active_page="login", message=message)


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been successfully logged out.", "success")
    return redirect(url_for("index"))


@app.route("/profile")
def profile():
    if "user_id" not in session:
        flash("Please log in to view your profile.", "error")
        return redirect(url_for("login"))

    user_email = session["user_id"]

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT b.id, h.name AS hike_name, b.date, b.guests, b.total_price
            FROM bookings b
            JOIN hikes h ON h.id = b.hike_id
            WHERE b.customer_email = ?
            ORDER BY b.date DESC
            """,
            (user_email,),
        )
        user_bookings = cur.fetchall()

    return render_template(
        "profile.html",
        active_page="profile",
        user_email=user_email,
        bookings=user_bookings,
    )


