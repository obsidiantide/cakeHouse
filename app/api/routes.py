from flask import Blueprint, jsonify, request, session
from flask_login import login_required, current_user
from ..models import db, Product, Order, OrderItem, Category, Tag
from decimal import Decimal

api_bp = Blueprint('api', __name__)


def _get_cart():
    return session.setdefault('cart', {})

def _save_cart(cart):
    session['cart'] = cart
    session.modified = True

@api_bp.get('/products')
def products_list():
    q = request.args.get('q', '').strip()
    category_id = request.args.get('category')
    tag = request.args.get('tag')
    featured = request.args.get('featured')
    min_price = request.args.get('min_price')
    max_price = request.args.get('max_price')
    sort = request.args.get('sort', 'new')  # new, price_asc, price_desc, featured

    query = Product.query
    if q:
        like = f"%{q}%"
        query = query.filter(Product.name.ilike(like))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if featured in ('1', 'true', 'True'):
        query = query.filter(Product.is_featured.is_(True))
    if min_price:
        try:
            query = query.filter(Product.price >= Decimal(min_price))
        except Exception:
            pass
    if max_price:
        try:
            query = query.filter(Product.price <= Decimal(max_price))
        except Exception:
            pass
    if tag:
        query = query.join(Product.tags).filter(Tag.name == tag)

    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort == 'featured':
        query = query.order_by(Product.is_featured.desc(), Product.created_at.desc())
    else:
        query = query.order_by(Product.created_at.desc())

    products = [
        {
            'id': p.id,
            'name': p.name,
            'price': float(p.price),
            'short_desc': p.short_desc,
            'image_url': p.image_url,
            'category_id': p.category_id,
            'average_rating': p.average_rating,
            'stock_quantity': p.stock_quantity,
            'is_featured': p.is_featured,
            'tags': [t.name for t in p.tags] if p.tags else [],
        } for p in query.all()
    ]
    return jsonify(products)

@api_bp.get('/products/<int:pid>')
def product_get(pid):
    p = Product.query.get_or_404(pid)
    return jsonify({'id': p.id, 'name': p.name, 'price': float(p.price), 'short_desc': p.short_desc, 'description': p.description, 'image_url': p.image_url, 'category_id': p.category_id})

@api_bp.get('/cart')
@login_required
def cart_get():
    cart = _get_cart()
    return jsonify(cart)

@api_bp.post('/cart')
@login_required
def cart_add():
    data = request.get_json(force=True) or {}
    pid = str(data.get('product_id'))
    qty = int(data.get('quantity', 1))
    cart = _get_cart()
    cart[pid] = cart.get(pid, 0) + max(qty, 1)
    _save_cart(cart)
    return jsonify({'ok': True, 'cart': cart})

@api_bp.put('/cart')
@login_required
def cart_update():
    data = request.get_json(force=True) or {}
    cart = {}
    for pid, qty in data.items():
        try:
            qty = int(qty)
        except Exception:
            qty = 0
        if qty > 0:
            cart[str(pid)] = qty
    _save_cart(cart)
    return jsonify({'ok': True, 'cart': cart})

@api_bp.delete('/cart/<int:pid>')
@login_required
def cart_delete(pid):
    cart = _get_cart()
    cart.pop(str(pid), None)
    _save_cart(cart)
    return jsonify({'ok': True, 'cart': cart})

@api_bp.get('/orders')
@login_required
def orders_list():
    orders = Order.query.filter_by(user_id=current_user.id).all()
    return jsonify([
        {'id': o.id, 'status': o.status, 'total_amount': float(o.total_amount)} for o in orders
    ])

@api_bp.post('/orders')
@login_required
def orders_create():
    data = request.get_json(force=True) or {}
    address = data.get('address')
    phone = data.get('phone')
    notes = data.get('notes')
    cart = _get_cart()
    if not cart:
        return jsonify({'error': 'Cart is empty'}), 400
    # Stock validation first
    products_to_update = []
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if not product:
            continue
        qty = int(qty)
        if product.stock_quantity is not None and product.stock_quantity < qty:
            return jsonify({'error': f'Insufficient stock for {product.name}', 'available': product.stock_quantity}), 400
        products_to_update.append((product, qty))

    order = Order(user_id=current_user.id, status='pending', address=address, phone=phone, notes=notes)
    total = Decimal('0.00')
    for product, qty in products_to_update:
        item = OrderItem(order=order, product_id=product.id, quantity=qty, unit_price=product.price)
        total += Decimal(qty) * Decimal(product.price)
        db.session.add(item)
        if product.stock_quantity is not None:
            product.stock_quantity = max(0, int(product.stock_quantity) - int(qty))
            db.session.add(product)
    order.total_amount = total
    db.session.add(order)
    db.session.commit()
    session.pop('cart', None)
    return jsonify({'ok': True, 'order_id': order.id, 'status': order.status, 'total_amount': float(order.total_amount)})

@api_bp.get('/orders/<int:order_id>')
@login_required
def order_get(order_id: int):
    o = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
    return jsonify({
        'id': o.id,
        'status': o.status,
        'total_amount': float(o.total_amount),
        'items': [
            {
                'product_id': i.product_id,
                'name': i.product.name if i.product else None,
                'quantity': i.quantity,
                'unit_price': float(i.unit_price),
                'subtotal': float(i.subtotal),
            } for i in o.items
        ]
    })
