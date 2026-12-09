from datetime import date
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
