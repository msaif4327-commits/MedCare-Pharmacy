



from django.shortcuts import render
from products.models import Product
from rapidfuzz import fuzz


def home(request):

    all_products = list(
        Product.objects.filter(is_active=True)
    )

    search_query = request.GET.get('search', '').strip()
    selected_category = request.GET.get('category', '').strip().lower()

    products = all_products

    # Category filtering
    category_mapping = {
        'tablets': 'tablet',
        'fever': 'fever',
        'vitamins': 'vitamin',
        'healthcare': 'health',
    }

    if selected_category in category_mapping:

        category_keyword = category_mapping[selected_category]

        products = [
            product for product in products
            if category_keyword in str(product.category or '').lower()
        ]

    # Search filtering
    if search_query:

        matched_products = []

        for product in products:

            names = [
                product.medicine_name or '',
                product.brand_name or '',
                product.generic_name or ''
            ]

            best_score = max(
                [fuzz.WRatio(search_query, name) for name in names]
            )

            if best_score >= 65:
                matched_products.append((best_score, product))

        matched_products.sort(
            key=lambda item: item[0],
            reverse=True
        )

        products = [
            item[1] for item in matched_products
        ]

    category_names = {
        'tablets': 'Tablets',
        'fever': 'Fever Care',
        'vitamins': 'Vitamins',
        'healthcare': 'Healthcare',
    }

    context = {
        'products': products,
        'search_query': search_query,
        'selected_category': selected_category,
        'category_name': category_names.get(selected_category, ''),
    }

    return render(request, 'store/home.html', context)
