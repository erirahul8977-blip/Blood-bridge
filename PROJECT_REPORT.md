# BloodBridge – Blood Bank Management System

**Academic project report**  
**Project type:** BTech web application demonstration  
**Technology:** HTML5, CSS3, JavaScript, Python Flask, SQLite  
**Safety scope:** Educational coordination software only; not a certified blood-bank or clinical decision system.

## Abstract

BloodBridge is a locally runnable web application that demonstrates how donor availability, recipient blood requests, and administrative inventory records can be organized through a role-based system. It provides registration and login for donors and recipients, an administrator dashboard, privacy-conscious donor search, request review, and a demonstration inventory ledger. Flask sessions protect authenticated views, Werkzeug hashes passwords, CSRF tokens protect form submissions, and SQLite stores relational records. The application is intended for academic demonstration. It does not determine eligibility or compatibility, verify blood safety, or authorize collection, stock release, or transfusion.

## 1. Introduction

Voluntary blood donation depends on timely coordination and clear communication between donors, recipients, and authorized blood-bank personnel. Paper records and informal channels can make it difficult to track availability or request progress. BloodBridge explores a simple digital workflow for recording donor willingness, submitting requests, and managing administrative records. The project demonstrates common full-stack concepts without replacing healthcare professionals or regulated systems.

## 2. Problem Statement

In an academic prototype, it is useful to demonstrate secure registration, role-specific access, searchable donor records, request status tracking, and inventory administration in one coherent application. A purely static interface cannot demonstrate these workflows or protect private account information. BloodBridge addresses the software demonstration problem while making clear that its records are not clinical facts.

## 3. Objectives

- Build a responsive, consistent interface for three user roles.
- Store accounts and workflows in a relational SQLite database.
- Hash passwords and protect authenticated actions.
- Validate user-provided data on the server and use parameterized SQL.
- Support donor availability, private donor search, recipient requests, request review, and stock updates.
- Provide Windows setup, demo data, and repeatable workflow tests.
- Clearly communicate medical safety, privacy, and project limitations.

## 4. Existing System

The project uses the existing-system concept to describe common manual or informal coordination: contact lists, paper records, phone calls, and disconnected spreadsheets. Such approaches may be difficult to search and update consistently. This report does not claim that every existing blood-bank system has these shortcomings; certified systems have specialized governance, integrations, and clinical controls outside this project’s scope.

## 5. Proposed System

BloodBridge provides:

- Donor and recipient account registration and login.
- Donor profile, availability, and recorded donation history.
- Recipient donor search by blood group and city, without public phone disclosure.
- Recipient blood request submission and status tracking.
- Admin overview, user records, request decisions, inventory updates, and donation record entry.
- A contact message form stored locally.

The admin approval flow adjusts only the demonstration inventory ledger. It cannot certify, reserve, release, or match actual blood.

## 6. Hardware and Software Requirements

### Minimum demonstration hardware

- Desktop or laptop with a modern dual-core CPU.
- 4 GB RAM recommended.
- Approximately 200 MB free for Python, virtual environment, and project files.
- Keyboard, pointer, and a modern browser.

### Software

- Windows 10/11 (setup commands are provided for PowerShell).
- Python 3.10 or newer.
- Visual Studio Code (optional editor) and its Python extension (optional).
- Flask, Flask-WTF, python-dotenv, SQLite (included with Python), and a modern browser.
- No paid services or external database server required.

## 7. System Architecture

```text
Browser (HTML / CSS / JavaScript)
             │ HTTP forms and pages
             ▼
Flask application (app.py)
    ├── Authentication and profile routes
    ├── Public pages and donor search
    ├── Donor dashboard routes
    ├── Recipient request routes
    └── Administrator management routes
             │ parameterized SQL
             ▼
SQLite database (instance/bloodbridge.sqlite)
    ├── Users / Donors / Recipients
    ├── BloodRequests / BloodInventory / Donations
    └── ContactMessages
```

The route layer enforces user roles before protected operations. Database access uses a request-scoped SQLite connection with foreign-key enforcement. Password hashes are generated and checked using Werkzeug.

## 8. Database Design

| Table | Primary key | Purpose and relationships |
|---|---|---|
| `Users` | `id` | Shared identity, unique email, password hash, role, active state. |
| `Donors` | `id` | Donor profile; unique `user_id` references `Users`. Includes age, city, blood group, availability, and explicit phone-sharing consent. |
| `Recipients` | `id` | Recipient profile; unique `user_id` references `Users`. |
| `BloodRequests` | `id` | Request fields and status; `recipient_id` references `Recipients`. |
| `BloodInventory` | `blood_group` | Non-negative demonstration quantity for each of the eight ABO/Rh labels. |
| `Donations` | `id` | Admin-recorded donation history; `donor_id` references `Donors`. |
| `ContactMessages` | `id` | Locally stored messages from the contact form. |

Foreign keys are enabled per connection. Database constraints enforce allowed roles, blood-group labels, status values, and quantity ranges. The donor search index covers blood group, city, and availability.

### Relationship summary

```text
Users 1 ─── 0..1 Donors
Users 1 ─── 0..1 Recipients
Recipients 1 ─── many BloodRequests
Donors 1 ─── many Donations
BloodInventory: one row per blood-group label
```

