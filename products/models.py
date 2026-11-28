


from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class Product(models.Model):

    medicine_name = models.CharField(max_length=200)

    generic_name = models.CharField(max_length=200, blank=True)

    brand_name = models.CharField(max_length=100, blank=True)

    category = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    image = models.ImageField(
        upload_to='medicines/',
        blank=True,
        null=True
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    discount_percentage = models.PositiveIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    stock_quantity = models.PositiveIntegerField(default=0)

    expiry_date = models.DateField(null=True, blank=True)

    requires_prescription = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    @property
    def discounted_price(self):
        discount = self.price * self.discount_percentage / 100
        return self.price - discount

    def __str__(self):
        return self.medicine_name
