

from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'medicine_name',
        'brand_name',
        'category',
        'price',
        'discount_percentage',
        'show_discounted_price',
        'stock_quantity',
        'expiry_date',
        'requires_prescription',
        'is_active',
    )

    search_fields = (
        'medicine_name',
        'brand_name',
        'generic_name',
    )

    list_filter = (
        'category',
        'discount_percentage',
        'requires_prescription',
        'is_active',
    )

    @admin.display(description='Discounted Price')
    def show_discounted_price(self, obj):
        return f'₹{obj.discounted_price:.2f}'
