from flask import Flask, render_template, request, redirect, url_for, make_response
import sqlite3
import secrets
import csv
from io import StringIO
from datetime import datetime, timedelta
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

DB_NAME = "database.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@app.route("/")
def home():
    conn = get_db_connection()
    tokens = conn.execute(
        "SELECT * FROM tokens ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return render_template("index.html", tokens=tokens)


@app.route("/create", methods=["GET", "POST"])
def create_token():
    if request.method == "POST":
        token_name = request.form["token_name"].strip()
        token_type = request.form["token_type"].strip()
        location = request.form["location"].strip()

        token_value = secrets.token_urlsafe(16)
        ist_time = (datetime.utcnow() + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO tokens (token_name, token_value, token_type, location, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (token_name, token_value, token_type, location, ist_time)
        )
        conn.commit()
        conn.close()

        return redirect(url_for("home"))

    return render_template("create_token.html")


@app.route("/track/<token_value>")
def track_token(token_value):
    conn = get_db_connection()

    token = conn.execute(
        "SELECT * FROM tokens WHERE token_value = ?",
        (token_value,)
    ).fetchone()

    if token and token["status"] == "active":
        source_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
        user_agent = request.headers.get("User-Agent", "Unknown")
        action = "triggered"
        ist_time = (datetime.utcnow() + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")

        conn.execute(
            """
            INSERT INTO events (token_id, source_ip, user_agent, action, triggered_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (token["id"], source_ip, user_agent, action, ist_time)
        )
        conn.commit()
        conn.close()

        return f"""
        <h3>Honeytoken Triggered</h3>
        <p>Token Name: {token['token_name']}</p>
        <p>Token Type: {token['token_type']}</p>
        <p>Source IP: {source_ip}</p>
        <p>Action logged successfully.</p>
        <p>Triggered At (IST): {ist_time}</p>
        <a href="/">Back to Home</a>
        """

    conn.close()
    return "<h3>Invalid or inactive token</h3><a href='/'>Back to Home</a>", 404


@app.route("/events")
def view_events():
    search = request.args.get("search", "").strip()
    action = request.args.get("action", "").strip()

    conn = get_db_connection()

    query = """
        SELECT events.id,
               tokens.token_name,
               tokens.token_type,
               events.source_ip,
               events.user_agent,
               events.action,
               events.triggered_at
        FROM events
        JOIN tokens ON events.token_id = tokens.id
        WHERE 1=1
    """
    params = []

    if search:
        query += """
            AND (
                tokens.token_name LIKE ?
                OR tokens.token_type LIKE ?
                OR events.source_ip LIKE ?
                OR events.user_agent LIKE ?
            )
        """
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern, search_pattern])

    if action:
        query += " AND events.action = ?"
        params.append(action)

    query += " ORDER BY events.triggered_at DESC"

    events = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "events.html",
        events=events,
        search=search,
        action=action
    )


@app.route("/export/events")
def export_events():
    conn = get_db_connection()
    rows = conn.execute(
        """
        SELECT events.id,
               tokens.token_name,
               tokens.token_type,
               events.source_ip,
               events.user_agent,
               events.action,
               events.triggered_at
        FROM events
        JOIN tokens ON events.token_id = tokens.id
        ORDER BY events.triggered_at DESC
        """
    ).fetchall()
    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Event ID",
        "Token Name",
        "Token Type",
        "Source IP",
        "User Agent",
        "Action",
        "Triggered At (IST)"
    ])

    for row in rows:
        writer.writerow([
            row["id"],
            row["token_name"],
            row["token_type"],
            row["source_ip"],
            row["user_agent"],
            row["action"],
            row["triggered_at"]
        ])

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=events_report.csv"
    response.headers["Content-type"] = "text/csv"
    return response


@app.route("/delete/<int:token_id>", methods=["POST"])
def delete_token(token_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM tokens WHERE id = ?", (token_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("home"))


@app.route("/toggle/<int:token_id>", methods=["POST"])
def toggle_token(token_id):
    conn = get_db_connection()

    token = conn.execute(
        "SELECT status FROM tokens WHERE id = ?",
        (token_id,)
    ).fetchone()

    if token:
        new_status = "inactive" if token["status"] == "active" else "active"
        conn.execute(
            "UPDATE tokens SET status = ? WHERE id = ?",
            (new_status, token_id)
        )
        conn.commit()

    conn.close()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)