# Note: Portions of boilerplate structure and UI styling were assisted by Gemini AI,
# adapted and integrated by the author in accordance with CS50x Final Project guidelines.

import os
from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import login_required

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///shelflog.db")

GENRES = ["Fiction", "Fantasy", "Sci-Fi", "Non-Fiction", "Self-Development", "Biography", "History", "Technology"]
STATUSES = ["Reading", "Completed", "Want to Read"]


@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    user_id = session["user_id"]
    status_filter = request.args.get("status", "All")
    search_query = request.args.get("q", "").strip()

    query = "SELECT * FROM books WHERE user_id = ?"
    params = [user_id]

    if status_filter in STATUSES:
        query += " AND status = ?"
        params.append(status_filter)

    if search_query:
        query += " AND (title LIKE ? OR author LIKE ?)"
        like_term = f"%{search_query}%"
        params.extend([like_term, like_term])

    query += " ORDER BY CASE status WHEN 'Reading' THEN 1 WHEN 'Want to Read' THEN 2 ELSE 3 END, created_at DESC"
    books = db.execute(query, *params)

    user = db.execute("SELECT username, yearly_goal FROM users WHERE id = ?", user_id)[0]
    all_books = db.execute("SELECT status, total_pages, pages_read FROM books WHERE user_id = ?", user_id)

    total_books = len(all_books)
    completed_books = sum(1 for b in all_books if b["status"] == "Completed")
    reading_books = sum(1 for b in all_books if b["status"] == "Reading")
    total_pages_read = sum(b["pages_read"] for b in all_books)

    goal = user["yearly_goal"] if user["yearly_goal"] > 0 else 1
    goal_percent = min(100, round((completed_books / goal) * 100))

    return render_template(
        "index.html",
        books=books,
        username=user["username"],
        yearly_goal=user["yearly_goal"],
        goal_percent=goal_percent,
        total_books=total_books,
        completed_books=completed_books,
        reading_books=reading_books,
        total_pages_read=total_pages_read,
        status_filter=status_filter,
        search_query=search_query,
        genres=GENRES,
        statuses=STATUSES,
    )


@app.route("/add", methods=["POST"])
@login_required
def add_book():
    user_id = session["user_id"]
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    genre = request.form.get("genre", "Fiction")
    status = request.form.get("status", "Want to Read")
    notes = request.form.get("notes", "").strip()

    try:
        total_pages = max(1, int(request.form.get("total_pages", 100)))
        pages_read = max(0, int(request.form.get("pages_read", 0)))
        rating = min(5, max(0, int(request.form.get("rating", 0))))
    except ValueError:
        flash("Please enter valid numeric values for pages and rating.", "danger")
        return redirect("/")

    if not title or not author:
        flash("Book title and author are required.", "danger")
        return redirect("/")

    if status == "Completed":
        pages_read = total_pages
    elif pages_read >= total_pages:
        pages_read = total_pages
        status = "Completed"

    db.execute(
        "INSERT INTO books (user_id, title, author, genre, total_pages, pages_read, status, rating, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        user_id, title, author, genre, total_pages, pages_read, status, rating, notes
    )
    flash(f"Added '{title}' to your shelf!", "success")
    return redirect("/")


@app.route("/update/<int:book_id>", methods=["POST"])
@login_required
def update_book(book_id):
    user_id = session["user_id"]
    rows = db.execute("SELECT * FROM books WHERE id = ? AND user_id = ?", book_id, user_id)
    if not rows:
        flash("Book not found.", "danger")
        return redirect("/")

    book = rows[0]
    status = request.form.get("status", book["status"])
    try:
        pages_read = max(0, int(request.form.get("pages_read", book["pages_read"])))
        rating = min(5, max(0, int(request.form.get("rating", book["rating"]))))
    except ValueError:
        flash("Invalid input.", "danger")
        return redirect("/")

    if status == "Completed":
        pages_read = book["total_pages"]
    elif pages_read >= book["total_pages"]:
        pages_read = book["total_pages"]
        status = "Completed"

    db.execute(
        "UPDATE books SET status = ?, pages_read = ?, rating = ? WHERE id = ? AND user_id = ?",
        status, pages_read, rating, book_id, user_id
    )
    flash(f"Updated '{book['title']}'.", "info")
    return redirect("/")


@app.route("/delete/<int:book_id>", methods=["POST"])
@login_required
def delete_book(book_id):
    user_id = session["user_id"]
    db.execute("DELETE FROM books WHERE id = ? AND user_id = ?", book_id, user_id)
    flash("Book removed from shelf.", "warning")
    return redirect("/")


@app.route("/goal", methods=["POST"])
@login_required
def update_goal():
    user_id = session["user_id"]
    try:
        goal = max(1, min(500, int(request.form.get("yearly_goal", 24))))
        db.execute("UPDATE users SET yearly_goal = ? WHERE id = ?", goal, user_id)
        flash(f"Yearly reading goal updated to {goal} books!", "success")
    except ValueError:
        flash("Invalid goal value.", "danger")
    return redirect("/")


@app.route("/analytics")
@login_required
def analytics():
    user_id = session["user_id"]
    genre_rows = db.execute(
        "SELECT genre, COUNT(*) AS count, SUM(pages_read) AS pages FROM books WHERE user_id = ? GROUP BY genre ORDER BY count DESC",
        user_id
    )
    status_rows = db.execute(
        "SELECT status, COUNT(*) AS count FROM books WHERE user_id = ? GROUP BY status",
        user_id
    )
    top_rated = db.execute(
        "SELECT title, author, genre, rating FROM books WHERE user_id = ? AND rating > 0 ORDER BY rating DESC, title ASC LIMIT 5",
        user_id
    )
    return render_template("analytics.html", genre_rows=genre_rows, status_rows=status_rows, top_rated=top_rated)


@app.route("/seed", methods=["POST"])
@login_required
def seed_sample():
    user_id = session["user_id"]
    samples = [
        ("Atomic Habits", "James Clear", "Self-Development", 320, 320, "Completed", 5, "Great framework on 1% daily improvements."),
        ("Percy Jackson: The Lightning Thief", "Rick Riordan", "Fantasy", 377, 377, "Completed", 5, "Fast-paced mythology adventure."),
        ("Clean Code", "Robert C. Martin", "Technology", 464, 210, "Reading", 4, "Essential practices for readable software."),
        ("Dune", "Frank Herbert", "Sci-Fi", 688, 0, "Want to Read", 0, "Next big sci-fi read on the list.")
    ]
    for title, author, genre, total_pages, pages_read, status, rating, notes in samples:
        db.execute(
            "INSERT INTO books (user_id, title, author, genre, total_pages, pages_read, status, rating, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            user_id, title, author, genre, total_pages, pages_read, status, rating, notes
        )
    flash("Loaded 4 sample books into your shelf!", "success")
    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Please provide both username and password.", "danger")
            return render_template("login.html")

        rows = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            flash("Invalid username or password.", "danger")
            return render_template("login.html")

        session["user_id"] = rows[0]["id"]
        return redirect("/")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("register.html")
        if password != confirmation:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        try:
            new_id = db.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)",
                username, generate_password_hash(password)
            )
        except ValueError:
            flash("Username already taken.", "danger")
            return render_template("register.html")

        session["user_id"] = new_id
        flash("Welcome to ShelfLog!", "success")
        return redirect("/")
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/intro")
def intro():
    return open("intro.html").read()
