from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash 
from extensions import db, login_manager
from models.models import User, ParkingLot, ParkingSpot, Booking, PaymentHistory
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import pytz
from datetime import datetime, timezone


app = Flask(__name__, template_folder='templates', static_folder='static')
app.config.from_pyfile('config.py')

db.init_app(app)
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(id=0, username='admin', password=generate_password_hash('vehicleparkingappadmin'), role='admin')
        db.session.add(admin)
        db.session.commit()

@app.route('/')
def home():
    return render_template('home.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for('register'))

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("Username already exists", "danger")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            phone=phone,
            email=email,
            password=hashed_password, 
            role='user'
        )
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful!", "success")
        return redirect(url_for('login'))

    return render_template('register.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        remember = True if request.form.get('remember') == 'on' else False

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user, remember=remember)
            flash("Login successful")
            return redirect(url_for('admin_dashboard' if user.role == 'admin' else 'user_dashboard'))

        flash("Invalid credentials")
        return redirect(url_for('login'))

    return render_template('login.html')



@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out")
    return redirect(url_for('login'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin': return "Unauthorized", 403
    return render_template('admin_dashboard.html')

@app.route('/user/dashboard')
@login_required
def user_dashboard():
    if current_user.role != 'user': return "Unauthorized", 403
    lots = ParkingLot.query.all()
    active_booking = Booking.query.filter_by(user_id=current_user.id, end_time=None).first()
    return render_template('user_dashboard.html', lots=lots, active_booking=active_booking)

@app.route('/create_parking_lot', methods=['GET', 'POST'])
@login_required
def create_parking_lot():
    if current_user.role != 'admin':
        return "Unauthorized", 403

    if request.method == 'POST':
        try:
            name = request.form.get('name')
            address = request.form.get('address')
            city = request.form.get('city')
            pincode = request.form.get('pincode')
            price = float(request.form.get('price'))
            max_spots = int(request.form.get('max_spots'))

            if not (name and address and city and pincode and price and max_spots):
                flash("All fields are required.")
                return redirect(url_for('create_parking_lot'))

            lot = ParkingLot(
                name=name,
                address=address,
                city=city,
                pincode=pincode,
                price=price,
                max_spots=max_spots
            )
            db.session.add(lot)
            db.session.commit()

            
            for i in range(1, max_spots + 1):
                spot = ParkingSpot(lot_id=lot.id, spot_number=str(i), status='A')
                db.session.add(spot)

            db.session.commit() 

            flash("Parking Lot Created Successfully")
            return redirect(url_for('admin_dashboard'))

        except Exception as e:
            flash("Error creating lot: " + str(e))
            return redirect(url_for('create_parking_lot'))

    return render_template('create_parking_lot.html')


@app.route('/manage_parking_lots')
@login_required
def manage_parking_lots():
    if current_user.role != 'admin':
        return "Unauthorized", 403
    lots = ParkingLot.query.all()
    return render_template('manage_parking_lots.html', lots=lots)


@app.route('/edit_parking_lot/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def edit_lot(lot_id):
    if current_user.role != 'admin':
        return "Unauthorized", 403

    lot = ParkingLot.query.get_or_404(lot_id)
    if request.method == 'POST':
        lot.name = request.form['name']
        lot.address = request.form['address']
        lot.city = request.form['city']
        lot.pincode = request.form['pincode']
        lot.price = float(request.form['price'])
        lot.max_spots = int(request.form['max_spots'])
        db.session.commit()
        flash("Parking lot updated successfully.")
        return redirect(url_for('manage_parking_lots'))

    return render_template('edit_parking_lot.html', lot=lot)


@app.route('/delete_parking_lot/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if current_user.role != 'admin':
        return "Unauthorized", 403

    lot = ParkingLot.query.get_or_404(lot_id)
    ParkingSpot.query.filter_by(lot_id=lot.id).delete()
    db.session.delete(lot)
    db.session.commit()
    flash("Parking lot deleted.")
    return redirect(url_for('manage_parking_lots'))


@app.route('/view_users')
@login_required
def view_users():
    if current_user.role != 'admin': return "Unauthorized", 403
    users = User.query.filter_by(role='user').all()
    return render_template('view_users.html', users=users)

@app.route('/spot_status')
@login_required
def spot_status():
    if current_user.role != 'admin': return "Unauthorized", 403
    lots = ParkingLot.query.all()
    return render_template('spot_status.html', lots=lots)

@app.route('/admin_summary')
@login_required
def admin_summary():
    if current_user.role != 'admin': return "Unauthorized", 403
    return render_template(
        'admin_summary.html',
        total_users=User.query.filter_by(role='user').count(),
        total_bookings=Booking.query.count(),
        occupied_spots=ParkingSpot.query.filter_by(status='O').count(),
        available_spots=ParkingSpot.query.filter_by(status='A').count()
    )

@app.route('/book/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def book_spot(lot_id):
    if current_user.role != 'user':
        return "Unauthorized", 403

    existing = Booking.query.filter_by(user_id=current_user.id, end_time=None).first()
    if existing:
        flash("⚠️ You already have an active booking. Please release it before booking another spot.", "warning")
        return redirect(url_for('user_dashboard'))

    lot = ParkingLot.query.get_or_404(lot_id)
    available_spots = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').all()

    if request.method == 'POST':
        selected_spot_id = request.form.get('spot_id')
        if not selected_spot_id:
            flash("❗ Please select a spot.", "danger")
            return redirect(url_for('book_spot', lot_id=lot.id))

        spot = ParkingSpot.query.get(int(selected_spot_id))
        if not spot or spot.status != 'A':
            flash("❌ Selected spot is not available.", "danger")
            return redirect(url_for('book_spot', lot_id=lot.id))

        spot.status = 'O'
        booking = Booking(user_id=current_user.id, spot_id=spot.id)
        db.session.add(booking)
        db.session.commit()

        flash(f"✅ Spot {spot.spot_number} booked successfully at {lot.name}.", "success")
        return redirect(url_for('user_dashboard'))

    return render_template('book_spot.html', lot=lot, available_spots=available_spots)



@app.route('/release/<int:booking_id>', methods=['POST'])
@login_required
def release_spot(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id: return "Unauthorized", 403

    booking.end_time = datetime.utcnow()
    booking.parking_spot.status = 'A'


    hours = booking.get_duration_in_hours()
    amount = round(hours * booking.parking_spot.lot.price
, 2)
    db.session.add(PaymentHistory(user_id=current_user.id, booking_id=booking.id, amount_paid=amount))
    db.session.commit()

    flash(f"Spot released. You were charged ₹{amount}")
    return redirect(url_for('user_dashboard'))

@app.route('/user/bookings')
@login_required
def user_bookings():
    ist = pytz.timezone('Asia/Kolkata')
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.start_time.asc()).all()

    for i in bookings:
        utc_start = i.start_time.replace(tzinfo=timezone.utc)
        ist_start = utc_start.astimezone(ist)
        i.start_date = ist_start.strftime('%d %b, %Y')
        i.start_time_ist = ist_start.strftime('%I:%M %p')

        if i.end_time:
            utc_end = i.end_time.replace(tzinfo=timezone.utc)
            ist_end = utc_end.astimezone(ist)
            i.end_date = ist_end.strftime('%d %b, %Y')
            i.end_time_ist = ist_end.strftime('%I:%M %p') 
        else:
            i.end_date = None
            i.end_time_ist = None

    return render_template('user_bookings.html', bookings=bookings)


@app.route('/user/payments')
@login_required
def user_payments():
    if current_user.role != 'user': return "Unauthorized", 403
    payments = PaymentHistory.query.filter_by(user_id=current_user.id).all()
    total_paid = sum(payment.amount_paid or 0 for payment in payments)
    return render_template('user_payments.html', payments=payments, total_paid=total_paid)


@app.route('/user/available_lots')
@login_required
def available_lots():
    if current_user.role != 'user':
        return "Unauthorized", 403
    lots = ParkingLot.query.all()
    return render_template('available_lots.html', lots=lots)



if __name__ == '__main__':
    app.run(debug=True)
