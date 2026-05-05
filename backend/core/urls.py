from rest_framework.routers import DefaultRouter

from .views import (
    CategoryViewSet,
    OrderItemViewSet,
    OrderViewSet,
    ProductViewSet,
    ProductImageViewSet,
    ReviewViewSet,
    UserProfileViewSet,
)

router = DefaultRouter()
router.register(r"categories", CategoryViewSet, basename="category")
router.register(r"products", ProductViewSet, basename="product")
router.register(r"reviews", ReviewViewSet, basename="review")
router.register(r"orders", OrderViewSet, basename="order")
router.register(r"order-items", OrderItemViewSet, basename="order-item")
router.register(r"user-profiles", UserProfileViewSet, basename="user-profile")
router.register(r"product-images", ProductImageViewSet, basename="product-image")

urlpatterns = router.urls
