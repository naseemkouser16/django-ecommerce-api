"""Business logic for orders, kept out of views so it is easy to test and reuse."""
from django.db import transaction
from django.db.models import F
from rest_framework.exceptions import ValidationError

from apps.catalog.models import Product

from .models import Order, OrderItem


@transaction.atomic
def place_order(*, user, shipping_address: str, items: list[dict]) -> Order:
    """Create an order and reserve stock atomically.

    Rows are locked with SELECT ... FOR UPDATE so two customers buying the last
    unit at the same time cannot both succeed.
    """
    quantities: dict[int, int] = {}
    for item in items:
        quantities[item["product_id"]] = quantities.get(item["product_id"], 0) + item["quantity"]

    products = {
        p.id: p
        for p in Product.objects.select_for_update().filter(id__in=quantities, is_active=True)
    }
    missing = set(quantities) - set(products)
    if missing:
        raise ValidationError({"items": f"Unknown or inactive product ids: {sorted(missing)}"})

    errors = [
        f"'{products[pid].name}': requested {qty}, only {products[pid].stock} left"
        for pid, qty in quantities.items()
        if products[pid].stock < qty
    ]
    if errors:
        raise ValidationError({"items": errors})

    order = Order.objects.create(user=user, shipping_address=shipping_address)
    OrderItem.objects.bulk_create(
        OrderItem(order=order, product=products[pid], quantity=qty, unit_price=products[pid].price)
        for pid, qty in quantities.items()
    )
    for pid, qty in quantities.items():
        product = products[pid]
        product.stock -= qty
        product.save(update_fields=["stock", "updated_at"])
    return order


@transaction.atomic
def change_status(order: Order, new_status: str) -> Order:
    order = Order.objects.select_for_update().get(pk=order.pk)
    if not order.can_transition_to(new_status):
        raise ValidationError({"status": f"Cannot change status from '{order.status}' to '{new_status}'."})

    if new_status == Order.Status.CANCELLED:
        # Put reserved stock back on the shelf.
        for item in order.items.all():
            Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)

    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    return order
