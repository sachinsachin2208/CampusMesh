from flask import Flask, render_template, request, jsonify
from pathlib import Path
from contextlib import closing
import sqlite3

app = Flask(__name__)
DATABASE = Path(__file__).resolve().parent / "campus.db"


def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def create_table():
    with closing(get_db()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                teach TEXT NOT NULL,
                learn TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS help_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                topic TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                help_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                message TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                item TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Available'
            );

            CREATE TABLE IF NOT EXISTS borrow_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource_id INTEGER NOT NULL,
                borrower TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                organizer TEXT NOT NULL,
                event_date TEXT NOT NULL,
                venue TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS event_joins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                student_name TEXT NOT NULL,
                UNIQUE(event_id, student_name)
            );
        """)


def get_data():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def text_field(data, key):
    value = data.get(key)
    return value.strip() if isinstance(value, str) else ""


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/students", methods=["GET", "POST"])
def students():
    with closing(get_db()) as db, db:
        if request.method == "POST":
            data = get_data()
            name = text_field(data, "name")
            teach = text_field(data, "teach")
            learn = text_field(data, "learn")

            if not name or not teach or not learn:
                return jsonify(message="Fill all fields."), 400

            db.execute(
                "INSERT INTO students (name, teach, learn) VALUES (?, ?, ?)",
                (name, teach, learn)
            )
            return jsonify(message="Profile saved successfully!")

        rows = db.execute(
            "SELECT * FROM students ORDER BY id DESC"
        ).fetchall()
        return jsonify([dict(row) for row in rows])


@app.route("/help", methods=["GET", "POST"])
def help_requests():
    with closing(get_db()) as db, db:
        if request.method == "POST":
            data = get_data()
            name = text_field(data, "name")
            topic = text_field(data, "topic")

            if not name or not topic:
                return jsonify(message="Fill both fields."), 400

            db.execute(
                "INSERT INTO help_requests (name, topic) VALUES (?, ?)",
                (name, topic)
            )
            return jsonify(message="Help request posted!")

        rows = db.execute(
            "SELECT * FROM help_requests ORDER BY id DESC"
        ).fetchall()

        results = []
        for row in rows:
            item = dict(row)
            replies = db.execute(
                "SELECT name, message FROM replies WHERE help_id = ?",
                (row["id"],)
            ).fetchall()
            item["replies"] = [dict(reply) for reply in replies]
            results.append(item)

        return jsonify(results)


@app.route("/replies", methods=["POST"])
def add_reply():
    data = get_data()
    help_id = data.get("help_id")
    name = text_field(data, "name")
    message = text_field(data, "message")

    if not help_id or not name or not message:
        return jsonify(message="Fill all fields."), 400

    with closing(get_db()) as db, db:
        row = db.execute(
            "SELECT id FROM help_requests WHERE id = ?",
            (help_id,)
        ).fetchone()

        if row is None:
            return jsonify(message="Request not found."), 404

        db.execute(
            "INSERT INTO replies (help_id, name, message) VALUES (?, ?, ?)",
            (help_id, name, message)
        )

    return jsonify(message="Reply saved!")


@app.route("/resources", methods=["GET", "POST"])
def resources():
    with closing(get_db()) as db, db:
        if request.method == "POST":
            data = get_data()
            name = text_field(data, "name")
            item = text_field(data, "item")

            if not name or not item:
                return jsonify(message="Fill both fields."), 400

            db.execute(
                "INSERT INTO resources (name, item) VALUES (?, ?)",
                (name, item)
            )
            return jsonify(message="Resource posted!")

        rows = db.execute(
            "SELECT * FROM resources ORDER BY id DESC"
        ).fetchall()
        return jsonify([dict(row) for row in rows])


@app.route("/borrow", methods=["GET", "POST"])
def borrow_requests():
    with closing(get_db()) as db, db:
        if request.method == "POST":
            data = get_data()
            resource_id = data.get("resource_id")
            borrower = text_field(data, "borrower")

            if not resource_id or not borrower:
                return jsonify(message="Fill all fields."), 400

            resource = db.execute(
                "SELECT * FROM resources WHERE id = ?",
                (resource_id,)
            ).fetchone()

            if resource is None:
                return jsonify(message="Resource not found."), 404

            if resource["status"] != "Available":
                return jsonify(message="Item is unavailable."), 400

            existing = db.execute(
                """
                SELECT id FROM borrow_requests
                WHERE resource_id = ? AND borrower = ?
                AND status = 'Pending'
                """,
                (resource_id, borrower)
            ).fetchone()

            if existing:
                return jsonify(message="Request already pending."), 400

            db.execute(
                """
                INSERT INTO borrow_requests (resource_id, borrower)
                VALUES (?, ?)
                """,
                (resource_id, borrower)
            )
            return jsonify(message="Borrow request sent!")

        rows = db.execute("""
            SELECT b.id, b.borrower, b.status,
                   r.item, r.name AS owner
            FROM borrow_requests b
            JOIN resources r ON b.resource_id = r.id
            ORDER BY b.id DESC
        """).fetchall()

        return jsonify([dict(row) for row in rows])


@app.route("/borrow/<int:request_id>", methods=["POST"])
def update_borrow(request_id):
    action = get_data().get("action")

    if action not in ("Accept", "Reject", "Return"):
        return jsonify(message="Invalid action."), 400

    with closing(get_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")

        row = db.execute(
            "SELECT * FROM borrow_requests WHERE id = ?",
            (request_id,)
        ).fetchone()

        if row is None:
            return jsonify(message="Request not found."), 404

        resource_id = row["resource_id"]

        if action == "Accept":
            if row["status"] != "Pending":
                return jsonify(message="Request is not pending."), 400

            updated = db.execute(
                """
                UPDATE resources SET status = 'Borrowed'
                WHERE id = ? AND status = 'Available'
                """,
                (resource_id,)
            )

            if updated.rowcount == 0:
                return jsonify(message="Item is unavailable."), 400

            db.execute(
                "UPDATE borrow_requests SET status = 'Accepted' WHERE id = ?",
                (request_id,)
            )
            db.execute(
                """
                UPDATE borrow_requests SET status = 'Rejected'
                WHERE resource_id = ? AND status = 'Pending'
                """,
                (resource_id,)
            )
            return jsonify(message="Borrow request accepted!")

        if action == "Reject":
            if row["status"] != "Pending":
                return jsonify(message="Request is not pending."), 400

            db.execute(
                "UPDATE borrow_requests SET status = 'Rejected' WHERE id = ?",
                (request_id,)
            )
            return jsonify(message="Request rejected.")

        if row["status"] != "Accepted":
            return jsonify(message="Item has not been borrowed."), 400

        db.execute(
            "UPDATE borrow_requests SET status = 'Returned' WHERE id = ?",
            (request_id,)
        )
        db.execute(
            "UPDATE resources SET status = 'Available' WHERE id = ?",
            (resource_id,)
        )
        return jsonify(message="Item returned successfully!")


# Campus Events Hub

@app.route("/events", methods=["GET", "POST"])
def events():
    with closing(get_db()) as db, db:
        if request.method == "POST":
            data = get_data()
            title = text_field(data, "title")
            organizer = text_field(data, "organizer")
            event_date = text_field(data, "event_date")
            venue = text_field(data, "venue")

            if not all([title, organizer, event_date, venue]):
                return jsonify(message="Fill all event details."), 400

            db.execute(
                """
                INSERT INTO events (title, organizer, event_date, venue)
                VALUES (?, ?, ?, ?)
                """,
                (title, organizer, event_date, venue)
            )
            return jsonify(message="Event created!")

        rows = db.execute("""
            SELECT e.*,
                   COUNT(j.id) AS joined_count
            FROM events e
            LEFT JOIN event_joins j ON e.id = j.event_id
            GROUP BY e.id
            ORDER BY e.event_date
        """).fetchall()

        return jsonify([dict(row) for row in rows])


@app.route("/events/<int:event_id>/join", methods=["POST"])
def join_event(event_id):
    name = text_field(get_data(), "name")

    if not name:
        return jsonify(message="Enter your name."), 400

    with closing(get_db()) as db, db:
        event = db.execute(
            "SELECT id FROM events WHERE id = ?",
            (event_id,)
        ).fetchone()

        if event is None:
            return jsonify(message="Event not found."), 404

        try:
            db.execute(
                "INSERT INTO event_joins (event_id, student_name) VALUES (?, ?)",
                (event_id, name)
            )
        except sqlite3.IntegrityError:
            return jsonify(message="This name already joined."), 400

        return jsonify(message="Successfully joined the event!")


if __name__ == "__main__":
    create_table()
    app.run()