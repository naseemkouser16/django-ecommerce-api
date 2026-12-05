from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.catalog.models import Category, Product

DATA = {
    "Electronics": [("Wireless Headphones", "79.99", 25), ("Mechanical Keyboard", "119.00", 12), ("USB-C Hub", "34.50", 40)],
    "Books": [("Clean Code", "32.00", 15), ("Designing Data-Intensive Applications", "45.00", 8)],
    "Home": [("Ceramic Coffee Mug", "12.99", 60), ("Desk Lamp", "29.99", 0)],
}


class Command(BaseCommand):
    help = "Load demo categories, products and an admin user (admin / admin12345)."

    def handle(self, *args, **options):
        for cat_name, products in DATA.items():
            category, _ = Category.objects.get_or_create(name=cat_name)
            for name, price, stock in products:
                Product.objects.get_or_create(
                    name=name, defaults={"category": category, "price": Decimal(price), "stock": stock}
                )
        User = get_user_model()
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin12345")
        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
