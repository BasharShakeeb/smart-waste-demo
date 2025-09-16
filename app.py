from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import os
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///collect_me_iot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'manager' or 'driver'
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Bin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bin_id = db.Column(db.String(50), unique=True, nullable=False)
    location = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    fill_level = db.Column(db.Integer, default=0)  # 0-100%
    temperature = db.Column(db.Float)
    angle = db.Column(db.Float)
    battery_level = db.Column(db.Integer, default=100)
    status = db.Column(db.String(20), default='active')  # active, inactive, maintenance
    last_collected = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    license_number = db.Column(db.String(50))
    vehicle_id = db.Column(db.String(50))
    status = db.Column(db.String(20), default='offline')  # online, offline, busy, break
    current_location_lat = db.Column(db.Float)
    current_location_lng = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    user = db.relationship('User', backref='driver_profile')

class Vehicle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.String(50), unique=True, nullable=False)
    vehicle_type = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Float)  # in cubic meters
    status = db.Column(db.String(20), default='available')  # available, in_use, maintenance
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.String(50), unique=True, nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicle.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, assigned, in_progress, completed, cancelled
    priority = db.Column(db.String(20), default='normal')  # low, normal, high, urgent
    scheduled_time = db.Column(db.DateTime)
    started_time = db.Column(db.DateTime)
    completed_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    driver = db.relationship('Driver', backref='tasks')
    vehicle = db.relationship('Vehicle', backref='tasks')

