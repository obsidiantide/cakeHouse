def test_products_endpoint_lists_products(client, cake):
    resp = client.get("/api/products")
    assert resp.status_code == 200
    assert [p["name"] for p in resp.get_json()] == ["Honey Cake"]


def test_cart_requires_login(client):
    assert client.get("/api/cart").status_code in (302, 401)
