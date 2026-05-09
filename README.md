# 🏨 Hostel Management System
**Python (Flask) + SQLite | Full-Stack Web Application**

---

## Features

### Student Portal
- Register & login with Student ID
- Browse hostels filtered by gender
- View rooms with occupancy bars, fee info & room type
- Book a room / vacate
- View fee history
- Send messages to admin
- File & track complaints

### Admin Portal
- Secure admin login (supports multiple admins/wardens)
- Dashboard with live stats
- Manage all students with live search
- Add / delete rooms with occupancy overview
- Mark fees as paid, filter by status
- Read & reply to student messages
- Resolve student complaints
- Reports: hostel occupancy, fee collection, department distribution

---

## Tech Stack

| Layer      | Technology                         |
|------------|------------------------------------|
| Backend    | Python 3 + Flask                   |
| Database   | SQLite (built-in, no setup needed) |
| Frontend   | Jinja2 templates + custom CSS      |
| Auth       | SHA-256 password hashing           |

---

## Project Structure

```
hostel_mgmt/
├── app.py                    ← Main Flask app (all routes + DB logic)
├── hostel.db                 ← Auto-created SQLite database
├── README.md
└── templates/
    ├── base.html             ← Shared layout, navbar, all CSS
    ├── index.html            ← Public landing page
    ├── student_login.html
    ├── student_signup.html
    ├── student_dashboard.html
    ├── student_hostels.html
    ├── student_rooms.html
    ├── student_messages.html
    ├── student_fees.html
    ├── student_complaints.html
    ├── admin_login.html
    ├── admin_dashboard.html
    ├── admin_students.html
    ├── admin_rooms.html
    ├── admin_messages.html
    ├── admin_fees.html
    ├── admin_complaints.html
    └── admin_reports.html
```

---

## Setup & Run

### 1. Install Flask
```bash
pip install flask
```

### 2. Run the app
```bash
python app.py
```

### 3. Open in browser
```
http://127.0.0.1:5000
```

The database (`hostel.db`) is created automatically with seed data on first run.

---

## Demo Credentials

**Admin:**
- Username: `admin`   | Password: `admin123`
- Username: `warden1` | Password: `warden123`

**Student:** Register a new account via the Sign Up page.

---

## Database Schema

| Table      | Key Columns                                          |
|------------|------------------------------------------------------|
| Hostel     | hostel_id, name, type (Male/Female), warden_name     |
| Room       | room_id, hostel_id, room_no, capacity, occupied, fee |
| Student    | student_id, name, dept, gender, pwd, hostel_id, room_id |
| Admin      | admin_id, username, pwd, name, hostel_id             |
| Message    | sender_id, receiver_id, subject, body, sender_role   |
| FeeRecord  | student_id, amount, month, status, paid_date         |
| Complaint  | student_id, title, description, status, resolved_at  |
