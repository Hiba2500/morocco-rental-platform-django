from django.core.management.base import BaseCommand
import os
print("🔥 Path du script:", os.path.abspath(__file__))

from rental.models import Annonce
import requests
import time

class Command(BaseCommand):
    help = 'Géocode les adresses des propriétés au Maroc'

    def handle(self, *args, **options):
       

        properties = Annonce.objects.filter(latitude__isnull=True)
        self.stdout.write(f"Géocodage de {properties.count()} propriétés au Maroc...")

        for prop in properties:
            # Construire l'adresse complète avec le Maroc
            print("🔥 geocode_properties.py: correct version running")

            adress = f"{prop.adresse}, {prop.ville}, Maroc"

            # Appel à l'API de géocodage avec restriction au Maroc
            response = requests.get(
                'https://nominatim.openstreetmap.org/search',
                params={
                    'q': adress,
                    'format': 'json',
                    'limit': 1,
                    'countrycodes': 'ma'  # Code pays ISO pour le Maroc
                },
                headers={'User-Agent': 'rental/1.0'}
            )

            if response.status_code == 200 and response.json():
                data = response.json()[0]
                prop.latitude = float(data['lat'])
                prop.longitude = float(data['lon'])
                prop.save()
                self.stdout.write(f"Propriété {prop.id} géocodée: {prop.latitude}, {prop.longitude}")
            else:
                self.stdout.write(self.style.WARNING(f"Impossible de géocoder la propriété {prop.id}"))

            # Respecter les limites de l'API
            time.sleep(1)

        self.stdout.write(self.style.SUCCESS("Géocodage terminé!"))
