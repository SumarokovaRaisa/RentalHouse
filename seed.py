import os
from decimal import Decimal

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "DjangoProjectRentalHouse.settings")
django.setup()

from rentals.models import Listing, User

landlord, created = User.objects.get_or_create(
    email="landlord@example.com",
    defaults={
        "username": "landlord@example.com",
        "first_name": "Алексей",
        "role": User.Role.LANDLORD,
    },
)
if created:
    landlord.set_password("12345678")
    landlord.save()

sample_listings = [
    {
        "title": "Уютная 2-комнатная квартира в центре",
        "description": "Светлая квартира с новым ремонтом, Wi-Fi и балконом.",
        "city": "Ереван",
        "district": "Кентрон",
        "price": Decimal("65.00"),
        "rooms": Decimal("2.0"),
        "property_type": Listing.PropertyType.APARTMENT,
    },
    {
        "title": "Современная студия рядом с метро",
        "description": "Идеально для одного или пары. Есть вся техника.",
        "city": "Ереван",
        "district": "Арабкир",
        "price": Decimal("40.00"),
        "rooms": Decimal("1.0"),
        "property_type": Listing.PropertyType.STUDIO,
    },
    {
        "title": "Загородный дом с садом и мангалом",
        "description": "Тихое место для отдыха компанией или семьёй.",
        "city": "Дилижан",
        "district": "Центр",
        "price": Decimal("120.00"),
        "rooms": Decimal("4.0"),
        "property_type": Listing.PropertyType.HOUSE,
    },
    {
        "title": "Комната в тихой квартире",
        "description": "Отдельная комната с рабочим столом и быстрым интернетом.",
        "city": "Гюмри",
        "district": "Старый город",
        "price": Decimal("22.00"),
        "rooms": Decimal("1.0"),
        "property_type": Listing.PropertyType.ROOM,
    },
    {
        "title": "Просторная 3-комнатная с видом на город",
        "description": "Панорамные окна, парковка во дворе, рядом парк.",
        "city": "Ереван",
        "district": "Давташен",
        "price": Decimal("85.00"),
        "rooms": Decimal("3.0"),
        "property_type": Listing.PropertyType.APARTMENT,
    },
    {
        "title": "Дом у озера на выходные",
        "description": "Тёплый дом с террасой, 5 минут пешком до воды.",
        "city": "Севан",
        "district": "Побережье",
        "price": Decimal("110.00"),
        "rooms": Decimal("3.5"),
        "property_type": Listing.PropertyType.HOUSE,
    },
]

added = 0
for item in sample_listings:
    _, was_created = Listing.objects.get_or_create(
        landlord=landlord,
        title=item["title"],
        defaults=item,
    )
    if was_created:
        added += 1

print(f"Готово! Добавлено объявлений: {added}")