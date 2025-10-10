from datetime import datetime
from decimal import Decimal
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

# SQLAlchemy instance exported for import in app factory
_db = SQLAlchemy()

def db():
    return _db

class BaseModel(_db.Model):
    __abstract__ = True
    id = _db.Column(_db.Integer, primary_key=True)
    created_at = _db.Column(_db.DateTime, default=datetime.utcnow)
    updated_at = _db.Column(_db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class User(UserMixin, BaseModel):
    __tablename__ = "users"
    email = _db.Column(_db.String(120), unique=True, nullable=False)
    name = _db.Column(_db.String(120), nullable=False)
    password_hash = _db.Column(_db.String(256), nullable=False)
    is_admin = _db.Column(_db.Boolean, default=False)

    orders = _db.relationship("Order", backref="user", lazy=True)
    addresses = _db.relationship("Address", backref="user", lazy=True, cascade="all, delete-orphan")
    payment_methods = _db.relationship("PaymentMethod", backref="user", lazy=True, cascade="all, delete-orphan")
    reviews = _db.relationship("Review", backref="user", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

class Category(BaseModel):
    __tablename__ = "categories"
    name = _db.Column(_db.String(80), unique=True, nullable=False)
    description = _db.Column(_db.Text)

    products = _db.relationship("Product", backref="category", lazy=True)

class Product(BaseModel):
    __tablename__ = "products"
    name = _db.Column(_db.String(120), nullable=False)
    price = _db.Column(_db.Numeric(10, 2), nullable=False)
    short_desc = _db.Column(_db.String(200))
    description = _db.Column(_db.Text)
    image_url = _db.Column(_db.String(255))
    is_featured = _db.Column(_db.Boolean, default=False)
    stock_quantity = _db.Column(_db.Integer, default=0)

    category_id = _db.Column(_db.Integer, _db.ForeignKey("categories.id"))

    # Relationships
    reviews = _db.relationship("Review", backref="product", lazy=True, cascade="all, delete-orphan")
    tags = _db.relationship(
        "Tag",
        secondary="product_tags",
        back_populates="products",
    )

    @property
    def average_rating(self):
        if not self.reviews:
            return None
        total = sum(r.rating for r in self.reviews if r.rating is not None)
        count = len([r for r in self.reviews if r.rating is not None])
        return round(total / count, 2) if count else None

class Order(BaseModel):
    __tablename__ = "orders"
    user_id = _db.Column(_db.Integer, _db.ForeignKey("users.id"))
    status = _db.Column(_db.String(20), default="pending")  # pending, baking, out_for_delivery, delivered, cancelled
    total_amount = _db.Column(_db.Numeric(10, 2), default=0)
    address = _db.Column(_db.String(255))
    phone = _db.Column(_db.String(50))
    notes = _db.Column(_db.Text)

    items = _db.relationship("OrderItem", backref="order", lazy=True, cascade="all, delete-orphan")

class OrderItem(BaseModel):
    __tablename__ = "order_items"
    order_id = _db.Column(_db.Integer, _db.ForeignKey("orders.id"), nullable=False)
    product_id = _db.Column(_db.Integer, _db.ForeignKey("products.id"), nullable=False)
    quantity = _db.Column(_db.Integer, default=1)
    unit_price = _db.Column(_db.Numeric(10, 2), nullable=False)

    product = _db.relationship("Product")

    @property
    def subtotal(self) -> Decimal:
        return Decimal(self.quantity) * Decimal(self.unit_price)

class Tag(BaseModel):
    __tablename__ = "tags"
    name = _db.Column(_db.String(50), unique=True, nullable=False)
    products = _db.relationship(
        "Product",
        secondary="product_tags",
        back_populates="tags",
    )

class ProductTag(_db.Model):
    __tablename__ = "product_tags"
    product_id = _db.Column(_db.Integer, _db.ForeignKey("products.id"), primary_key=True)
    tag_id = _db.Column(_db.Integer, _db.ForeignKey("tags.id"), primary_key=True)

class Review(BaseModel):
    __tablename__ = "reviews"
    user_id = _db.Column(_db.Integer, _db.ForeignKey("users.id"), nullable=False)
    product_id = _db.Column(_db.Integer, _db.ForeignKey("products.id"), nullable=False)
    rating = _db.Column(_db.Integer)  # 1..5
    title = _db.Column(_db.String(120))
    body = _db.Column(_db.Text)

class Address(BaseModel):
    __tablename__ = "addresses"
    user_id = _db.Column(_db.Integer, _db.ForeignKey("users.id"), nullable=False)
    label = _db.Column(_db.String(80))  # e.g., Home, Work
    line1 = _db.Column(_db.String(120), nullable=False)
    line2 = _db.Column(_db.String(120))
    city = _db.Column(_db.String(80))
    state = _db.Column(_db.String(80))
    postal_code = _db.Column(_db.String(20))
    country = _db.Column(_db.String(2), default="AZ")  # ISO country code

class PaymentMethod(BaseModel):
    __tablename__ = "payment_methods"
    user_id = _db.Column(_db.Integer, _db.ForeignKey("users.id"), nullable=False)
    brand = _db.Column(_db.String(20))  # Visa, MasterCard
    last4 = _db.Column(_db.String(4))
    token = _db.Column(_db.String(120))  # tokenized placeholder for test mode

# Alias for imports from app.__init__
db = _db
