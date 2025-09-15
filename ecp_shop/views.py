from rest_framework.viewsets import ViewSet
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework import status
from ecp_shop.models import Product, Complaint, SellerRating, ProductRating, SellerVerification, ShoppingCart, Order
from ecp_auth.permissions import IsVendor, IsCustomer, IsAdmin

class ShopViewSet(ViewSet):

    permission_classes = [IsVendor | IsCustomer | IsAdmin]

    @action(detail=False, methods=["get"], url_path="products")
    def list_products(self, request):
        products = Product.objects.all()
        product_list = [
            {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "stock": product.stock,
            }
            for product in products
        ]
        return Response(product_list, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["post"],
        url_path="add-product",
        permission_classes=[IsVendor],
    )
    def add_product(self, request):
        data = request.data
        name = data.get("name")
        description = data.get("description")
        price = data.get("price")
        stock = data.get("stock")

        if not all([name, description, price, stock]):
            return Response(
                {"detail": "All fields are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        product = Product.objects.create(
            name=name,
            description=description,
            price=price,
            stock=stock,
        )
        return Response(
            {"message": "Product added successfully", "product_id": product.id},
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="filter",
        permission_classes=[IsCustomer],
    )
    def filter_products(self, request):
        data = request.data
        name = data.get("name")
        category = data.get("category")
        min_price = data.get("min_price")
        max_price = data.get("max_price")
        min_rating = data.get("min_rating")
        max_rating = data.get("max_rating")

        products = Product.objects.all()

        if name:
            products = products.filter(name__icontains=name)
        if category:
            products = products.filter(category__iexact=category)
        if min_price is not None:
            products = products.filter(price__gte=min_price)
        if max_price is not None:
            products = products.filter(price__lte=max_price)
        if min_rating is not None:
            products = products.filter(rating__gte=min_rating)
        if max_rating is not None:
            products = products.filter(rating__lte=max_rating)

        product_list = [
            {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "stock": product.stock,
                "category": getattr(product, "category", None),
                "rating": getattr(product, "rating", None),
            }
            for product in products
        ]
        return Response(product_list, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["post"],
        url_path="upload-verification",
        permission_classes=[IsVendor],
    )
    def upload_verification(self, request):
        user = request.user
        files = request.FILES
        business_license = files.get("business_license")
        id_document = files.get("id_document")

        if not business_license and not id_document:
            return Response(
                {"detail": "At least one document is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Save files to a SellerVerification model (to be created)

        verification = SellerVerification.objects.create(
            user=user,
            business_license=business_license,
            id_document=id_document,
            status="pending",
        )
        return Response(
            {"message": "Documents uploaded for admin approval."},
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="cart/add",
        permission_classes=[IsCustomer],
    )
    def add_to_cart(self, request):

        user = request.user
        product_id = request.data.get("product_id")
        quantity = int(request.data.get("quantity", 1))
        if not product_id:
            return Response(
                {"detail": "Product ID required."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND
            )
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        cart.add_product(product, quantity)
        return Response(
            {"message": "Product added to cart."}, status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="cart/remove",
        permission_classes=[IsCustomer],
    )
    def remove_from_cart(self, request):

        user = request.user
        product_id = request.data.get("product_id")
        if not product_id:
            return Response(
                {"detail": "Product ID required."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND
            )
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        cart.remove_product(product)
        return Response(
            {"message": "Product removed from cart."}, status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["get"],
        url_path="cart",
        permission_classes=[IsCustomer],
    )
    def view_cart(self, request):
        user = request.user
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        cart_items = cart.get_items()
        return Response(cart_items, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["post"],
        url_path="order/place",
        permission_classes=[IsCustomer],
    )
    def place_order(self, request):
        user = request.user
        cart, _ = ShoppingCart.objects.get_or_create(user=user)
        order = Order.objects.create_from_cart(cart)
        cart.clear()
        return Response(
            {"message": "Order placed successfully.", "order_id": order.id},
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=False,
        methods=["get"],
        url_path="orders",
        permission_classes=[IsCustomer],
    )
    def order_history(self, request):
        user = request.user
        orders = Order.objects.filter(user=user).order_by("-created_at")
        order_list = [
            {
                "order_id": order.id,
                "status": order.status,
                "created_at": order.created_at,
                "items": order.get_items(),
            }
            for order in orders
        ]
        return Response(order_list, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["get"],
        url_path="seller/reports",
        permission_classes=[IsVendor],
    )
    def seller_reports(self, request):
        user = request.user
        # Sales report: total orders, total revenue
        orders = Order.objects.filter(items__product__seller=user)
        total_orders = orders.count()
        total_revenue = sum(
            item.quantity * item.product.price
            for order in orders
            for item in order.items.all()
        )
        # Inventory report: products and stock
        products = Product.objects.filter(seller=user)
        inventory = [
            {"product_id": p.id, "name": p.name, "stock": p.stock} for p in products
        ]
        return Response(
            {
                "total_orders": total_orders,
                "total_revenue": total_revenue,
                "inventory": inventory,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["get"],
        url_path="admin/reports",
        permission_classes=[IsAdmin],
    )
    def admin_reports(self, request):
        # System-wide revenue
        orders = Order.objects.all()
        total_revenue = sum(
            item.quantity * item.product.price
            for order in orders
            for item in order.items.all()
        )
        # User activity: total users, active sellers, active customers
        from django.contrib.auth import get_user_model

        User = get_user_model()
        total_users = User.objects.count()
        # You may need to adjust these queries based on your user model
        active_sellers = User.objects.filter(groups__name="Vendor").count()
        active_customers = User.objects.filter(groups__name="Customer").count()
        return Response(
            {
                "total_revenue": total_revenue,
                "total_users": total_users,
                "active_sellers": active_sellers,
                "active_customers": active_customers,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="rate-product",
        permission_classes=[IsCustomer],
    )
    def rate_product(self, request):

        user = request.user
        product_id = request.data.get("product_id")
        rating = request.data.get("rating")
        if not product_id or rating is None:
            return Response(
                {"detail": "Product ID and rating required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response(
                {"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND
            )
        ProductRating.objects.update_or_create(
            user=user, product=product, defaults={"rating": rating}
        )
        return Response(
            {"message": "Product rated successfully."}, status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="rate-seller",
        permission_classes=[IsCustomer],
    )
    def rate_seller(self, request):

        user = request.user
        seller_id = request.data.get("seller_id")
        rating = request.data.get("rating")
        if not seller_id or rating is None:
            return Response(
                {"detail": "Seller ID and rating required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from django.contrib.auth import get_user_model

        User = get_user_model()
        try:
            seller = User.objects.get(id=seller_id)
        except User.DoesNotExist:
            return Response(
                {"detail": "Seller not found."}, status=status.HTTP_404_NOT_FOUND
            )
        SellerRating.objects.update_or_create(
            user=user, seller=seller, defaults={"rating": rating}
        )
        return Response(
            {"message": "Seller rated successfully."}, status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["post"],
        url_path="report-complaint",
        permission_classes=[IsCustomer],
    )
    def report_complaint(self, request):

        user = request.user
        description = request.data.get("description")
        evidence = request.FILES.get("evidence")
        target_type = request.data.get("target_type")  # 'product' or 'seller'
        target_id = request.data.get("target_id")
        if not description or not target_type or not target_id:
            return Response(
                {"detail": "Description, target_type, and target_id required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        Complaint.objects.create(
            user=user,
            description=description,
            evidence=evidence,
            target_type=target_type,
            target_id=target_id,
        )
        return Response(
            {"message": "Complaint submitted."}, status=status.HTTP_201_CREATED
        )
        