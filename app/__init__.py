from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from .config import Config

# Extensions (db is imported from models to avoid duplicate instances)
from .models import db as _db, User, Product, Category, Order, OrderItem, Tag, Review, Address, PaymentMethod

_migrate = Migrate()
_login = LoginManager()
_login.login_view = "auth.login"
_admin = Admin(name="SweetCrumb Admin", template_mode="bootstrap4")


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Init extensions
    _db.init_app(app)
    _migrate.init_app(app, _db)
    _login.init_app(app)
    _admin.init_app(app)

    # Blueprints
    from .auth.routes import auth_bp
    from .main.routes import main_bp
    from .api.routes import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    # Flask-Admin secure views
    class SecureModelView(ModelView):
        def is_accessible(self):
            from flask_login import current_user
            return current_user.is_authenticated and getattr(current_user, "is_admin", False)

        def inaccessible_callback(self, name, **kwargs):
            from flask import redirect, url_for
            return redirect(url_for("auth.login"))

    with app.app_context():
        _admin.add_view(SecureModelView(User, _db.session))
        _admin.add_view(SecureModelView(Product, _db.session))
        _admin.add_view(SecureModelView(Category, _db.session))
        _admin.add_view(SecureModelView(Tag, _db.session))
        _admin.add_view(SecureModelView(Review, _db.session))
        _admin.add_view(SecureModelView(Address, _db.session))
        _admin.add_view(SecureModelView(PaymentMethod, _db.session))
        _admin.add_view(SecureModelView(Order, _db.session))
        _admin.add_view(SecureModelView(OrderItem, _db.session))

        _db.create_all()

    # CLI: create admin user
    @app.cli.command("create-admin")
    def create_admin():
        """Create a default admin user if not exists."""
        if not User.query.filter_by(email="admin@sweetcrumb.local").first():
            u = User(email="admin@sweetcrumb.local", name="Admin", is_admin=True)
            u.set_password("admin123")
            _db.session.add(u)
            _db.session.commit()
            print("Admin user created: admin@sweetcrumb.local / admin123")
        else:
            print("Admin user already exists")

    # Flask-Login user loader
    @_login.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    return app

# Re-export for other modules
from .models import db as db
