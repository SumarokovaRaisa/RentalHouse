from datetime import date, timedelta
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
