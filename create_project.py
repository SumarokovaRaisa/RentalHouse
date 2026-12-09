from pathlib import Path
import zipfile

# Скрипт создаёт проект в текущей папке (где лежит сам create_project.py)
BASE_DIR = Path(__file__).resolve().parent
PACKAGE_NAME = "DjangoProjectRentalHouse"

FILES = {
    "requirements.txt": """Django==5.1.3
djangorestframework==3.15.2
djangorestframework-simplejwt==5.3.1
""",
    "manage.py": f"""#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "{PACKAGE_NAME}.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
""",
    f"{PACKAGE_NAME}/__init__.py": "",
    f"{PACKAGE_NAME}/settings.py": """from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "dev-secret-key-change-in-prod"
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rentals",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "DjangoProjectRentalHouse.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "DjangoProjectRentalHouse.wsgi.application"

# Для быстрой проверки без сервера MySQL используется SQLite.
# Когда подключите MySQL, замените этот блок на настройки MySQL.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_USER_MODEL = "rentals.User"

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Berlin"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=12),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}
""",
    f"{PACKAGE_NAME}/urls.py": """from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("rentals.urls")),
]
""",
    f"{PACKAGE_NAME}/wsgi.py": """import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "DjangoProjectRentalHouse.settings")
application = get_wsgi_application()
""",
    "rentals/__init__.py": "",
    "rentals/models.py": """from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        TENANT = "tenant", "Арендатор"
        LANDLORD = "landlord", "Арендодатель"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.TENANT)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name"]

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.email
        super().save(*args, **kwargs)


class Listing(models.Model):
    class PropertyType(models.TextChoices):
        APARTMENT = "apartment", "Квартира"
        HOUSE = "house", "Дом"
        STUDIO = "studio", "Студия"
        ROOM = "room", "Комната"

    landlord = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="listings",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    city = models.CharField(max_length=100)
    district = models.CharField(max_length=100, blank=True)
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    rooms = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        validators=[MinValueValidator(Decimal("0.5"))],
    )
    property_type = models.CharField(
        max_length=20,
        choices=PropertyType.choices,
        default=PropertyType.APARTMENT,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает подтверждения"
        CONFIRMED = "confirmed", "Подтверждено"
        REJECTED = "rejected", "Отклонено"
        CANCELLED = "cancelled", "Отменено"
        COMPLETED = "completed", "Завершено"

    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="bookings")
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    check_in = models.DateField()
    check_out = models.DateField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)


class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review")
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="reviews")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
""",
    "rentals/serializers.py": """from datetime import date
from decimal import Decimal
from django.contrib.auth import authenticate
from django.db.models import Avg, Count
from rest_framework import serializers
from rentals.models import Booking, Listing, Review, User


class RegisterSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="first_name", max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)
    role = serializers.ChoiceField(choices=User.Role.choices, default=User.Role.TENANT)

    class Meta:
        model = User
        fields = ["id", "name", "email", "password", "role"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        email = validated_data["email"].lower()
        return User.objects.create_user(
            username=email,
            email=email,
            first_name=validated_data["first_name"],
            password=validated_data["password"],
            role=validated_data.get("role", User.Role.TENANT),
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get("request"),
            username=attrs["email"].lower(),
            password=attrs["password"],
        )
        if not user:
            raise serializers.ValidationError("Неверный email или пароль.")
        attrs["user"] = user
        return attrs


class ListingSerializer(serializers.ModelSerializer):
    landlord_id = serializers.IntegerField(source="landlord.id", read_only=True)
    average_rating = serializers.SerializerMethodField()
    reviews_count = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = [
            "id",
            "landlord_id",
            "title",
            "description",
            "city",
            "district",
            "price",
            "rooms",
            "property_type",
            "is_active",
            "average_rating",
            "reviews_count",
            "created_at",
        ]
        read_only_fields = ["id", "landlord_id", "created_at"]

    def get_average_rating(self, obj):
        avg = obj.reviews.aggregate(avg=Avg("rating"))["avg"]
        return round(float(avg), 2) if avg is not None else None

    def get_reviews_count(self, obj):
        return obj.reviews.aggregate(cnt=Count("id"))["cnt"]


class BookingSerializer(serializers.ModelSerializer):
    tenant_id = serializers.IntegerField(source="tenant.id", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "listing",
            "tenant_id",
            "check_in",
            "check_out",
            "total_price",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "tenant_id", "total_price", "status", "created_at"]

    def validate(self, attrs):
        check_in = attrs["check_in"]
        check_out = attrs["check_out"]
        listing = attrs["listing"]

        if check_in >= check_out:
            raise serializers.ValidationError("Дата выезда должна быть позже даты заезда.")
        if check_in < date.today():
            raise serializers.ValidationError("Нельзя забронировать прошедшие даты.")
        if not listing.is_active:
            raise serializers.ValidationError("Объявление неактивно.")

        overlap = Booking.objects.filter(
            listing=listing,
            status=Booking.Status.CONFIRMED,
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).exists()
        if overlap:
            raise serializers.ValidationError("Выбранные даты уже заняты.")
        return attrs

    def create(self, validated_data):
        listing = validated_data["listing"]
        nights = (validated_data["check_out"] - validated_data["check_in"]).days
        validated_data["tenant"] = self.context["request"].user
        validated_data["total_price"] = Decimal(nights) * listing.price
        return super().create(validated_data)


class ReviewSerializer(serializers.ModelSerializer):
    author_id = serializers.IntegerField(source="author.id", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "booking", "listing", "author_id", "rating", "comment", "created_at"]
        read_only_fields = ["id", "listing", "author_id", "created_at"]

    def validate(self, attrs):
        booking = attrs["booking"]
        listing = self.context["listing"]
        user = self.context["request"].user

        if booking.listing_id != listing.id:
            raise serializers.ValidationError("Бронирование не относится к этому объявлению.")
        if booking.tenant_id != user.id:
            raise serializers.ValidationError("Отзыв может оставить только арендатор этого бронирования.")
        if hasattr(booking, "review"):
            raise serializers.ValidationError("Отзыв для этого бронирования уже оставлен.")

        allowed = (
            booking.status == Booking.Status.COMPLETED
            or (booking.status == Booking.Status.CONFIRMED and date.today() >= booking.check_out)
        )
        if not allowed:
            raise serializers.ValidationError("Отзыв доступен только после завершения аренды.")
        return attrs

    def create(self, validated_data):
        booking = validated_data["booking"]
        if booking.status == Booking.Status.CONFIRMED and date.today() >= booking.check_out:
            booking.status = Booking.Status.COMPLETED
            booking.save(update_fields=["status"])
        validated_data["listing"] = self.context["listing"]
        validated_data["author"] = self.context["request"].user
        return super().create(validated_data)
""",
    "rentals/views.py": """from datetime import date, timedelta
from django.db import transaction
from django.db.models import Q
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rentals.models import Booking, Listing, User
from rentals.serializers import (
    BookingSerializer,
    ListingSerializer,
    LoginSerializer,
    RegisterSerializer,
    ReviewSerializer,
)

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
""",
    "rentals/urls.py": """from django.urls import include, path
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
""",
    "rentals/tests.py": """from datetime import date, timedelta
from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rentals.models import Booking, Listing, User


class DjangoProjectRentalHouseTests(APITestCase):
    def setUp(self):
        self.landlord = User.objects.create_user(
            username="landlord@test.de",
            email="landlord@test.de",
            first_name="Max",
            password="Password123!",
            role=User.Role.LANDLORD,
        )
        self.tenant = User.objects.create_user(
            username="tenant@test.de",
            email="tenant@test.de",
            first_name="Lena",
            password="Password123!",
            role=User.Role.TENANT,
        )
        self.listing = Listing.objects.create(
            landlord=self.landlord,
            title="Wohnung Berlin Mitte",
            description="Zentral gelegen",
            city="Berlin",
            district="Mitte",
            price=Decimal("100.00"),
            rooms=Decimal("2.0"),
            property_type=Listing.PropertyType.APARTMENT,
            is_active=True,
        )

    def auth(self, user):
        res = self.client.post(
            reverse("login"),
            {"email": user.email, "password": "Password123!"},
            format="json",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")

    def test_permissions_and_crud(self):
        self.auth(self.tenant)
        forbidden = self.client.post(
            reverse("listing-list"),
            {"title": "Haus", "city": "Hamburg", "price": "120.00", "rooms": "3.0", "property_type": "house"},
            format="json",
        )
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.auth(self.landlord)
        created = self.client.post(
            reverse("listing-list"),
            {"title": "Haus Hamburg", "city": "Hamburg", "price": "120.00", "rooms": "3.0", "property_type": "house"},
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)

        toggle = self.client.patch(reverse("listing-toggle-active", kwargs={"pk": self.listing.id}))
        self.assertEqual(toggle.status_code, status.HTTP_200_OK)
        self.assertFalse(toggle.data["is_active"])

    def test_search_booking_cancel_and_review(self):
        search = self.client.get(reverse("listing-list"), {"q": "Berlin", "location": "Mitte", "sort": "price_asc"})
        self.assertEqual(len(search.data), 1)

        self.auth(self.tenant)
        b_res = self.client.post(
            reverse("booking-list"),
            {
                "listing": self.listing.id,
                "check_in": (date.today() + timedelta(days=5)).isoformat(),
                "check_out": (date.today() + timedelta(days=8)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(b_res.status_code, status.HTTP_201_CREATED)
        booking_id = b_res.data["id"]

        self.auth(self.landlord)
        d_res = self.client.patch(
            reverse("booking-decide", kwargs={"pk": booking_id}),
            {"status": "confirmed"},
            format="json",
        )
        self.assertEqual(d_res.status_code, status.HTTP_200_OK)

        booking = Booking.objects.get(pk=booking_id)
        booking.status = Booking.Status.COMPLETED
        booking.save()

        self.auth(self.tenant)
        r_res = self.client.post(
            reverse("listing-reviews", kwargs={"listing_id": self.listing.id}),
            {"booking": booking_id, "rating": 5, "comment": "Super"},
            format="json",
        )
        self.assertEqual(r_res.status_code, status.HTTP_201_CREATED)
""",
}

for rel_path, content in FILES.items():
    target = BASE_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

zip_path = BASE_DIR / "DjangoProjectRentalHouse.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for rel_path in FILES:
        full_path = BASE_DIR / rel_path
        zf.write(full_path, arcname=rel_path)

print("Готово! Структура созданного проекта:")
for rel_path in FILES:
    print(" -", rel_path)
print(f"\nАрхив сохранён: {zip_path}")