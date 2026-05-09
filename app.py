from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3, hashlib, os
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'hostel_secret_2024_xk9'
DB = 'hostel.db'

# ─── DB helpers ───────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS Hostel (
            hostel_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            type        TEXT NOT NULL CHECK(type IN ('Male','Female')),
            total_rooms INTEGER NOT NULL,
            warden_name TEXT,
            address     TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS Room (
            room_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            hostel_id  INTEGER NOT NULL,
            room_no    TEXT NOT NULL,
            capacity   INTEGER NOT NULL DEFAULT 2,
            occupied   INTEGER NOT NULL DEFAULT 0,
            room_type  TEXT DEFAULT 'Standard',
            floor      INTEGER DEFAULT 1,
            monthly_fee REAL DEFAULT 3000,
            FOREIGN KEY (hostel_id) REFERENCES Hostel(hostel_id)
        );

        CREATE TABLE IF NOT EXISTS Student (
            student_id  TEXT PRIMARY KEY,
            fname       TEXT NOT NULL,
            lname       TEXT NOT NULL,
            email       TEXT UNIQUE NOT NULL,
            mob_no      TEXT NOT NULL,
            dept        TEXT NOT NULL,
            year        TEXT NOT NULL,
            gender      TEXT NOT NULL,
            pwd         TEXT NOT NULL,
            hostel_id   INTEGER,
            room_id     INTEGER,
            joined_date TEXT DEFAULT CURRENT_DATE,
            FOREIGN KEY (hostel_id) REFERENCES Hostel(hostel_id),
            FOREIGN KEY (room_id) REFERENCES Room(room_id)
        );

        CREATE TABLE IF NOT EXISTS Admin (
            admin_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT UNIQUE NOT NULL,
            pwd        TEXT NOT NULL,
            name       TEXT NOT NULL,
            hostel_id  INTEGER,
            FOREIGN KEY (hostel_id) REFERENCES Hostel(hostel_id)
        );

        CREATE TABLE IF NOT EXISTS Message (
            msg_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id   TEXT NOT NULL,
            receiver_id TEXT NOT NULL,
            subject     TEXT NOT NULL,
            body        TEXT NOT NULL,
            sent_at     TEXT DEFAULT CURRENT_TIMESTAMP,
            is_read     INTEGER DEFAULT 0,
            sender_role TEXT DEFAULT 'student'
        );

        CREATE TABLE IF NOT EXISTS FeeRecord (
            fee_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  TEXT NOT NULL,
            amount      REAL NOT NULL,
            month       TEXT NOT NULL,
            paid_date   TEXT,
            status      TEXT DEFAULT 'Pending',
            FOREIGN KEY (student_id) REFERENCES Student(student_id)
        );

        CREATE TABLE IF NOT EXISTS Complaint (
            complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id   TEXT NOT NULL,
            title        TEXT NOT NULL,
            description  TEXT NOT NULL,
            status       TEXT DEFAULT 'Open',
            filed_at     TEXT DEFAULT CURRENT_TIMESTAMP,
            resolved_at  TEXT,
            FOREIGN KEY (student_id) REFERENCES Student(student_id)
        );
    ''')

    # Seed data
    c.execute("SELECT COUNT(*) FROM Hostel")
    if c.fetchone()[0] == 0:
        c.executescript("""
            INSERT INTO Hostel (name, type, total_rooms, warden_name, address, description) VALUES
              ('Quaid-e-Azam Hall', 'Male', 100, 'Prof. Muhammad Ashraf', 'Boys Hostel Area, NFC-IET Campus, Khanewal Road, Multan', 'Main boys hostel at NFC-IET Multan, providing comfortable accommodation with all basic facilities for male students.'),
              ('Allama Iqbal Hall', 'Male', 80, 'Mr. Zahid Hussain', 'Boys Hostel Area, NFC-IET Campus, Khanewal Road, Multan', 'Second boys hostel at NFC-IET Multan, offering affordable and secure accommodation for male students near the academic block.'),
              ('Fatima Hall', 'Female', 60, 'Ms. Rabia Noor', 'Girls Hostel Area, NFC-IET Campus, Khanewal Road, Multan', 'Girls hostel at NFC-IET Multan, providing a safe, secure and comfortable environment for female students with 24/7 security.');

            INSERT INTO Room (hostel_id, room_no, capacity, room_type, floor, monthly_fee) VALUES
              (1,'101',2,'Standard',1,2500),(1,'102',2,'Standard',1,2500),(1,'103',1,'Single',1,4000),
              (1,'104',3,'Triple',1,2000),(1,'201',2,'Standard',2,2500),(1,'202',2,'Deluxe',2,3500),
              (1,'203',1,'Single',2,4000),(1,'204',3,'Triple',2,2000),
              (2,'101',2,'Standard',1,2500),(2,'102',2,'Standard',1,2500),(2,'103',3,'Triple',1,2000),
              (2,'201',2,'Standard',2,2500),(2,'202',2,'Deluxe',2,3500),(2,'203',1,'Single',2,4000),
              (3,'101',2,'Standard',1,2500),(3,'102',2,'Standard',1,2500),(3,'103',1,'Single',1,4000),
              (3,'201',2,'Standard',2,2500),(3,'202',2,'Deluxe',2,3500),(3,'203',1,'Single',2,4000);
        """)
        c.execute("INSERT INTO Admin (username, pwd, name, hostel_id) VALUES (?,?,?,?)",
                  ('admin', hash_pw('admin123'), 'HMS Administrator', None))
        c.execute("INSERT INTO Admin (username, pwd, name, hostel_id) VALUES (?,?,?,?)",
                  ('warden1', hash_pw('warden123'), 'Prof. Muhammad Ashraf', 1))
        c.execute("INSERT INTO Admin (username, pwd, name, hostel_id) VALUES (?,?,?,?)",
                  ('warden2', hash_pw('warden123'), 'Mr. Zahid Hussain', 2))
        c.execute("INSERT INTO Admin (username, pwd, name, hostel_id) VALUES (?,?,?,?)",
                  ('warden3', hash_pw('warden123'), 'Ms. Rabia Noor', 3))
    conn.commit()
    conn.close()

# ─── Auth decorators ──────────────────────────────────────────────
def student_required(f):
    @wraps(f)
    def deco(*a, **kw):
        if 'student_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('student_login'))
        return f(*a, **kw)
    return deco

def admin_required(f):
    @wraps(f)
    def deco(*a, **kw):
        if 'admin_id' not in session:
            flash('Admin access required.', 'warning')
            return redirect(url_for('admin_login'))
        return f(*a, **kw)
    return deco

# ─── PUBLIC ROUTES ────────────────────────────────────────────────
@app.route('/')
def index():
    db = get_db()
    hostels = db.execute("SELECT * FROM Hostel").fetchall()
    stats = {
        'total_students': db.execute("SELECT COUNT(*) FROM Student").fetchone()[0],
        'total_rooms': db.execute("SELECT COUNT(*) FROM Room").fetchone()[0],
        'available_rooms': db.execute("SELECT COUNT(*) FROM Room WHERE occupied < capacity").fetchone()[0],
        'total_hostels': len(hostels)
    }
    db.close()
    return render_template('index.html', hostels=hostels, stats=stats)

# ─── STUDENT AUTH ─────────────────────────────────────────────────
@app.route('/student/login', methods=['GET','POST'])
def student_login():
    if request.method == 'POST':
        sid = request.form['student_id'].strip()
        pw  = hash_pw(request.form['password'])
        db  = get_db()
        student = db.execute("SELECT * FROM Student WHERE student_id=? AND pwd=?", (sid, pw)).fetchone()
        db.close()
        if student:
            session['student_id'] = student['student_id']
            session['student_name'] = student['fname']
            return redirect(url_for('student_dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('student_login.html')

@app.route('/student/signup', methods=['GET','POST'])
def student_signup():
    db = get_db()
    if request.method == 'POST':
        data = request.form
        existing = db.execute("SELECT 1 FROM Student WHERE student_id=? OR email=?",
                              (data['student_id'], data['email'])).fetchone()
        if existing:
            flash('Student ID or Email already registered.', 'danger')
        else:
            db.execute("""INSERT INTO Student (student_id,fname,lname,email,mob_no,dept,year,gender,pwd)
                          VALUES (?,?,?,?,?,?,?,?,?)""",
                       (data['student_id'], data['fname'], data['lname'], data['email'],
                        data['mob_no'], data['dept'], data['year'], data['gender'], hash_pw(data['password'])))
            db.commit()
            flash('Account created! Please login.', 'success')
            db.close()
            return redirect(url_for('student_login'))
    db.close()
    return render_template('student_signup.html')

@app.route('/student/logout')
def student_logout():
    session.pop('student_id', None)
    session.pop('student_name', None)
    return redirect(url_for('index'))

# ─── STUDENT DASHBOARD ────────────────────────────────────────────
@app.route('/student/dashboard')
@student_required
def student_dashboard():
    db = get_db()
    sid = session['student_id']
    student = db.execute("SELECT s.*, h.name as hostel_name, r.room_no, r.monthly_fee "
                         "FROM Student s LEFT JOIN Hostel h ON s.hostel_id=h.hostel_id "
                         "LEFT JOIN Room r ON s.room_id=r.room_id WHERE s.student_id=?", (sid,)).fetchone()
    unread = db.execute("SELECT COUNT(*) FROM Message WHERE receiver_id=? AND is_read=0", (sid,)).fetchone()[0]
    fees = db.execute("SELECT * FROM FeeRecord WHERE student_id=? ORDER BY month DESC LIMIT 3", (sid,)).fetchall()
    complaints = db.execute("SELECT * FROM Complaint WHERE student_id=? ORDER BY filed_at DESC LIMIT 3", (sid,)).fetchall()
    db.close()
    return render_template('student_dashboard.html', student=student, unread=unread, fees=fees, complaints=complaints)

@app.route('/student/hostels')
@student_required
def student_hostels():
    db = get_db()
    student = db.execute("SELECT * FROM Student WHERE student_id=?", (session['student_id'],)).fetchone()
    hostels = db.execute("SELECT h.*, COUNT(r.room_id) as room_count, "
                         "SUM(CASE WHEN r.occupied < r.capacity THEN 1 ELSE 0 END) as available "
                         "FROM Hostel h LEFT JOIN Room r ON h.hostel_id=r.hostel_id "
                         "WHERE h.type=? GROUP BY h.hostel_id", (student['gender'],)).fetchall()
    db.close()
    return render_template('student_hostels.html', hostels=hostels, student=student)

@app.route('/student/hostel/<int:hid>/rooms')
@student_required
def student_rooms(hid):
    db = get_db()
    hostel = db.execute("SELECT * FROM Hostel WHERE hostel_id=?", (hid,)).fetchone()
    rooms = db.execute("SELECT * FROM Room WHERE hostel_id=? ORDER BY room_no", (hid,)).fetchall()
    db.close()
    return render_template('student_rooms.html', hostel=hostel, rooms=rooms)

@app.route('/student/book_room/<int:room_id>', methods=['POST'])
@student_required
def book_room(room_id):
    db = get_db()
    sid = session['student_id']
    student = db.execute("SELECT * FROM Student WHERE student_id=?", (sid,)).fetchone()
    if student['room_id']:
        flash('You already have a room assigned!', 'warning')
        db.close()
        return redirect(url_for('student_dashboard'))
    room = db.execute("SELECT * FROM Room WHERE room_id=?", (room_id,)).fetchone()
    if room['occupied'] >= room['capacity']:
        flash('Room is full!', 'danger')
        db.close()
        return redirect(url_for('student_rooms', hid=room['hostel_id']))
    db.execute("UPDATE Student SET hostel_id=?, room_id=? WHERE student_id=?",
               (room['hostel_id'], room_id, sid))
    db.execute("UPDATE Room SET occupied=occupied+1 WHERE room_id=?", (room_id,))
    # Generate fee record
    month = date.today().strftime('%Y-%m')
    db.execute("INSERT INTO FeeRecord (student_id, amount, month, status) VALUES (?,?,?,'Pending')",
               (sid, room['monthly_fee'], month))
    db.commit()
    flash(f'Room {room["room_no"]} booked successfully! 🎉', 'success')
    db.close()
    return redirect(url_for('student_dashboard'))

@app.route('/student/vacate', methods=['POST'])
@student_required
def vacate_room():
    db = get_db()
    sid = session['student_id']
    student = db.execute("SELECT * FROM Student WHERE student_id=?", (sid,)).fetchone()
    if student['room_id']:
        db.execute("UPDATE Room SET occupied=occupied-1 WHERE room_id=?", (student['room_id'],))
        db.execute("UPDATE Student SET hostel_id=NULL, room_id=NULL WHERE student_id=?", (sid,))
        db.commit()
        flash('Room vacated successfully.', 'success')
    db.close()
    return redirect(url_for('student_dashboard'))

@app.route('/student/messages', methods=['GET','POST'])
@student_required
def student_messages():
    db = get_db()
    sid = session['student_id']
    if request.method == 'POST':
        db.execute("INSERT INTO Message (sender_id,receiver_id,subject,body,sender_role) VALUES (?,?,?,?,'student')",
                   (sid, 'admin', request.form['subject'], request.form['body']))
        db.commit()
        flash('Message sent!', 'success')
    db.execute("UPDATE Message SET is_read=1 WHERE receiver_id=? AND is_read=0", (sid,))
    db.commit()
    msgs = db.execute("SELECT * FROM Message WHERE sender_id=? OR receiver_id=? ORDER BY sent_at DESC",
                      (sid, sid)).fetchall()
    db.close()
    return render_template('student_messages.html', messages=msgs)

@app.route('/student/fees')
@student_required
def student_fees():
    db = get_db()
    fees = db.execute("SELECT * FROM FeeRecord WHERE student_id=? ORDER BY month DESC",
                      (session['student_id'],)).fetchall()
    db.close()
    return render_template('student_fees.html', fees=fees)

@app.route('/student/complaints', methods=['GET','POST'])
@student_required
def student_complaints():
    db = get_db()
    sid = session['student_id']
    if request.method == 'POST':
        db.execute("INSERT INTO Complaint (student_id,title,description) VALUES (?,?,?)",
                   (sid, request.form['title'], request.form['description']))
        db.commit()
        flash('Complaint filed!', 'success')
    complaints = db.execute("SELECT * FROM Complaint WHERE student_id=? ORDER BY filed_at DESC", (sid,)).fetchall()
    db.close()
    return render_template('student_complaints.html', complaints=complaints)

# ─── ADMIN AUTH ───────────────────────────────────────────────────
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        u  = request.form['username'].strip()
        pw = hash_pw(request.form['password'])
        db = get_db()
        admin = db.execute("SELECT * FROM Admin WHERE username=? AND pwd=?", (u, pw)).fetchone()
        db.close()
        if admin:
            session['admin_id']   = admin['admin_id']
            session['admin_name'] = admin['name']
            session['admin_hostel'] = admin['hostel_id']
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_name', None)
    return redirect(url_for('index'))

# ─── ADMIN DASHBOARD ──────────────────────────────────────────────
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {
        'students': db.execute("SELECT COUNT(*) FROM Student").fetchone()[0],
        'allocated': db.execute("SELECT COUNT(*) FROM Student WHERE room_id IS NOT NULL").fetchone()[0],
        'rooms': db.execute("SELECT COUNT(*) FROM Room").fetchone()[0],
        'available': db.execute("SELECT COUNT(*) FROM Room WHERE occupied < capacity").fetchone()[0],
        'pending_fees': db.execute("SELECT COUNT(*) FROM FeeRecord WHERE status='Pending'").fetchone()[0],
        'open_complaints': db.execute("SELECT COUNT(*) FROM Complaint WHERE status='Open'").fetchone()[0],
        'unread_msgs': db.execute("SELECT COUNT(*) FROM Message WHERE receiver_id='admin' AND is_read=0").fetchone()[0],
    }
    recent_students = db.execute(
        "SELECT s.*, h.name as hostel_name, r.room_no FROM Student s "
        "LEFT JOIN Hostel h ON s.hostel_id=h.hostel_id LEFT JOIN Room r ON s.room_id=r.room_id "
        "ORDER BY s.joined_date DESC LIMIT 5").fetchall()
    db.close()
    return render_template('admin_dashboard.html', stats=stats, recent_students=recent_students)

@app.route('/admin/students')
@admin_required
def admin_students():
    db = get_db()
    students = db.execute(
        "SELECT s.*, h.name as hostel_name, r.room_no FROM Student s "
        "LEFT JOIN Hostel h ON s.hostel_id=h.hostel_id "
        "LEFT JOIN Room r ON s.room_id=r.room_id ORDER BY s.fname").fetchall()
    db.close()
    return render_template('admin_students.html', students=students)

@app.route('/admin/rooms')
@admin_required
def admin_rooms():
    db = get_db()
    rooms = db.execute(
        "SELECT r.*, h.name as hostel_name FROM Room r JOIN Hostel h ON r.hostel_id=h.hostel_id ORDER BY h.name, r.room_no"
    ).fetchall()
    hostels = db.execute("SELECT * FROM Hostel").fetchall()
    db.close()
    return render_template('admin_rooms.html', rooms=rooms, hostels=hostels)

@app.route('/admin/room/add', methods=['POST'])
@admin_required
def admin_add_room():
    f = request.form
    db = get_db()
    db.execute("INSERT INTO Room (hostel_id,room_no,capacity,room_type,floor,monthly_fee) VALUES (?,?,?,?,?,?)",
               (f['hostel_id'], f['room_no'], f['capacity'], f['room_type'], f['floor'], f['monthly_fee']))
    db.commit()
    db.close()
    flash('Room added!', 'success')
    return redirect(url_for('admin_rooms'))

@app.route('/admin/room/delete/<int:rid>', methods=['POST'])
@admin_required
def admin_delete_room(rid):
    db = get_db()
    db.execute("DELETE FROM Room WHERE room_id=?", (rid,))
    db.commit()
    db.close()
    flash('Room deleted.', 'info')
    return redirect(url_for('admin_rooms'))

@app.route('/admin/messages', methods=['GET','POST'])
@admin_required
def admin_messages():
    db = get_db()
    if request.method == 'POST':
        db.execute("INSERT INTO Message (sender_id,receiver_id,subject,body,sender_role) VALUES (?,?,?,?,'admin')",
                   ('admin', request.form['receiver_id'], request.form['subject'], request.form['body']))
        db.commit()
        flash('Message sent!', 'success')
    db.execute("UPDATE Message SET is_read=1 WHERE receiver_id='admin'")
    db.commit()
    msgs = db.execute(
        "SELECT m.*, s.fname, s.lname FROM Message m "
        "LEFT JOIN Student s ON m.sender_id=s.student_id ORDER BY m.sent_at DESC").fetchall()
    students = db.execute("SELECT student_id, fname, lname FROM Student").fetchall()
    db.close()
    return render_template('admin_messages.html', messages=msgs, students=students)

@app.route('/admin/fees')
@admin_required
def admin_fees():
    db = get_db()
    fees = db.execute(
        "SELECT f.*, s.fname, s.lname, s.student_id FROM FeeRecord f "
        "JOIN Student s ON f.student_id=s.student_id ORDER BY f.month DESC").fetchall()
    db.close()
    return render_template('admin_fees.html', fees=fees)

@app.route('/admin/fee/mark_paid/<int:fid>', methods=['POST'])
@admin_required
def mark_fee_paid(fid):
    db = get_db()
    db.execute("UPDATE FeeRecord SET status='Paid', paid_date=? WHERE fee_id=?",
               (date.today().isoformat(), fid))
    db.commit()
    db.close()
    flash('Fee marked as paid.', 'success')
    return redirect(url_for('admin_fees'))

@app.route('/admin/complaints')
@admin_required
def admin_complaints():
    db = get_db()
    complaints = db.execute(
        "SELECT c.*, s.fname, s.lname FROM Complaint c "
        "JOIN Student s ON c.student_id=s.student_id ORDER BY c.filed_at DESC").fetchall()
    db.close()
    return render_template('admin_complaints.html', complaints=complaints)

@app.route('/admin/complaint/resolve/<int:cid>', methods=['POST'])
@admin_required
def resolve_complaint(cid):
    db = get_db()
    db.execute("UPDATE Complaint SET status='Resolved', resolved_at=? WHERE complaint_id=?",
               (datetime.now().isoformat(), cid))
    db.commit()
    db.close()
    flash('Complaint resolved!', 'success')
    return redirect(url_for('admin_complaints'))

@app.route('/admin/reports')
@admin_required
def admin_reports():
    db = get_db()
    occupancy = db.execute(
        "SELECT h.name, COUNT(r.room_id) as total, SUM(r.occupied) as occupied_beds, "
        "SUM(r.capacity) as total_beds FROM Hostel h LEFT JOIN Room r ON h.hostel_id=r.hostel_id "
        "GROUP BY h.hostel_id").fetchall()
    fee_summary = db.execute(
        "SELECT status, COUNT(*) as count, SUM(amount) as total FROM FeeRecord GROUP BY status").fetchall()
    dept_dist = db.execute(
        "SELECT dept, COUNT(*) as count FROM Student GROUP BY dept ORDER BY count DESC").fetchall()
    db.close()
    return render_template('admin_reports.html', occupancy=occupancy, fee_summary=fee_summary, dept_dist=dept_dist)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
