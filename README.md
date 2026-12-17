# BloodBridge – Blood Bank Management System

BloodBridge is a beginner-friendly Flask and SQLite academic project for coordinating voluntary donor availability, recipient requests, and demonstration inventory records. The project is **not a certified blood-bank platform** and must not be used to make clinical compatibility, donor eligibility, testing, inventory-release, or transfusion decisions.

## Features

- Separate donor, recipient, and administrator accounts with role-protected dashboards.
- Password hashing, Flask sessions, backend validation, parameterized SQLite queries, and CSRF protection.
- Donor profile and availability management, donation history, and privacy-conscious search (phone numbers are never shown in donor search).
- Recipient request submission and status tracking.
- Admin donor/recipient management, request approval/rejection, stock updates, and verified donation record entry.
- Contact form stored locally in SQLite; no email or paid services are required.
- Responsive HTML/CSS/JavaScript interface.

## Project layout

```text
BloodBridge/
├── app.py                  # Flask application factory and CLI commands
├── config.py               # Environment-backed settings
├── database.py             # SQLite schema and connection helpers
├── models/security.py      # Validation and authorization helpers
├── routes/                 # Authentication, public, donor, recipient, and admin routes
├── templates/              # Jinja pages for each role and public page
├── static/css/style.css    # Responsive red-and-white design
├── static/js/app.js        # Small-screen navigation
├── instance/               # Local SQLite database (not included in source ZIP)
├── tests/                  # Standard-library unittest workflow tests
├── requirements.txt
└── .env.example
```

## Setup on Windows

### 1. Install Python and Visual Studio Code

1. Install Python 3.10 or later from [python.org](https://www.python.org/downloads/windows/). During setup, enable **Add Python to PATH**.
2. Install Visual Studio Code from [code.visualstudio.com](https://code.visualstudio.com/).
3. In VS Code, choose **File → Open Folder…** and select the `BloodBridge` folder. Install the Microsoft Python extension if you want editor support.

### 2. Open a terminal and create a virtual environment

Open **Terminal → New Terminal** in VS Code, then run:

```powershell
cd C:\path\to\BloodBridge
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents environment activation, either use Command Prompt:

```bat
.\.venv\Scripts\activate.bat
```

or run the venv interpreter directly as shown below.

### 3. Install dependencies and configure the secret

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace `SECRET_KEY` with a random value. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Paste that value after `SECRET_KEY=` in `.env`. The application loads `.env` when run through Flask CLI; `python-dotenv` is installed as a dependency.

### 4. Initialize SQLite and create the administrator

```powershell
$env:FLASK_APP = "app.py"
flask init-db
flask create-admin
```

Enter an administrator name, email, and a password of at least 12 characters. Passwords are stored as secure hashes, not plaintext. The database is created at `instance\bloodbridge.sqlite`.

### 5. Optional demo accounts and sample inventory

```powershell
flask seed-demo
```

This creates (if absent) a demo donor and recipient and seeds four demonstration O+ units:

| Role | Email | Password |
|---|---|---|
| Donor | `donor@example.com` | `DemoPass123!` |
| Recipient | `recipient@example.com` | `DemoPass123!` |

Use the administrator credentials created above. Change or remove demo accounts before sharing a database. The sample data is illustrative only.

### 6. Start the website

```powershell
flask run --debug
```

Open `http://127.0.0.1:5000` in a browser. Stop the development server with `Ctrl+C`.

### Quick setup commands from the project directory

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$env:FLASK_APP = "app.py"
flask init-db
flask create-admin
flask seed-demo
flask run --debug
```

## Demonstration walkthrough

1. Register a donor, log in, change availability, and review the empty donation history.
2. Log out, register a recipient, search by `O+` and `Springfield`, and submit a request.
3. Log in using the administrator credentials. Review the request and verify its status changes.
4. Update inventory. Admin approval consumes demonstration units only when the requested group's recorded stock is sufficient; otherwise the request stays pending.
5. From **Manage donors**, record a donation only when it represents a verified collection. This adds a donor history row and increases the corresponding demonstration stock.
6. Log in as the recipient again to view the request status.
7. Test a wrong password and attempt to open `/admin/inventory` while signed in as a donor or recipient; the action should be rejected.

## Tests

With the virtual environment active and dependencies installed:

```powershell
python -m unittest discover -s tests -v
```

The tests cover donor/recipient registration, password hashing, incorrect login, logout, donor search privacy, request submission, admin authorization, approval/rejection, inventory updates, and insufficient stock.

## Important implementation notes

- `app.py` provides `create_app()` and the `init-db`, `create-admin`, and `seed-demo` Flask CLI commands.
- `database.py` declares the `Users`, `Donors`, `Recipients`, `BloodRequests`, `BloodInventory`, and `Donations` tables, along with a local `ContactMessages` table.
- Public donor search includes name, city, and blood group only; it deliberately omits phone numbers. Administrators can see operational contact details.
- Administrator approval updates the demonstration stock ledger in one transaction. This is not authorization to release real blood.
- The default development secret is generated at process startup if `SECRET_KEY` is missing. Set a persistent, private `SECRET_KEY` in `.env` before relying on sessions between restarts or deploying.
- The built-in Flask development server is for local demonstration, not production hosting.

## Academic report

See [`PROJECT_REPORT.md`](PROJECT_REPORT.md) for the project report, architecture, database design, module descriptions, test plan/results, limitations, and screenshot capture checklist.
