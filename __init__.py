from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from sqlalchemy import inspect as sa_inspect
from config import config

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name='production'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "https://yourdomain.com"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.patients import patients_bp
    from app.routes.appointments import appointments_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api')
    app.register_blueprint(patients_bp, url_prefix='/api')
    app.register_blueprint(appointments_bp, url_prefix='/api')
    
    # Health check
    @app.route('/api/health')
    def health():
        # Fix #7: engine.has_table() was removed in SQLAlchemy 2.x; use inspect() instead
        try:
            db_ok = sa_inspect(db.engine).has_table('patient')
        except Exception:
            db_ok = False
        return {
            'status': 'healthy',
            'version': '1.0.0',
            'database': db_ok
        }
    
    return app
