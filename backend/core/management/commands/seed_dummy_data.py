import io
import random
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.db import transaction
from faker import Faker
from PIL import Image, ImageDraw

from core.models import (
    Category,
    Order,
    OrderItem,
    Product,
    ProductImage,
    Review,
    UserProfile,
)


class Command(BaseCommand):
    help = "Seed dummy users, products, reviews, and orders for testing."

    def _build_dummy_image(self, label):
        """Generate a simple in-memory PNG image."""
        faker = Faker()
        bg_color = tuple(random.randint(70, 220) for _ in range(3))
        image = Image.new("RGB", (640, 640), color=bg_color)
        draw = ImageDraw.Draw(image)
        draw.text((30, 30), label[:28], fill=(255, 255, 255))
        draw.text((30, 80), faker.word().upper(), fill=(245, 245, 245))

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=f"{label.lower().replace(' ', '_')}.png")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()

        users_seed = [
            {"username": "dodo", "email": "dodo@trendify.local", "password": "1234"},
            {"username": "alice", "email": "alice@trendify.local", "password": "alice1234"},
            {"username": "bob", "email": "bob@trendify.local", "password": "bob1234"},
        ]

        users = {}
        for payload in users_seed:
            user, created = User.objects.get_or_create(
                username=payload["username"],
                defaults={"email": payload["email"]},
            )
            # Keep passwords in sync across runs for test convenience.
            user.email = payload["email"]
            user.set_password(payload["password"])
            user.save(update_fields=["email", "password"])
            users[payload["username"]] = user
            self.stdout.write(
                self.style.SUCCESS(f"User {'created' if created else 'updated'}: {user.username}")
            )
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.profile_pic.save(
                f"profile_{user.username}.png",
                self._build_dummy_image(f"{user.username} avatar"),
                save=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Profile image added: {user.username}"))

        categories_seed = [
            {
                "name": "Men",
                "slug": "men",
                "description": "Menswear collection",
                "parent_slug": None,
            },
            {
                "name": "Top-wear",
                "slug": "top-wear",
                "description": "Upper body apparel for men",
                "parent_slug": "men",
            },
            {
                "name": "Shirt",
                "slug": "shirt",
                "description": "Shirts under men's top-wear",
                "parent_slug": "top-wear",
            },
            {
                "name": "Women",
                "slug": "women",
                "description": "Womenswear collection",
                "parent_slug": None,
            },
            {
                "name": "Accessories",
                "slug": "accessories",
                "description": "Style add-ons",
                "parent_slug": None,
            },
        ]

        categories = {}
        for payload in categories_seed:
            parent = categories.get(payload["parent_slug"])
            category, created = Category.objects.update_or_create(
                slug=payload["slug"],
                defaults={
                    "name": payload["name"],
                    "description": payload["description"],
                    "parent": parent,
                },
            )
            categories[payload["slug"]] = category
            self.stdout.write(
                self.style.SUCCESS(
                    f"Category {'created' if created else 'updated'}: {category.name}"
                )
            )

        products_seed = [
            {
                "category_slug": "shirt",
                "name": "Black Hoodie",
                "slug": "black-hoodie",
                "description": "Fleece-lined everyday hoodie",
                "price": Decimal("49.99"),
                "stock": 20,
                "status": Product.ProductStatus.ACTIVE,
            },
            {
                "category_slug": "women",
                "name": "Classic Denim Jacket",
                "slug": "classic-denim-jacket",
                "description": "Light-wash jacket for casual outfits",
                "price": Decimal("69.50"),
                "stock": 15,
                "status": Product.ProductStatus.ACTIVE,
            },
            {
                "category_slug": "accessories",
                "name": "Minimalist Cap",
                "slug": "minimalist-cap",
                "description": "Unisex cap with adjustable strap",
                "price": Decimal("19.99"),
                "stock": 35,
                "status": Product.ProductStatus.ACTIVE,
            },
            {
                "category_slug": "top-wear",
                "name": "Street Joggers",
                "slug": "street-joggers",
                "description": "Soft cotton joggers with tapered fit",
                "price": Decimal("39.00"),
                "stock": 28,
                "status": Product.ProductStatus.ACTIVE,
            },
        ]

        products = {}
        for payload in products_seed:
            category = categories[payload["category_slug"]]
            product, created = Product.objects.update_or_create(
                slug=payload["slug"],
                defaults={
                    "category": category,
                    "name": payload["name"],
                    "description": payload["description"],
                    "price": payload["price"],
                    "stock": payload["stock"],
                    "status": payload["status"],
                },
            )
            products[payload["slug"]] = product
            self.stdout.write(
                self.style.SUCCESS(
                    f"Product {'created' if created else 'updated'}: {product.name}"
                )
            )
            product_image, _ = ProductImage.objects.get_or_create(
                product=product,
                is_primary=True,
                defaults={"alt_text": f"{product.name} primary image"},
            )
            product_image.alt_text = f"{product.name} primary image"
            product_image.image.save(
                f"product_{product.slug}.png",
                self._build_dummy_image(product.name),
                save=True,
            )
            self.stdout.write(
                self.style.SUCCESS(f"Product image added: {product.slug}")
            )

        reviews_seed = [
            {"username": "alice", "product_slug": "black-hoodie", "rating": 5, "comment": "Super comfy!"},
            {"username": "bob", "product_slug": "classic-denim-jacket", "rating": 4, "comment": "Great fit and fabric."},
            {"username": "dodo", "product_slug": "minimalist-cap", "rating": 5, "comment": "Clean look, perfect for daily wear."},
        ]

        for payload in reviews_seed:
            review, created = Review.objects.update_or_create(
                user=users[payload["username"]],
                product=products[payload["product_slug"]],
                defaults={
                    "rating": payload["rating"],
                    "comment": payload["comment"],
                },
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Review {'created' if created else 'updated'}: {review.user.username} -> {review.product.slug}"
                )
            )

        order_plans = [
            {
                "username": "alice",
                "status": Order.OrderStatus.PAID,
                "shipping_address": "221B Baker Street, London",
                "items": [
                    {"product_slug": "black-hoodie", "quantity": 1},
                    {"product_slug": "minimalist-cap", "quantity": 2},
                ],
            },
            {
                "username": "bob",
                "status": Order.OrderStatus.PENDING,
                "shipping_address": "742 Evergreen Terrace, Springfield",
                "items": [
                    {"product_slug": "street-joggers", "quantity": 1},
                    {"product_slug": "classic-denim-jacket", "quantity": 1},
                ],
            },
        ]

        for index, plan in enumerate(order_plans, start=1):
            order = Order.objects.create(
                user=users[plan["username"]],
                status=plan["status"],
                shipping_address=plan["shipping_address"],
                total_amount=Decimal("0.00"),
            )

            running_total = Decimal("0.00")
            for line in plan["items"]:
                product = products[line["product_slug"]]
                unit_price = product.price
                quantity = line["quantity"]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price,
                )
                running_total += unit_price * quantity

            order.total_amount = running_total
            order.save(update_fields=["total_amount"])
            self.stdout.write(self.style.SUCCESS(f"Order {index} created: #{order.id}"))

        self.stdout.write(self.style.SUCCESS("Dummy data seeded successfully."))
