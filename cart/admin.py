


from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = (
        'product',
        'quantity',
        'price',
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer_name',
        'mobile',
        'total_price',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
    )

    search_fields = (
        'customer_name',
        'mobile',
        'email',
        'items__product__medicine_name',
    )

    readonly_fields = (
        'created_at',
    )

    ordering = ('-created_at',)

    inlines = [OrderItemInline]