class TaskBin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('task.id'), nullable=False)
    bin_id = db.Column(db.Integer, db.ForeignKey('bin.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, collected, skipped
    collected_time = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    
    # Relationships
    task = db.relationship('Task', backref='task_bins')
    bin = db.relationship('Bin', backref='task_bins')

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        if session['role'] == 'manager':
            return redirect(url_for('dashboard'))
        else:
            return redirect(url_for('driver_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        
        user = User.query.filter_by(email=email, password=password, role=role).first()
        
        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['name'] = user.name
            
            if role == 'manager':
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('driver_dashboard'))
        else:
            flash('بيانات الدخول غير صحيحة', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    # Get statistics
    total_bins = Bin.query.count()
    full_bins = Bin.query.filter(Bin.fill_level >= 80).count()
    active_bins = Bin.query.filter(Bin.status == 'active').count()
    active_drivers = Driver.query.filter(Driver.status == 'online').count()
    
    # Get recent bins
    bins = Bin.query.order_by(Bin.fill_level.desc()).limit(10).all()
    
    # Get drivers
    drivers = Driver.query.join(User).all()
    
    return render_template('dashboard.html', 
                         total_bins=total_bins,
                         full_bins=full_bins,
                         active_bins=active_bins,
                         active_drivers=active_drivers,
                         bins=bins,
                         drivers=drivers)

@app.route('/bins')
def bins_management():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    bins = Bin.query.all()
    return render_template('bins.html', bins=bins)

@app.route('/live-map')
def live_map():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    bins = Bin.query.all()
    drivers = Driver.query.filter(Driver.status == 'online').all()
    
    return render_template('live_map.html', bins=bins, drivers=drivers)

@app.route('/drivers')
def drivers_management():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    drivers = Driver.query.join(User).all()
    return render_template('drivers.html', drivers=drivers)

@app.route('/create-task')
def create_task():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    full_bins = Bin.query.filter(Bin.fill_level >= 80).all()
    drivers = Driver.query.join(User).all()
    vehicles = Vehicle.query.filter(Vehicle.status == 'available').all()
    
    return render_template('create_task.html', 
                         full_bins=full_bins,
                         drivers=drivers,
                         vehicles=vehicles)

@app.route('/driver-dashboard')
def driver_dashboard():
    if 'user_id' not in session or session['role'] != 'driver':
        return redirect(url_for('login'))
    
    # Get driver's current tasks
    driver = Driver.query.filter_by(user_id=session['user_id']).first()
    if driver:
        tasks = Task.query.filter_by(driver_id=driver.id, status='in_progress').all()
    else:
        tasks = []
    
    return render_template('driver_dashboard.html', tasks=tasks)

@app.route('/reports')
def reports():
    if 'user_id' not in session or session['role'] != 'manager':
        return redirect(url_for('login'))
    
    return render_template('reports.html')

# API Routes
@app.route('/api/bins')
def api_bins():
    bins = Bin.query.all()
    return jsonify([{
        'id': bin.id,
        'bin_id': bin.bin_id,
        'location': bin.location,
        'latitude': bin.latitude,
        'longitude': bin.longitude,
        'fill_level': bin.fill_level,
        'temperature': bin.temperature,
        'angle': bin.angle,
        'battery_level': bin.battery_level,
        'status': bin.status,
        'last_collected': bin.last_collected.isoformat() if bin.last_collected else None
    } for bin in bins])

@app.route('/api/create-task', methods=['POST'])
def api_create_task():
    data = request.json
    
    # Create new task
    task = Task(
        task_id=f"TASK-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        driver_id=data['driver_id'],
        vehicle_id=data['vehicle_id'],
        priority=data.get('priority', 'normal'),
        scheduled_time=datetime.fromisoformat(data['scheduled_time'])
    )
    
    db.session.add(task)
    db.session.commit()
    
    # Add bins to task
    for bin_id in data['bin_ids']:
        task_bin = TaskBin(task_id=task.id, bin_id=bin_id)
        db.session.add(task_bin)
    
    db.session.commit()
    
    return jsonify({'success': True, 'task_id': task.task_id})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        
        # Create sample data if database is empty
        if User.query.count() == 0:
            # Create sample users
            manager = User(
                username='admin',
                email='admin@collectme.com',
                password='admin123',
                role='manager',
                name='مدير النظام'
            )
            driver1 = User(
                username='ahmed',
                email='ahmed@collectme.com',
                password='driver123',
                role='driver',
                name='أحمد علي'
            )
            driver2 = User(
                username='sarah',
                email='sarah@collectme.com',
                password='driver123',
                role='driver',
                name='سارة أحمد'
            )
            
            db.session.add(manager)
            db.session.add(driver1)
            db.session.add(driver2)
            db.session.commit()
            
            # Create sample drivers
            driver1_obj = Driver(user_id=driver1.id, license_number='D123456', vehicle_id='V001')
            driver2_obj = Driver(user_id=driver2.id, license_number='D789012', vehicle_id='V002')
            
            db.session.add(driver1_obj)
            db.session.add(driver2_obj)
            db.session.commit()
            
            # Create sample vehicles
            vehicle1 = Vehicle(vehicle_id='V001', vehicle_type='شاحنة صغيرة', capacity=5.0)
            vehicle2 = Vehicle(vehicle_id='V002', vehicle_type='شاحنة متوسطة', capacity=8.0)
            
            db.session.add(vehicle1)
            db.session.add(vehicle2)
            db.session.commit()
            
            # Create sample bins
            bins_data = [
                {'bin_id': 'BIN001', 'location': 'الشارع الرئيسي 123', 'fill_level': 85, 'latitude': 24.7136, 'longitude': 46.6753},
                {'bin_id': 'BIN002', 'location': 'شارع المنتزه 456', 'fill_level': 45, 'latitude': 24.7146, 'longitude': 46.6763},
                {'bin_id': 'BIN003', 'location': 'شارع البلوط 789', 'fill_level': 10, 'latitude': 24.7156, 'longitude': 46.6773},
                {'bin_id': 'BIN004', 'location': 'ساحة وسط المدينة', 'fill_level': 90, 'latitude': 24.7166, 'longitude': 46.6783},
                {'bin_id': 'BIN005', 'location': 'مركز التسوق', 'fill_level': 60, 'latitude': 24.7176, 'longitude': 46.6793},
            ]
            
            for bin_data in bins_data:
                bin_obj = Bin(**bin_data)
                db.session.add(bin_obj)
            
            db.session.commit()
    
    app.run(debug=True)
