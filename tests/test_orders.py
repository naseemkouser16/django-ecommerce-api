from decimal import Decimal

import pytest

from apps.catalog.models import Product
from apps.orders.models import Order


def _order(client, product, qty=2):
    return client.post(
        "/api/orders/",
        {"shipping_address": "1 Main St", "items": [{"product_id": product.id, "quantity": qty}]},
        format="json",
    )


@pytest.mark.django_db
def test_place_order_reserves_stock_and_snapshots_price(auth_client, product):
    resp = _order(auth_client, product, qty=2)
    assert resp.status_code == 201
    assert Decimal(resp.data["total"]) == Decimal("100.00")
    product.refresh_from_db()
    assert product.stock == 3

    # Changing the price later must not change the existing order.
    Product.objects.filter(pk=product.pk).update(price="999.00")
    resp = auth_client.get(f"/api/orders/{resp.data['id']}/")
    assert Decimal(resp.data["total"]) == Decimal("100.00")


@pytest.mark.django_db
def test_cannot_order_more_than_stock(auth_client, product):
    resp = _order(auth_client, product, qty=6)
    assert resp.status_code == 400
    product.refresh_from_db()
    assert product.stock == 5
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_cancel_restores_stock(auth_client, product):
    order_id = _order(auth_client, product, qty=2).data["id"]
    resp = auth_client.post(f"/api/orders/{order_id}/cancel/")
    assert resp.status_code == 200
    assert resp.data["status"] == "cancelled"
    product.refresh_from_db()
    assert product.stock == 5
    # Cancelling twice is an invalid transition.
    assert auth_client.post(f"/api/orders/{order_id}/cancel/").status_code == 400


@pytest.mark.django_db
def test_users_only_see_their_own_orders(auth_client, other_user, product):
    from rest_framework.test import APIClient

    order_id = _order(auth_client, product).data["id"]
    bob = APIClient()
    bob.force_authenticate(other_user)
    assert bob.get("/api/orders/").data["count"] == 0
    assert bob.get(f"/api/orders/{order_id}/").status_code == 404


@pytest.mark.django_db
def test_status_workflow_is_staff_only(auth_client, staff_client, product):
    order_id = _order(auth_client, product).data["id"]
    assert auth_client.patch(f"/api/orders/{order_id}/status/", {"status": "paid"}, format="json").status_code == 403

    assert staff_client.patch(f"/api/orders/{order_id}/status/", {"status": "paid"}, format="json").status_code == 200
    assert staff_client.patch(f"/api/orders/{order_id}/status/", {"status": "shipped"}, format="json").status_code == 200
    # shipped -> paid is not allowed
    resp = staff_client.patch(f"/api/orders/{order_id}/status/", {"status": "paid"}, format="json")
    assert resp.status_code == 400
