# Honeytoken Generator & Tracker

A simple cybersecurity project built with Flask and SQLite that generates honeytokens, tracks when they are triggered, and displays the events in a dashboard.

## Project Overview

This project helps detect suspicious activity by creating fake digital assets called honeytokens. If someone interacts with a honeytoken, the system records the event and stores details such as the source IP, user agent, action, and trigger time.

## Features

- Create honeytokens from a web dashboard
- Store token details in SQLite
- Trigger tokens using a unique tracking URL
- Record trigger events automatically
- View all triggered events in a dashboard
- Search and filter event logs
- Activate or deactivate tokens
- Delete tokens
- Export event logs as CSV
- Responsive web interface using HTML and CSS

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Jinja2

## Project Structure

```text
honeytoken-tracker/
│
├── app.py
├── config.py
├── init_db.py
├── database.db
├── requirements.txt
├── README.md
├── templates/
│   ├── index.html
│   ├── create_token.html
│   └── events.html
└── static/
    └── style.css
```

## Database Tables

### tokens
Stores the generated honeytokens.

Fields:
- id
- token_name
- token_value
- token_type
- location
- status
- created_at

### events
Stores logs when a token is triggered.

Fields:
- id
- token_id
- source_ip
- user_agent
- action
- triggered_at

## Installation

1. Clone or download the project folder.
2. Open a terminal inside the project directory.
3. Create a virtual environment:

```bash
python -m venv venv
```

4. Activate the virtual environment:

### Windows
```bash
venv\Scripts\activate
```

### Linux / Mac
```bash
source venv/bin/activate
```

5. Install dependencies:

```bash
pip install flask
```

6. Save dependencies:

```bash
pip freeze > requirements.txt
```

## How to Run

1. Initialize the database:

```bash
python init_db.py
```

2. Start the Flask app:

```bash
python app.py
```

3. Open the browser and go to:

```text
http://127.0.0.1:5000/
```

## How to Use

1. Open the home page.
2. Click **Create New Token**.
3. Fill in token name, token type, and location.
4. Submit the form to generate a token.
5. Click the tracking URL to simulate a token trigger.
6. Open **View Events** to see logged trigger events.
7. Use search and filter options to analyze logs.
8. Download the event history using the CSV export link.

## Example Use Cases

- Detect unauthorized access to hidden URLs
- Track fake API key exposure
- Monitor suspicious interaction with decoy resources
- Demonstrate deception technology in cybersecurity projects

## Future Improvements

- Email alerts on token trigger
- User login and admin authentication
- Token editing
- Dashboard charts
- Alert severity levels
- Integration with SIEM tools

## Author
rudrajit pramanik

## License

This project is for educational use.