## 9. Module Description

- **Configuration (`config.py`)** – Environment-based key and database settings.
- **Database (`database.py`)** – Schema, connection lifecycle, initialization, and `init-db` command.
- **Security helpers (`models/security.py`)** – Input normalization, email/phone checks, and role guards.
- **Authentication (`routes/auth.py`)** – Registration, password verification, sessions, logout, and profile edits.
- **Public routes (`routes/main.py`)** – Landing/about/contact pages, dashboard routing, inventory view, and privacy-safe donor search.
- **Donor module (`routes/donor.py`)** – Availability updates and donation history.
- **Recipient module (`routes/recipient.py`)** – Request submission and status dashboard.
- **Admin module (`routes/admin.py`)** – Dashboard, account records, request review, inventory, and donation recording.
- **Templates and static files** – Role-specific HTML and responsive styling.
- **Tests (`tests/test_workflows.py`)** – End-to-end test-client workflows.

## 10. Implementation

The project uses the Flask application factory `create_app()` and blueprints to separate concerns. Form inputs are validated on the server even when browser constraints are also present. SQL values are passed as parameters. Passwords are hashed; the application does not store raw passwords. Flask-WTF CSRF protection applies to state-changing requests. SQLite transactions keep request approval and stock deduction together. Donor public search intentionally omits phone numbers; administrator views contain account contact details for the demonstration.

The administrator is created explicitly with `flask create-admin`, preventing an undocumented hard-coded default account. Optional sample accounts are inserted with `flask seed-demo`.

## 11. Screenshots

The project ZIP includes responsive mobile-width captures taken from the running local application with sample-only data:

1. `screenshots/home.png` – Landing page hero, community counts, and navigation.
2. `screenshots/donor-dashboard.png` – Donor status, profile, and donation history.
3. `screenshots/recipient-dashboard.png` – Recipient request overview.
4. `screenshots/admin-dashboard.png` – Administrator statistics and inventory snapshot.

For additional desktop-width figures (registration, donor search, request review, or stock management), start `flask run --debug`, open `http://127.0.0.1:5000`, and save screenshots into `screenshots/`. Use only sample data in academic submissions; do not capture real personal or medical data.

## 12. Testing

Run the automated workflow suite from the project directory:

```powershell
python -m unittest discover -s tests -v
```

The tests cover registration for both user roles, secure password storage, incorrect passwords, login/logout, donor search privacy, recipient request submission, unauthorized admin access, admin approval and rejection, inventory updates, and insufficient-stock behavior. The setup guide additionally describes a manual walkthrough with demo accounts.

### Manual acceptance checklist

- [ ] Donor and recipient forms reject invalid inputs.
- [ ] Existing email addresses cannot be registered twice.
- [ ] An incorrect password does not create an authenticated session.
- [ ] Donors can change availability and edit their profile.
- [ ] Search filters donor results but does not show phone numbers.
- [ ] Recipients can submit requests and see status changes.
- [ ] Non-admin users cannot use admin routes.
- [ ] Admin can approve a request only when recorded stock is sufficient.
- [ ] Admin can reject a request and update inventory quantities.
- [ ] Admin donation entry updates donor history and the matching stock ledger.

## 13. Advantages

- Simple local setup and no paid cloud dependencies.
- Three role-based workflows with a clear separation of routes.
- Beginner-readable schema and project layout.
- Secure password hashing, session flags, CSRF protection, backend checks, and parameterized SQL.
- Responsive layout and accessibility-minded labels/controls.
- Donor contact data is not exposed in public search.

## 14. Limitations

- Local SQLite storage is intended for a single-machine demonstration, not multi-site production operations.
- There is no email/SMS delivery, identity verification, audit log, regulatory compliance, or production hosting configuration.
- Administrators manually enter demonstration inventory and donation records.
- Donor availability is self-reported and not a medical assessment.
- Request approval and quantity changes are not clinical compatibility or transfusion decisions.
- The development server is not appropriate for deployment to the public internet.

## 15. Future Scope

Subject to professional, regulatory, security, and privacy review, future work could investigate audited production hosting, stronger account recovery and multifactor authentication, administrator audit trails, notification integrations, accessibility evaluation, and vetted integrations with authorized blood-bank systems. Such changes must not automate clinical decisions without appropriate professional oversight and validation.

## 16. Conclusion

BloodBridge demonstrates a full-stack, role-based coordination application using Flask and SQLite. It implements account management, private donor search, request workflows, administrative records, and a responsive interface. Its most important design constraint is that administrative records are educational only: qualified professionals and certified systems remain responsible for all clinical and blood-bank decisions.

## 17. References

1. Flask Documentation, https://flask.palletsprojects.com/
2. Flask-WTF Documentation, https://flask-wtf.readthedocs.io/
3. Python Documentation, https://docs.python.org/3/
4. SQLite Documentation, https://www.sqlite.org/docs.html
5. Werkzeug Security Utilities, https://werkzeug.palletsprojects.com/en/stable/utils/#module-werkzeug.security
6. World Health Organization, Blood safety and availability, https://www.who.int/news-room/fact-sheets/detail/blood-safety-and-availability
