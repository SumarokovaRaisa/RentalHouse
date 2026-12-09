from datetime import date, timedelta
from django.db import transaction
from django.db.models import Q
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rentals.models import Booking, Listing, User, Review
from rentals.serializers import (
    BookingSerializer,
    ListingSerializer,
    LoginSerializer,
    RegisterSerializer,
    ReviewSerializer,
)
from django.http import HttpResponse


def home(request):
    return HttpResponse("<h1>Главная страница работает!</h1>")

CANCEL_DAYS_LIMIT = 2


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "role": user.role,
        })


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        return Response({"detail": "Выход выполнен."}, status=status.HTTP_200_OK)


class ListingViewSet(viewsets.ModelViewSet):
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.action in ["retrieve", "update", "partial_update", "destroy", "toggle_active"]:
            qs = Listing.objects.all()
        else:
            qs = Listing.objects.filter(is_active=True)

        q = self.request.query_params.get("q")
        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")
        location = self.request.query_params.get("location")
        min_rooms = self.request.query_params.get("min_rooms")
        max_rooms = self.request.query_params.get("max_rooms")
        property_type = self.request.query_params.get("property_type")
        sort = self.request.query_params.get("sort", "-created_at")

        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if min_price:
            qs = qs.filter(price__gte=min_price)
        if max_price:
            qs = qs.filter(price__lte=max_price)
        if location:
            qs = qs.filter(Q(city__icontains=location) | Q(district__icontains=location))
        if min_rooms:
            qs = qs.filter(rooms__gte=min_rooms)
        if max_rooms:
            qs = qs.filter(rooms__lte=max_rooms)
        if property_type:
            qs = qs.filter(property_type=property_type)

        allowed_sorts = {
            "price_asc": "price",
            "price_desc": "-price",
            "newest": "-created_at",
            "oldest": "created_at",
        }
        return qs.order_by(allowed_sorts.get(sort, "-created_at"))

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.LANDLORD:
            raise PermissionDenied("Создавать объявления может только арендодатель.")
        serializer.save(landlord=self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.landlord_id != self.request.user.id:
            raise PermissionDenied("Редактировать можно только своё объявление.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.landlord_id != self.request.user.id:
            raise PermissionDenied("Удалять можно только своё объявление.")
        instance.delete()

    @action(detail=True, methods=["patch"])
    def toggle_active(self, request, pk=None):
        listing = self.get_object()
        if listing.landlord_id != request.user.id:
            raise PermissionDenied("Менять статус можно только у своего объявления.")
        listing.is_active = not listing.is_active
        listing.save(update_fields=["is_active"])
        return Response(ListingSerializer(listing).data)


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        qs = Booking.objects.filter(Q(tenant=user) | Q(listing__landlord=user))
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs.order_by("-created_at")

    @action(detail=True, methods=["patch"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        if booking.tenant_id != request.user.id:
            raise PermissionDenied("Отменить можно только своё бронирование.")
        if date.today() > booking.check_in - timedelta(days=CANCEL_DAYS_LIMIT):
            raise ValidationError(f"Отмена возможна минимум за {CANCEL_DAYS_LIMIT} дня до заезда.")
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        return Response(BookingSerializer(booking).data)

    @action(detail=True, methods=["patch"], url_path="decide")
    def decide(self, request, pk=None):
        booking = self.get_object()
        if booking.listing.landlord_id != request.user.id:
            raise PermissionDenied("Подтверждать или отклонять может только арендодатель.")
        decision = request.data.get("status")
        if decision not in [Booking.Status.CONFIRMED, Booking.Status.REJECTED]:
            raise ValidationError("Допустимые статусы: confirmed или rejected.")

        with transaction.atomic():
            if decision == Booking.Status.CONFIRMED:
                Booking.objects.filter(
                    listing=booking.listing,
                    status=Booking.Status.PENDING,
                    check_in__lt=booking.check_out,
                    check_out__gt=booking.check_in,
                ).exclude(pk=booking.pk).update(status=Booking.Status.REJECTED)
            booking.status = decision
            booking.save(update_fields=["status"])
        return Response(BookingSerializer(booking).data)


class ListingReviewView(generics.ListCreateAPIView):
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def _get_listing(self):
        try:
            return Listing.objects.get(pk=self.kwargs["listing_id"])
        except Listing.DoesNotExist:
            raise ValidationError({"listing": "Объявление не найдено."})

    def get_queryset(self):
        return Review.objects.filter(listing_id=self.kwargs["listing_id"]).order_by("-created_at")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["listing"] = self._get_listing()
        return ctx
