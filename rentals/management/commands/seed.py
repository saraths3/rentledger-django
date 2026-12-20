import shutil
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from rentals.models import Property, RentalRequest, User


class Command(BaseCommand):
    def handle(self, *args, **options):
        landlord, _ = User.objects.get_or_create(
            email="landlord@example.com",
            defaults={"role": User.Role.LANDLORD},
        )
        if not landlord.has_usable_password():
            landlord.set_password("demo12345")
            landlord.save(update_fields=["password"])

        tenant, _ = User.objects.get_or_create(
            email="tenant@example.com",
            defaults={"role": User.Role.TENANT},
        )
        if not tenant.has_usable_password():
            tenant.set_password("demo12345")
            tenant.save(update_fields=["password"])

        media_dir = Path(settings.MEDIA_ROOT) / "properties"
        media_dir.mkdir(parents=True, exist_ok=True)
        static_dir = Path(settings.BASE_DIR) / "static" / "images"

        listings = [
            (
                "Sunlit Corner Loft",
                "Kochi, Kerala",
                Decimal("22000.00"),
                1,
                1,
                780,
                "Bright corner home near Fort Kochi with warm wooden flooring, tall framed windows, airy living area, and morning coastal breeze.",
                "loft.jpg",
            ),
            (
                "Riverfront Studio",
                "Alappuzha, Kerala",
                Decimal("14500.00"),
                0,
                1,
                510,
                "Calm minimalist studio along the quiet backwaters with clean cabinetry, cross-ventilation, and shaded courtyard access.",
                "studio.jpg",
            ),
            (
                "Garden Two-Bedroom",
                "Munnar, Kerala",
                Decimal("19500.00"),
                2,
                2,
                1120,
                "Airy hillside two-bedroom opening onto a lush green veranda, cool stone floors, and dedicated covered parking.",
                "garden.jpg",
            ),
            (
                "Downtown Brick Flat",
                "Kozhikode, Kerala",
                Decimal("18000.00"),
                2,
                1,
                960,
                "Renovated flat in the heart of Kozhikode blending crisp whitewashed walls with a modern kitchen island and quick access to the beach road.",
                "brick.jpg",
            ),
            (
                "Parkview Apartment",
                "Thrissur, Kerala",
                Decimal("16500.00"),
                1,
                1,
                690,
                "Peaceful one-bedroom overlooking mature green canopy with built-in shelving, wide daylight windows, and a quiet study alcove.",
                "parkview.jpg",
            ),
            (
                "Harbor Light Suite",
                "Thiruvananthapuram, Kerala",
                Decimal("25000.00"),
                2,
                2,
                1180,
                "Refined upper-floor residence with warm walnut accents, wide coastal light, and generous storage close to Kowdiar and Technopark routes.",
                "harbor.jpg",
            ),
        ]

        created_props = []
        for (
            title,
            location,
            price,
            bedrooms,
            bathrooms,
            area_sqft,
            description,
            image,
        ) in listings:
            src = static_dir / image
            dst = media_dir / image
            if src.exists() and not dst.exists():
                shutil.copy2(src, dst)

            prop, _ = Property.objects.update_or_create(
                title=title,
                landlord=landlord,
                defaults={
                    "location": location,
                    "price": price,
                    "bedrooms": bedrooms,
                    "bathrooms": bathrooms,
                    "area_sqft": area_sqft,
                    "description": description,
                    "image": f"properties/{image}",
                },
            )
            created_props.append(prop)

        if created_props:
            RentalRequest.objects.get_or_create(
                tenant=tenant,
                property=created_props[0],
                defaults={"status": RentalRequest.Status.PENDING},
            )
            RentalRequest.objects.get_or_create(
                tenant=tenant,
                property=created_props[1],
                defaults={"status": RentalRequest.Status.ACCEPTED},
            )

        self.stdout.write("Seeded Kerala demo listings and accounts.")
