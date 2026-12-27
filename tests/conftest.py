import pytest

from app import create_app
from app.config import Config
from app.models import db, Product, User


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test"


@pytest.fixture(scope="session")
def app():
    # Flask-Admin keeps a module-level instance, so build the app only once.
    return create_app(TestConfig)


@pytest.fixture(autouse=True)
def clean_db(app):
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(app):
    u = User(email="buyer@example.com", name="Buyer")
    u.set_password("secret123")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture
def auth_client(client, user):
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True
    return client


@pytest.fixture
def cake(app):
    p = Product(name="Honey Cake", price=12.50, stock_quantity=5)
    db.session.add(p)
    db.session.commit()
    return p
