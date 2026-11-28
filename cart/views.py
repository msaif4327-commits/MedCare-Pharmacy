
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from decimal import Decimal

from products.models import Product
from .models import Order, OrderItem


def cart_detail(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = Decimal('0.00')
    total_savings = Decimal('0.00')

    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id, is_active=True)
        quantity = int(quantity)

        original_item_total = product.price * quantity
        item_total = product.discounted_price * quantity
        discount_amount = original_item_total - item_total

        total_price += item_total
        total_savings += discount_amount

        cart_items.append({
            'product': product,
            'quantity': quantity,
            'item_total': item_total,
            'original_item_total': original_item_total,
            'discount_amount': discount_amount,
        })

    return render(request, 'cart/cart.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_savings': total_savings,
    })


def add_to_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)
        cart = request.session.get('cart', {})

        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
        except (ValueError, TypeError):
            messages.error(request, 'Invalid quantity.')
            return redirect('product_detail', product_id=product_id)

        current_quantity = int(cart.get(str(product.id), 0))

        if current_quantity + quantity <= product.stock_quantity:
            cart[str(product.id)] = current_quantity + quantity
            request.session['cart'] = cart
            request.session.modified = True
            messages.success(request, 'Medicine added to cart!')
        else:
            messages.error(request, 'Not enough stock available.')

        return redirect('cart')

    return redirect('product_detail', product_id=product_id)


def update_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)
        cart = request.session.get('cart', {})

        if str(product_id) in cart:
            try:
                quantity = int(request.POST.get('quantity', 1))
            except (ValueError, TypeError):
                messages.error(request, 'Invalid quantity.')
                return redirect('cart')

            if 1 <= quantity <= product.stock_quantity:
                cart[str(product_id)] = quantity
                request.session['cart'] = cart
                request.session.modified = True
            else:
                messages.error(request, 'Not enough stock available.')

    return redirect('cart')


def remove_from_cart(request, product_id):
    if request.method == 'POST':
        cart = request.session.get('cart', {})
        cart.pop(str(product_id), None)
        request.session['cart'] = cart
        request.session.modified = True

    return redirect('cart')


def buy_now(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)

        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
        except (ValueError, TypeError):
            messages.error(request, 'Invalid quantity.')
            return redirect('product_detail', product_id=product_id)

        if quantity > product.stock_quantity:
            messages.error(request, 'Not enough stock available.')
            return redirect('product_detail', product_id=product_id)

        request.session['buy_now_product_id'] = product.id
        request.session['buy_now_quantity'] = quantity
        request.session['checkout_mode'] = 'buy_now'

        return redirect('checkout')

    return redirect('product_detail', product_id=product_id)


def checkout(request):
    if request.GET.get('cart') == '1':
        request.session.pop('buy_now_product_id', None)
        request.session.pop('buy_now_quantity', None)
        request.session['checkout_mode'] = 'cart'

    checkout_mode = request.session.get('checkout_mode', 'cart')

    checkout_items = []
    total_price = Decimal('0.00')
    total_savings = Decimal('0.00')
    requires_prescription = False

    if checkout_mode == 'buy_now':
        buy_now_id = request.session.get('buy_now_product_id')
        buy_now_quantity = request.session.get('buy_now_quantity')

        if not buy_now_id or not buy_now_quantity:
            messages.error(request, 'Please select a medicine first.')
            return redirect('cart')

        product = get_object_or_404(Product, id=buy_now_id, is_active=True)
        buy_now_quantity = int(buy_now_quantity)

        if buy_now_quantity < 1 or buy_now_quantity > product.stock_quantity:
            messages.error(request, 'Not enough stock available.')
            return redirect('product_detail', product_id=product.id)

        original_item_total = product.price * buy_now_quantity
        item_total = product.discounted_price * buy_now_quantity

        checkout_items.append({
            'product': product,
            'quantity': buy_now_quantity,
            'item_total': item_total,
            'original_item_total': original_item_total,
            'discount_amount': original_item_total - item_total,
        })

    else:
        cart = request.session.get('cart', {})

        if not cart:
            messages.error(request, 'Your cart is empty.')
            return redirect('cart')

        for product_id, quantity in cart.items():
            product = get_object_or_404(Product, id=product_id, is_active=True)
            quantity = int(quantity)

            if quantity < 1 or quantity > product.stock_quantity:
                messages.error(
                    request,
                    f'Not enough stock for {product.medicine_name}.'
                )
                return redirect('cart')

            original_item_total = product.price * quantity
            item_total = product.discounted_price * quantity

            checkout_items.append({
                'product': product,
                'quantity': quantity,
                'item_total': item_total,
                'original_item_total': original_item_total,
                'discount_amount': original_item_total - item_total,
            })

    for item in checkout_items:
        total_price += item['item_total']
        total_savings += item['discount_amount']

        if item['product'].requires_prescription:
            requires_prescription = True

    return render(request, 'cart/checkout.html', {
        'checkout_items': checkout_items,
        'total_price': total_price,
        'total_savings': total_savings,
        'requires_prescription': requires_prescription,
    })


