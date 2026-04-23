from flask import Flask, render_template, request, redirect, url_for, make_response, g
import sqlite3
import secrets
import csv
from io import StringIO
from datetime import datetime, timedelta
from config import Config
import os
import threading
import time
from pyngrok import ngrok, conf, installer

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
    return render_template("index.html", tokens=tokens, public_url=g.get('PUBLIC_URL', request.host_url.rstrip('/')))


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

    base_url = 'http://172.30.185.251:5000'
    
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
        <!DOCTYPE html>
<html>
<head>
    <title>Token Triggered</title>
    <link href='https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;display=swap' rel='stylesheet'>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: linear-gradient(135deg, #1e1b4b, #2d1b69); color: white; padding: 2rem; min-height: 100vh; display: flex; align-items: center; justify-content: center; }}
        .card {{ background: rgba(30,27,75,0.95); border-radius: 20px; padding: 3rem; max-width: 500px; width: 90vw; box-shadow: 0 20px 40px rgba(0,0,0,0.3); backdrop-filter: blur(20px); border: 1px solid rgba(255,255,255,0.1); }}
        h1 {{ color: #00d4aa; margin-bottom: 1rem; }}
        .info {{ background: rgba(0,212,170,0.1); padding: 1rem; border-radius: 12px; margin: 1rem 0; }}
        .token-url {{ background: #000; padding: 1rem; border-radius: 8px; font-family: monospace; word-break: break-all; margin: 1rem 0; }}
        a {{ color: #6750a4; text-decoration: none; }}
        @media (max-width: 600px) {{ .card {{ padding: 2rem 1.5rem; }} }}
    </style>
</head>
<body>
    <div class='card'>
        <h1><i class='fas fa-exclamation-triangle'></i> Honeytoken Triggered!</h1>
        <div class='info'>
            <strong>Token:</strong> {token['token_name']} ({token['token_type']})<br>
            <strong>IP:</strong> {source_ip}<br>
            <strong>Agent:</strong> {user_agent[:100]}...<br>
            <strong>Time (IST):</strong> {ist_time}
        </div>
        <div>
            <strong>Share this tracking URL:</strong><br>
            <div class='token-url'>{base_url}/track/{token_value}</div>
            <button onclick='navigator.clipboard.writeText(`{base_url}/track/{token_value}`);this.textContent="Copied!"' style='padding:0.75rem 1.5rem;background:#6750a4;color:white;border:none;border-radius:8px;cursor:pointer;font-family:Inter;'>Copy URL</button>
        </div>
        <p style='margin-top:2rem'><a href='/'>← Back to Dashboard</a></p>
    </div>
</body>
</html>
        """

    conn.close()
    return f"""
    <!DOCTYPE html>
<html>
<head>
    <title>Invalid Token</title>
    <style>body {{background:#1e1b4b;color:white;padding:2rem;text-align:center;}} .card {{background:rgba(30,27,75,0.95);padding:2rem;border-radius:20px;max-width:400px;margin:2rem auto;}}</style>
</head>
<body>
    <div class='card'>
        <h1 style='color:#ef5350'>🚫 Invalid Token</h1>
        <p>Token inactive or not found.</p>
        <a href='/'>Back to Dashboard</a>
    </div>
</body>
</html>
    """, 404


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


def setup_ngrok():
    try:
        # Install ngrok if not present
        installer.install_ngrok()
        
        # Kill any existing tunnels
        ngrok.kill()
        
        # Create tunnel
        tunnel = ngrok.connect(5000, bind_tls=True)
        public_url = tunnel.public_url
        
        print(f"🌐 Public URL: {public_url}")
        print(f"📱 Token URLs accessible from ANY device!")
        
        g.PUBLIC_URL = public_url
        return public_url
    except Exception as e:
        print(f"⚠️ Ngrok error (continuing local): {e}")
        g.PUBLIC_URL = None
        return None

with app.app_context():
    setup_ngrok()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
