from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Category, Order, OrderItem, Product, ProductImage, Review, UserProfile
from .serializers import (
    CategorySerializer,
    CategoryTreeSerializer,
    OrderItemSerializer,
    OrderSerializer,
    ProductSerializer,
    ProductImageSerializer,
    ReviewSerializer,
    UserProfileSerializer,
)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.select_related("parent").prefetch_related("sub_categories")
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["name", "slug"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    @action(detail=False, methods=["get"], url_path="tree")
    def tree(self, request):
        roots = (
            self.get_queryset()
            .filter(parent__isnull=True)
            .order_by("name")
        )
        serializer = CategoryTreeSerializer(roots, many=True)
        return Response(serializer.data)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related("category").all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["category", "status"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = ["price", "stock", "created_at"]
    ordering = ["-created_at"]


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.select_related("product", "user").all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["product", "user", "rating"]
    search_fields = ["comment", "product__name", "user__username"]
    ordering_fields = ["rating", "created_at"]
    ordering = ["-created_at"]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.select_related("user").prefetch_related("items").all()
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status"]
    ordering_fields = ["created_at", "total_amount"]
    ordering = ["-created_at"]

    def get_queryset(self):
        base_qs = super().get_queryset()
        if self.request.user.is_staff:
            return base_qs
        return base_qs.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.select_related("order", "product").all()
    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["order", "product"]
    ordering_fields = ["id"]
    ordering = ["-id"]

    def get_queryset(self):
        base_qs = super().get_queryset()
        if self.request.user.is_staff:
            return base_qs
        return base_qs.filter(order__user=self.request.user)


class UserProfileViewSet(viewsets.ModelViewSet):
    queryset = UserProfile.objects.select_related("user").all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["user"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        base_qs = super().get_queryset()
        if self.request.user.is_staff:
            return base_qs
        return base_qs.filter(user=self.request.user)


class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.select_related("product").all()
    serializer_class = ProductImageSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ["product", "is_primary"]
    ordering_fields = ["created_at", "is_primary"]
    ordering = ["-is_primary", "-created_at"]
