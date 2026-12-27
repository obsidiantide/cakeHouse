from app.models import db, Order, Product


def test_add_to_cart(auth_client, cake):
    resp = auth_client.post("/api/cart", json={"product_id": cake.id, "quantity": 2})
    assert resp.status_code == 200
    assert resp.get_json()["cart"] == {str(cake.id): 2}


def test_add_to_cart_rejects_unknown_product(auth_client):
    resp = auth_client.post("/api/cart", json={"product_id": 999})
    assert resp.status_code == 404


def test_add_to_cart_rejects_bad_payload(auth_client, cake):
    assert auth_client.post("/api/cart", data="nope", content_type="application/json").status_code == 400
    assert auth_client.post("/api/cart", json={"product_id": "abc"}).status_code == 400
    assert auth_client.post("/api/cart", json={"product_id": cake.id, "quantity": 0}).status_code == 400
    assert auth_client.post("/api/cart", json={"product_id": cake.id, "quantity": "two"}).status_code == 400


def test_add_to_cart_respects_stock(auth_client, cake):
    resp = auth_client.post("/api/cart", json={"product_id": cake.id, "quantity": 6})
    assert resp.status_code == 400
    assert resp.get_json()["available"] == 5


def test_update_cart_drops_invalid_entries(auth_client, cake):
    resp = auth_client.put("/api/cart", json={str(cake.id): 3, "999": 1, "x": 2, "": "bad"})
    assert resp.status_code == 200
    assert resp.get_json()["cart"] == {str(cake.id): 3}


def test_update_cart_rejects_non_object(auth_client):
    assert auth_client.put("/api/cart", json=[1, 2]).status_code == 400


def test_create_order_requires_contact_details(auth_client, cake):
    auth_client.post("/api/cart", json={"product_id": cake.id})
    resp = auth_client.post("/api/orders", json={"address": "  "})
    assert resp.status_code == 400
    assert set(resp.get_json()["fields"]) == {"address", "phone"}
    assert Order.query.count() == 0


def test_create_order_with_empty_cart(auth_client):
    resp = auth_client.post("/api/orders", json={"address": "Nizami 10", "phone": "+994501234567"})
    assert resp.status_code == 400


def test_create_order_updates_stock_and_clears_cart(auth_client, cake):
    auth_client.post("/api/cart", json={"product_id": cake.id, "quantity": 2})
    resp = auth_client.post("/api/orders", json={"address": "Nizami 10", "phone": "+994501234567"})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total_amount"] == 25.0
    assert db.session.get(Product, cake.id).stock_quantity == 3
    assert auth_client.get("/api/cart").get_json() == {}

    detail = auth_client.get(f"/api/orders/{body['order_id']}").get_json()
    assert detail["items"][0]["quantity"] == 2


def test_create_order_when_products_disappeared(auth_client, cake):
    auth_client.post("/api/cart", json={"product_id": cake.id})
    db.session.delete(cake)
    db.session.commit()
    resp = auth_client.post("/api/orders", json={"address": "Nizami 10", "phone": "+994501234567"})
    assert resp.status_code == 400
    assert Order.query.count() == 0
