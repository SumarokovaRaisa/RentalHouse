from django.urls import include, path
from rest_framework.routers import DefaultRouter

from rentals.views import (
    BookingViewSet,
    ListingReviewView,
    ListingViewSet,
    LoginView,
    LogoutView,
    RegisterView,
)

router = DefaultRouter()
router.register(r"listings", ListingViewSet, basename="listing")
router.register(r"bookings", BookingViewSet, basename="booking")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("", include(router.urls)),
    path("listings/<int:listing_id>/reviews/", ListingReviewView.as_view(), name="listing-reviews"),
]