def place_order(request):
    if request.method != 'POST':
        return redirect('cart')

    customer_name = request.POST.get('customer_name', '').strip()
    mobile = request.POST.get('mobile', '').strip()
    email = request.POST.get('email', '').strip()
    address = request.POST.get('address', '').strip()
    prescription = request.FILES.get('prescription')

    payment_method = request.POST.get('payment_method', '').strip()
    payment_reference = request.POST.get('payment_reference', '').strip()

    if not all([customer_name, mobile, email, address]):
        messages.error(request, 'Please fill all customer details.')
        return redirect('checkout')

    if len(mobile) != 10 or not mobile.isdigit():
        messages.error(request, 'Please enter a valid 10-digit mobile number.')
        return redirect('checkout')

    allowed_methods = [
        'UPI', 'DEBIT_CARD', 'CREDIT_CARD', 'NET_BANKING', 'COD'
    ]

    if payment_method not in allowed_methods:
        messages.error(request, 'Please select a valid payment method.')
        return redirect('checkout')

    if payment_method == 'UPI':
        if not payment_reference or len(payment_reference) > 100:
            messages.error(request, 'Please enter a demo UPI ID.')
            return redirect('checkout')

    elif payment_method in ['DEBIT_CARD', 'CREDIT_CARD']:
        if len(payment_reference) != 4 or not payment_reference.isdigit():
            messages.error(request, 'Please enter only 4 demo digits for the card.')
            return redirect('checkout')

    elif payment_method == 'NET_BANKING':
        if not payment_reference:
            messages.error(request, 'Please enter a demo bank name.')
            return redirect('checkout')

    elif payment_method == 'COD':
        payment_reference = ''

    payment_status = (
        'COD_PENDING' if payment_method == 'COD' else 'DEMO_PENDING'
    )

    checkout_mode = request.session.get('checkout_mode', 'cart')

    try:
        with transaction.atomic():
            if checkout_mode == 'buy_now':
                buy_now_id = request.session.get('buy_now_product_id')
                buy_now_quantity = request.session.get('buy_now_quantity')

                if not buy_now_id or not buy_now_quantity:
                    messages.error(request, 'Please select a medicine first.')
                    return redirect('cart')

                requested_items = [(buy_now_id, buy_now_quantity)]
            else:
                cart = request.session.get('cart', {})
                requested_items = list(cart.items())

            if not requested_items:
                messages.error(request, 'Your cart is empty.')
                return redirect('cart')

            products_and_quantities = []
            total_price = Decimal('0.00')
            requires_prescription = False

            for product_id, quantity in requested_items:
                product = Product.objects.get(id=product_id, is_active=True)
                quantity = int(quantity)

                if quantity < 1 or quantity > product.stock_quantity:
                    messages.error(
                        request,
                        f'Not enough stock for {product.medicine_name}.'
                    )
                    return redirect('cart')

                total_price += product.discounted_price * quantity

                if product.requires_prescription:
                    requires_prescription = True

                products_and_quantities.append((product, quantity))

            if requires_prescription and not prescription:
                messages.error(
                    request,
                    'Please upload a prescription for prescription medicines.'
                )
                return redirect('checkout')

            order = Order.objects.create(
                customer_name=customer_name,
                mobile=mobile,
                email=email,
                address=address,
                total_price=total_price,
                prescription=prescription,
                payment_method=payment_method,
                payment_status=payment_status,
                payment_reference=payment_reference,
                status='Pending'
            )

            for product, quantity in products_and_quantities:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.discounted_price
                )

                product.stock_quantity -= quantity
                product.save(update_fields=['stock_quantity'])

        if checkout_mode == 'buy_now':
            request.session.pop('buy_now_product_id', None)
            request.session.pop('buy_now_quantity', None)
        else:
            request.session.pop('cart', None)

        request.session.pop('checkout_mode', None)

        # Save order ID for success page
        request.session['last_order_id'] = order.id

        return redirect('order_success')

    except (Product.DoesNotExist, ValueError, TypeError):
        messages.error(request, 'One or more medicines are unavailable.')
        return redirect('cart')


def order_success(request):
    order_id = request.session.get('last_order_id')

    if not order_id:
        messages.error(request, 'No recent order found.')
        return redirect('cart')

    order = get_object_or_404(Order, id=order_id)

    return render(request, 'cart/order_success.html', {
        'order': order
    })
