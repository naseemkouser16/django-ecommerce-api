import pytest

from apps.catalog.models import Product


@pytest.mark.django_db
def test_anyone_can_list_products(api_client, product):
    resp = api_client.get("/api/products/")
    assert resp.status_code == 200
    assert resp.data["count"] == 1
    assert resp.data["results"][0]["slug"] == "headphones"


@pytest.mark.django_db
def test_customer_cannot_create_product(auth_client, category):
    resp = auth_client.post("/api/products/", {"name": "X", "price": "1.00", "category": category.slug}, format="json")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_staff_can_create_product_and_slug_is_unique(staff_client, category):
    for _ in range(2):
        resp = staff_client.post(
            "/api/products/", {"name": "Smart Watch", "price": "199.00", "stock": 3, "category": category.slug}, format="json"
        )
        assert resp.status_code == 201
    assert sorted(Product.objects.values_list("slug", flat=True)) == ["smart-watch", "smart-watch-2"]


@pytest.mark.django_db
def test_filters_search_and_ordering(api_client, category):
    Product.objects.create(category=category, name="Cheap Cable", price="5.00", stock=0)
    Product.objects.create(category=category, name="Pricey Monitor", price="300.00", stock=2)
    Product.objects.create(category=category, name="Hidden", price="10.00", stock=2, is_active=False)

    names = lambda r: [p["name"] for p in r.data["results"]]  # noqa: E731
    assert names(api_client.get("/api/products/?min_price=100")) == ["Pricey Monitor"]
    assert names(api_client.get("/api/products/?in_stock=false")) == ["Cheap Cable"]
    assert names(api_client.get("/api/products/?search=monitor")) == ["Pricey Monitor"]
    assert names(api_client.get("/api/products/?ordering=price")) == ["Cheap Cable", "Pricey Monitor"]


@pytest.mark.django_db
def test_category_product_count(api_client, product):
    resp = api_client.get("/api/categories/")
    assert resp.data["results"][0]["product_count"] == 1
