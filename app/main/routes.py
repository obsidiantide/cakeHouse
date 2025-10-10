from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from decimal import Decimal
from ..models import db, Product, Category, Order, OrderItem

main_bp = Blueprint('main', __name__)


def _get_cart():
    return session.setdefault('cart', {})

def _save_cart(cart):
    session['cart'] = cart
    session.modified = True

@main_bp.route('/')
def home():
    featured = Product.query.filter_by(is_featured=True).limit(8).all()
    return render_template('home.html', featured=featured)

@main_bp.route('/catalog')
def catalog():
    q = request.args.get('q', '').strip()
    category_id = request.args.get('category')
    categories = Category.query.all()
    products_query = Product.query
    if q:
        like = f"%{q}%"
        products_query = products_query.filter(Product.name.ilike(like))
    if category_id:
        products_query = products_query.filter_by(category_id=category_id)
    products = products_query.order_by(Product.created_at.desc()).all()
    return render_template('catalog.html', products=products, categories=categories, q=q, category_id=category_id)

@main_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)

@main_bp.route('/cart')
def cart_view():
    cart = _get_cart()
    items = []
    total = Decimal('0.00')
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if not product:
            continue
        qty = int(qty)
        subtotal = Decimal(qty) * Decimal(product.price)
        total += subtotal
        items.append({'product': product, 'qty': qty, 'subtotal': subtotal})
    return render_template('cart.html', items=items, total=total)

@main_bp.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    cart = _get_cart()
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    _save_cart(cart)
    flash('Added to cart.', 'success')
    return redirect(request.referrer or url_for('main.cart_view'))

@main_bp.route('/cart/update', methods=['POST'])
def update_cart():
    cart = {}
    for key, value in request.form.items():
        if key.startswith('qty_'):
            pid = key.split('_', 1)[1]
            try:
                qty = max(0, int(value))
            except ValueError:
                qty = 0
            if qty > 0:
                cart[pid] = qty
    _save_cart(cart)
    flash('Cart updated.', 'info')
    return redirect(url_for('main.cart_view'))

@main_bp.route('/cart/remove/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    cart = _get_cart()
    cart.pop(str(product_id), None)
    _save_cart(cart)
    flash('Item removed.', 'info')
    return redirect(url_for('main.cart_view'))

@main_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    from wtforms import StringField, TextAreaField, SubmitField
    from flask_wtf import FlaskForm
    from wtforms.validators import DataRequired, Length

    class CheckoutForm(FlaskForm):
        address = StringField('Delivery Address', validators=[DataRequired(), Length(max=255)])
        phone = StringField('Phone', validators=[DataRequired(), Length(max=50)])
        notes = TextAreaField('Notes')
        submit = SubmitField('Place Order')

    cart = _get_cart()
    if not cart:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('main.catalog'))

    form = CheckoutForm()
    if form.validate_on_submit():
        # Validate stock first
        product_updates = []
        for pid, qty in cart.items():
            product = Product.query.get(int(pid))
            if not product:
                continue
            qty = int(qty)
            if product.stock_quantity is not None and product.stock_quantity < qty:
                flash(f"Insufficient stock for {product.name}. Available: {product.stock_quantity}", 'danger')
                return redirect(url_for('main.cart_view'))
            product_updates.append((product, qty))

        # Create order
        order = Order(user_id=current_user.id, status='pending', address=form.address.data, phone=form.phone.data, notes=form.notes.data)
        total = Decimal('0.00')
        for product, qty in product_updates:
            item = OrderItem(order=order, product_id=product.id, quantity=qty, unit_price=product.price)
            total += Decimal(qty) * Decimal(product.price)
            db.session.add(item)
            # Decrement stock
            if product.stock_quantity is not None:
                product.stock_quantity = max(0, int(product.stock_quantity) - int(qty))
                db.session.add(product)
        order.total_amount = total
        db.session.add(order)
        db.session.commit()
        # Clear cart
        session.pop('cart', None)
        flash('Order placed successfully!', 'success')
        return redirect(url_for('main.profile'))

    # For GET, compute totals
    items = []
    total = Decimal('0.00')
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if not product:
            continue
        qty = int(qty)
        subtotal = Decimal(qty) * Decimal(product.price)
        total += subtotal
        items.append({'product': product, 'qty': qty, 'subtotal': subtotal})

    return render_template('checkout.html', form=form, items=items, total=total)

@main_bp.route('/profile')
@login_required
def profile():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('profile.html', orders=orders)
