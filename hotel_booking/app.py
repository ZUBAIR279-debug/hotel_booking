from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hotel_booking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    elite_level = db.Column(db.String(20), default='Standard')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_admin = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Branch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(50), nullable=False)
    country = db.Column(db.String(50), nullable=False)
    address = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    amenities = db.Column(db.Text)  # JSON string
    image_url = db.Column(db.String(200))
    room_types = db.relationship('RoomType', backref='branch', lazy=True)

class RoomType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey('branch.id'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    price_per_night = db.Column(db.Float, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    amenities = db.Column(db.Text)  # JSON string
    image_url = db.Column(db.String(200))

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room_type_id = db.Column(db.Integer, db.ForeignKey('room_type.id'), nullable=False)
    check_in = db.Column(db.Date, nullable=False)
    check_out = db.Column(db.Date, nullable=False)
    guests = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='confirmed')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    special_requests = db.Column(db.Text)

    # Relationship to access room_type and user details
    room_type = db.relationship('RoomType', backref='bookings')
    user = db.relationship('User', backref='bookings')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    """Initialize the database with sample data"""
    db.create_all()
    
    # Check if we already have sample data
    if Branch.query.first() is None:
        print("Creating sample data...")
        
        # Create sample branches
        branch1 = Branch(
            name="Luxury Palace Downtown",
            city="New York",
            country="USA",
            address="123 Luxury Avenue, Manhattan, NY 10001",
            description="Experience ultimate luxury in the heart of Manhattan with stunning city views and world-class amenities.",
            amenities='["Spa", "Pool", "Fine Dining", "Fitness Center"]',
            image_url="https://images.unsplash.com/photo-1566073771259-6a8506099945?ixlib=rb-4.0.3&auto=format&fit=crop&w=2000&q=80"
        )
        
        branch2 = Branch(
            name="Oceanview Resort & Spa",
            city="Miami",
            country="USA",
            address="456 Beach Boulevard, Miami Beach, FL 33139",
            description="Beachfront luxury resort with private beach access, infinity pools, and premium spa services.",
            amenities='["Private Beach", "Infinity Pool", "Spa", "Water Sports"]',
            image_url="https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?ixlib=rb-4.0.3&auto=format&fit=crop&w=2000&q=80"
        )
        
        branch3 = Branch(
            name="Mountain Grand Hotel",
            city="Aspen",
            country="USA",
            address="789 Alpine Road, Aspen, CO 81611",
            description="Luxury mountain retreat offering ski-in/ski-out access, cozy fireplaces, and breathtaking mountain views.",
            amenities='["Ski Access", "Hot Tub", "Fireplace", "Mountain View"]',
            image_url="https://images.unsplash.com/photo-1564501049412-61c2a3083791?ixlib=rb-4.0.3&auto=format&fit=crop&w=2000&q=80"
        )
        
        db.session.add_all([branch1, branch2, branch3])
        db.session.commit()
        
        # Create sample room types
        room1 = RoomType(
            branch_id=1,
            name="Deluxe King Room",
            description="Spacious room with king bed, city views, and premium amenities.",
            price_per_night=299.00,
            capacity=2,
            amenities='["King Bed", "City View", "Mini Bar", "Smart TV"]',
            image_url="https://images.unsplash.com/photo-1611892440504-42a792e24d32?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        )
        
        room2 = RoomType(
            branch_id=1,
            name="Executive Suite",
            description="Luxurious suite with separate living area, workspace, and premium bathroom.",
            price_per_night=499.00,
            capacity=3,
            amenities='["Separate Living Area", "Workspace", "Premium Bathroom", "City View"]',
            image_url="https://images.unsplash.com/photo-1540518614846-7eded1027f2b?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        )
        
        room3 = RoomType(
            branch_id=2,
            name="Oceanfront Suite",
            description="Direct oceanfront suite with private balcony and stunning sea views.",
            price_per_night=599.00,
            capacity=4,
            amenities='["Ocean View", "Private Balcony", "King Bed", "Sofa Bed"]',
            image_url="https://images.unsplash.com/photo-1584132967334-10e028bd69f7?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        )

        room4 = RoomType(
            branch_id=2,
            name="Beach Villa",
            description="Private villa with direct beach access and personal butler service.",
            price_per_night=899.00,
            capacity=6,
            amenities='["Private Villa", "Beach Access", "Butler Service", "Private Pool"]',
            image_url="https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        )

        room5 = RoomType(
            branch_id=3,
            name="Mountain View Suite",
            description="Cozy suite with fireplace and panoramic mountain views.",
            price_per_night=399.00,
            capacity=4,
            amenities='["Mountain View", "Fireplace", "Balcony", "Hot Tub Access"]',
            image_url="https://images.unsplash.com/photo-1590490360182-c33d57733427?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        )
        
        db.session.add_all([room1, room2, room3, room4, room5])
        db.session.commit()

        # Create admin user
        admin_user = User(
            username='admin',
            email='admin@luxurystays.com',
            first_name='Admin',
            last_name='User',
            is_admin=True
        )
        admin_user.set_password('admin123')
        
        # Create regular user
        regular_user = User(
            username='john_doe',
            email='john@example.com',
            first_name='John',
            last_name='Doe'
        )
        regular_user.set_password('password123')
        
        db.session.add_all([admin_user, regular_user])
        db.session.commit()
        
        print("Sample data added successfully!")
        print("Admin credentials: admin@luxurystays.com / admin123")
        print("User credentials: john@example.com / password123")

# Routes
@app.route('/')
def home():
    branches = Branch.query.limit(3).all()
    return render_template('home.html', branches=branches)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Login successful!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('home'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken', 'error')
            return render_template('register.html')
        
        user = User(
            username=username, 
            email=email,
            first_name=first_name,
            last_name=last_name
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('home'))

@app.route('/profile')
@login_required
def profile():
    user_bookings = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template('profile.html', bookings=user_bookings)

@app.route('/branches')
def branches():
    all_branches = Branch.query.all()
    return render_template('branches.html', branches=all_branches)

@app.route('/branch/<int:branch_id>')
def branch_detail(branch_id):
    branch = Branch.query.get_or_404(branch_id)
    room_types = RoomType.query.filter_by(branch_id=branch_id).all()
    return render_template('branch_detail.html', branch=branch, room_types=room_types)

@app.route('/booking/<int:room_type_id>', methods=['GET', 'POST'])
@login_required
def booking(room_type_id):
    room_type = RoomType.query.get_or_404(room_type_id)
    
    if request.method == 'POST':
        try:
            check_in = datetime.strptime(request.form.get('check_in'), '%Y-%m-%d').date()
            check_out = datetime.strptime(request.form.get('check_out'), '%Y-%m-%d').date()
            guests = int(request.form.get('guests'))
            
            # Validate dates
            if check_in >= check_out:
                flash('Check-out date must be after check-in date', 'error')
                return render_template('booking.html', room_type=room_type)
            
            if check_in < datetime.now().date():
                flash('Check-in date cannot be in the past', 'error')
                return render_template('booking.html', room_type=room_type)
            
            nights = (check_out - check_in).days
            total_price = nights * room_type.price_per_night
            
            booking = Booking(
                user_id=current_user.id,
                room_type_id=room_type_id,
                check_in=check_in,
                check_out=check_out,
                guests=guests,
                total_price=total_price,
                special_requests=request.form.get('special_requests')
            )
            
            db.session.add(booking)
            db.session.commit()
            
            flash(f'Booking confirmed! Total: ${total_price:.2f}', 'success')
            return redirect(url_for('profile'))
            
        except ValueError as e:
            flash('Invalid date format. Please use the date picker.', 'error')
    
    return render_template('booking.html', room_type=room_type)

@app.route('/honeymoon-packages')
def honeymoon_packages():
    return render_template('honeymoon_packages.html')

# Honeymoon Packages Routes
@app.route('/honeymoon-booking/<package_type>', methods=['GET', 'POST'])
@login_required
def honeymoon_booking(package_type):
    package_details = {
        'tropical': {
            'name': 'Tropical Paradise Package',
            'description': '7 nights in our luxury beachfront villa with private beach access, couples spa treatment, romantic candlelight dinner, and sunset cruise.',
            'price': 3299.00,
            'nights': 7,
            'image': 'https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'features': ['Private beach access', 'Couples spa treatment', 'Romantic candlelight dinner', 'Sunset cruise']
        },
        'mountain': {
            'name': 'Mountain Retreat Package', 
            'description': '5 nights in our secluded mountain lodge with private hot tub, guided nature walks, fireplace suite, and gourmet picnic basket.',
            'price': 2499.00,
            'nights': 5,
            'image': 'https://images.unsplash.com/photo-1564501049412-61c2a3083791?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'features': ['Private hot tub', 'Guided nature walks', 'Fireplace suite', 'Gourmet picnic basket']
        },
        'urban': {
            'name': 'Urban Romance Package',
            'description': '4 nights in our premium city suite with rooftop dining experience, theater tickets, luxury car service, and shopping concierge.',
            'price': 1899.00,
            'nights': 4,
            'image': 'https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'features': ['Rooftop dining experience', 'Theater tickets', 'Luxury car service', 'Shopping concierge']
        }
    }
    
    package = package_details.get(package_type)
    if not package:
        flash('Package not found', 'error')
        return redirect(url_for('honeymoon_packages'))
    
    if request.method == 'POST':
        try:
            check_in = datetime.strptime(request.form.get('check_in'), '%Y-%m-%d').date()
            check_out = datetime.strptime(request.form.get('check_out'), '%Y-%m-%d').date()
            guests = int(request.form.get('guests', 2))
            
            # Validate dates
            if check_in >= check_out:
                flash('Check-out date must be after check-in date', 'error')
                return render_template('honeymoon_booking.html', package=package, package_type=package_type)
            
            if check_in < datetime.now().date():
                flash('Check-in date cannot be in the past', 'error')
                return render_template('honeymoon_booking.html', package=package, package_type=package_type)
            
            # For honeymoon packages, use fixed price
            total_price = package['price']
            
            # Create special booking for honeymoon package
            booking = Booking(
                user_id=current_user.id,
                room_type_id=1,  # Using a default room type for packages
                check_in=check_in,
                check_out=check_out,
                guests=guests,
                total_price=total_price,
                status='confirmed',
                special_requests=f"Honeymoon Package: {package['name']}. {request.form.get('special_requests', '')}"
            )
            
            db.session.add(booking)
            db.session.commit()
            
            flash(f'Honeymoon package booked successfully! Total: ${total_price:.2f}', 'success')
            return redirect(url_for('profile'))
            
        except ValueError as e:
            flash('Invalid date format. Please use the date picker.', 'error')
    
    return render_template('honeymoon_booking.html', package=package, package_type=package_type)

# Contact Route for Romance Coordinator
@app.route('/contact-romance-coordinator')
def contact_romance_coordinator():
    flash('Our romance coordinator will contact you within 24 hours!', 'success')
    return redirect(url_for('honeymoon_packages'))


@app.route('/elite-levels')
def elite_levels():
    return render_template('elite_levels.html')

@app.route('/meetings')
def meetings():
    return render_template('meetings.html')

@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('home'))
    
    total_bookings = Booking.query.count()
    total_users = User.query.count()
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(5).all()
    
    return render_template('admin_dashboard.html', 
                         total_bookings=total_bookings,
                         total_users=total_users,
                         recent_bookings=recent_bookings)

# API Routes
@app.route('/api/branches')
def api_branches():
    branches = Branch.query.all()
    return jsonify([{
        'id': branch.id,
        'name': branch.name,
        'city': branch.city,
        'country': branch.country,
        'image_url': branch.image_url
    } for branch in branches])

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

if __name__ == '__main__':
    with app.app_context():
        init_db()

    app.run(debug=True)