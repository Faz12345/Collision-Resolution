import os
import getpass
from backend.app import create_app
from backend.app.models import User, db

app = create_app('development')

with app.app_context():
    if User.query.filter_by(username='admin').first():
        print("⚠️  Admin already exists. Exiting.")
    else:
        # Fix #9: never hardcode credentials — read from env or prompt securely
        password = os.environ.get('ADMIN_PASSWORD') or getpass.getpass("Set admin password: ")
        if len(password) < 8:
            print("❌ Password must be at least 8 characters.")
            exit(1)
        admin = User(username='admin', email='admin@clinic.com', role='admin')
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin created successfully.")
