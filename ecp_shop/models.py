from django.db import models

# Create your models here.

from django.conf import settings


class Product(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    category = models.CharField(max_length=100, blank=True, null=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class SellerVerification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    business_license = models.FileField(
        upload_to="verification/business_license/", blank=True, null=True
    )
    id_document = models.FileField(
        upload_to="verification/id_document/", blank=True, null=True
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)


class ShoppingCart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    def add_product(self, product, quantity=1):
        item, created = CartItem.objects.get_or_create(cart=self, product=product)
        item.quantity += quantity
        item.save()

    def remove_product(self, product):
        CartItem.objects.filter(cart=self, product=product).delete()

    def get_items(self):
        return [
            {
                "product_id": item.product.id,
                "name": item.product.name,
                "quantity": item.quantity,
                "price": item.product.price,
            }
            for item in self.items.all()
        ]

    def clear(self):
        self.items.all().delete()


class OrderItem(models.Model):
    order = models.ForeignKey("Order", related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)


class CartItem(models.Model):
    cart = models.ForeignKey(
        ShoppingCart, related_name="items", on_delete=models.CASCADE
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)


class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("paid", "Paid"),
            ("shipped", "Shipped"),
            ("delivered", "Delivered"),
            ("cancelled", "Cancelled"),
        ],
        default="pending",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def get_items(self):
        return [
            {
                "product_id": item.product.id,
                "name": item.product.name,
                "quantity": item.quantity,
                "price": item.product.price,
            }
            for item in self.items.all()
        ]

    @classmethod
    def create_from_cart(cls, cart):
        order = cls.objects.create(user=cart.user)
        for item in cart.items.all():
            OrderItem.objects.create(
                order=order, product=item.product, quantity=item.quantity
            )
        return order


class ProductRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    rating = models.DecimalField(max_digits=3, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")


class SellerRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="seller_ratings",
        on_delete=models.CASCADE,
    )
    rating = models.DecimalField(max_digits=3, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "seller")


class Complaint(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    description = models.TextField()
    evidence = models.FileField(upload_to="complaints/evidence/", blank=True, null=True)
    target_type = models.CharField(
        max_length=20, choices=[("product", "Product"), ("seller", "Seller")]
    )
    target_id = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
