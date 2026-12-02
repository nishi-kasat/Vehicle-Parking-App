# ParkSmart — Vehicle Parking App

A multi-user vehicle parking management system built with Flask, SQLAlchemy, and Jinja2. Admins create and manage parking lots/spots, while registered users browse available lots, book a spot, and release it when done — with automatic charge calculation based on time parked.

## Technical Overview

- **Backend:** Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug (password hashing)
- **Frontend:** Jinja2 templates, Bootstrap 5, custom CSS (dark-mode styling)
- **Database:** SQLite (file stored at `instance/app.db`)
- **Other:** `pytz` for IST timezone conversion of booking timestamps

## Application Purpose

ParkSmart lets a parking operator (admin) register parking lots with a fixed number of spots and an hourly price, and lets end users reserve one of those spots, use it, and release it — after which the system computes and records the amount owed for that session.

## User Roles

The app recognizes two roles, stored on the `User` model's `role` field:

- **Admin** — a single admin account (`username: admin`) is auto-created the first time the app runs, with the role set to `admin`.
- **User** — anyone who registers through `/register` is created with `role='user'`.

Each route checks `current_user.role` and returns `403 Unauthorized` if the wrong role attempts to access it (e.g. `admin_dashboard`, `create_parking_lot`, `book_spot`).

## Core Functionality

**Admin**
- Create parking lots (`/create_parking_lot`) — on creation, the app automatically generates `max_spots` individual `ParkingSpot` rows for that lot, all initialized as available (`status='A'`).
- Edit (`/edit_parking_lot/<id>`) and delete (`/delete_parking_lot/<id>`) parking lots — deleting a lot also deletes its spots.
- View all registered users (`/view_users`).
- View per-lot spot status (`/spot_status`).
- View summary counts: total users, total bookings, occupied spots, and available spots (`/admin_summary`).

**User**
- Register (`/register`) and log in (`/login`) with a hashed password.
- View available parking lots (`/user/available_lots`, also listed on the user dashboard).
- Book an available spot in a chosen lot (`/book/<lot_id>`) — a user can only hold one active booking at a time.
- Release a booked spot (`/release/<booking_id>`) — this sets the spot back to available, records an end time, calculates the duration in hours, and creates a `PaymentHistory` entry priced at the lot's hourly rate.
- View booking history with start/end times converted to IST (`/user/bookings`).
- View payment history and total amount paid (`/user/payments`).

## Frontend Architecture

All pages extend a shared `templates/base.html` layout, which includes a Bootstrap 5 navbar, flash-message alerts, and a dark-mode theme via `static/style.css`. Individual templates (`admin_dashboard.html`, `manage_parking_lots.html`, `create_parking_lot.html`, `edit_parking_lot.html`, `view_users.html`, `spot_status.html`, `admin_summary.html`, `user_dashboard.html`, `available_lots.html`, `book_spot.html`, `user_bookings.html`, `user_payments.html`, `login.html`, `register.html`, `home.html`) render role-specific data passed in from the corresponding Flask routes. The admin summary page shows plain numeric stat cards (total users, total bookings, occupied/available spots) rather than charts.

## Backend Architecture

The app is a single-file Flask application (`app.py`) using route-based view functions (no blueprints). Key pieces:

- `extensions.py` initializes shared `SQLAlchemy` and `LoginManager` instances to avoid circular imports.
- `config.py` defines `SECRET_KEY` and the SQLite `SQLALCHEMY_DATABASE_URI`, loaded via `app.config.from_pyfile('config.py')`.
- On startup, `app.py` calls `db.create_all()` inside an app context and seeds a default admin user (`admin` / `vehicleparkingappadmin`) if one doesn't already exist.
- Access control is enforced per-route by checking `current_user.role` and returning `"Unauthorized", 403` when it doesn't match.

## Database

SQLite database stored at `instance/app.db`, defined by four SQLAlchemy models in `models/models.py`:

- **User** — `id`, `username` (unique), `password` (hashed), `phone`, `email` (unique), `role`.
- **ParkingLot** — `id`, `name`, `address`, `city`, `pincode`, `price` (per hour), `max_spots`; has a cascading one-to-many relationship to `ParkingSpot`.
- **ParkingSpot** — `id`, `spot_number`, `lot_id` (FK), `status` (`A` for available, `O` for occupied); cascades to its `Booking` rows.
- **Booking** — `id`, `user_id` (FK), `spot_id` (FK), `start_time`, `end_time`; includes helper methods `is_active()` and `get_duration_in_hours()`.
- **PaymentHistory** — `id`, `user_id` (FK), `booking_id` (FK), `amount_paid`, `timestamp`.

The database and its tables are created automatically on first run via `db.create_all()` — there is no separate migration step or seed script beyond the auto-created admin account.

## Authentication

Authentication is handled with **Flask-Login**:

- Passwords are hashed with Werkzeug's `generate_password_hash` / `check_password_hash` (never stored in plaintext).
- `login_user()` / `logout_user()` manage the session, with an optional "remember me" checkbox on the login form.
- `@login_required` protects all routes except `/`, `/register`, and `/login`.
- Role-based authorization is a manual check (`if current_user.role != 'admin': return "Unauthorized", 403`) inside each view function, not a dedicated decorator or Flask extension.

There is no CSRF protection (e.g. Flask-WTF) and the `SECRET_KEY` in `config.py` is a hardcoded development value — replace it before any real deployment.

## Installation

This project has no `requirements.txt` in the repository, so dependencies must be installed manually:

```bash
git clone https://github.com/nishi-kasat/Vehicle-Parking-App.git
cd Vehicle-Parking-App

python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # macOS/Linux

pip install flask flask_sqlalchemy flask_login pytz werkzeug
```

Run the app:

```bash
python app.py
```

The app will be available at `http://127.0.0.1:5000/`. On first run, it automatically creates the SQLite database (`instance/app.db`) and a default admin account:

- **Username:** `admin`
- **Password:** `vehicleparkingappadmin`

All other data (parking lots, spots, regular users, bookings) must be created programmatically through the app itself — there is no seed script or fixture data included.

## Usage

1. Log in as `admin` using the credentials above to create parking lots. Each lot requires a name, address, city, pincode, hourly price, and number of spots; spots are generated automatically.
2. Register a regular user account from `/register`, then log in.
3. From the user dashboard, browse available lots and book an open spot.
4. Release the spot when done — the app calculates the duration and the amount owed based on the lot's hourly rate, and logs it to payment history.
5. Use the respective dashboards (`/admin_summary`, `/spot_status`, `/user/bookings`, `/user/payments`) to review activity.

## Additional Documentation

A project report (`ParkSmart Report.pdf`) is included in the repository root with further write-up on the project.
