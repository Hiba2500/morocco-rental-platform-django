#!/usr/bin/env python
# rental/management/commands/import_avito.py

import os
import pandas as pd
from decimal import Decimal, InvalidOperation
from django.core.management.base import BaseCommand, CommandError
from django.utils.dateparse import parse_date
from django.db import DataError
from rental.models import Annonce
from django.contrib.auth.models import User


class Command(BaseCommand):
    """
    Commande Django pour importer des annonces depuis un fichier Excel (.xls/.xlsx) ou délimité (CSV/TSV).
    Usage:
        python manage.py import_avito <chemin_vers_fichier>
    """
    help = (
        'Importe les annonces depuis un fichier Excel ou un fichier délimité (CSV/TSV).\n'
        'Usage : python manage.py import_avito <chemin_du_fichier>'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'file_path',
            type=str,
            help='Chemin absolu vers le fichier (.xls/.xlsx/.csv/.tsv)'
        )

    def to_decimal(self, value, default=Decimal('0')):
        """
        Convertit une valeur en Decimal, retourne default si échec ou NaN.
        """
        if pd.isna(value):
            return default
        try:
            s = str(value).strip().replace(',', '.')
            if not s or s.lower() == 'nan':
                return default
            return Decimal(s)
        except (InvalidOperation, ValueError, TypeError):
            return default

    def to_int(self, value, default=0):
        """
        Convertit une valeur en int, retourne default si échec ou NaN.
        """
        if pd.isna(value):
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    def handle(self, *args, **options):
        file_path = options['file_path']
        if not os.path.isfile(file_path):
            raise CommandError(f"Le fichier '{file_path}' n'existe pas.")

        ext = os.path.splitext(file_path)[1].lower()
        df = None

        # Tentative lecture Excel
        if ext in ['.xls', '.xlsx']:
            try:
                engine = 'xlrd' if ext == '.xls' else 'openpyxl'
                df = pd.read_excel(file_path, engine=engine)
            except Exception:
                df = None

        # Lecture CSV/TSV si Excel non lu
        if df is None:
            try:
                df = pd.read_csv(file_path, sep=None, engine='python', encoding='utf-8-sig')
            except Exception as e:
                raise CommandError(f"Impossible de lire '{file_path}': {e}")

        if df.empty:
            raise CommandError("Le fichier est vide ou mal formaté.")

        max_surface = Decimal('9999.99')  # max_digits=6, decimal_places=2
        imported = 0

        for idx, row in df.iterrows():
            # Création/utilisation de l'utilisateur
            uname = row.get('Nom Propriétaire') or 'scraper'
            user, _ = User.objects.get_or_create(username=uname)

            # Surface clampée
            surf = self.to_decimal(row.get('Surface'))
            if surf > max_surface:
                self.stdout.write(self.style.WARNING(
                    f"Ligne {idx+1}: surface {surf} hors limites, remise à 0"
                ))
                surf = Decimal('0')

            # Images
            main_img = row.get('Image principale') or ''
            others_raw = row.get('Autres images') or ''
            others = [u.strip() for u in str(others_raw).split('|') if u.strip()]

            defaults = {
                'description':      row.get('Description') or '',
                'prix':             self.to_decimal(row.get('Prix')),
                'surface':          surf,
                'ville':            row.get('Ville') or '',
                'etage':            self.to_int(row.get('Étage')),
                'date_publication': parse_date(str(row.get('Date publication'))),
                'url_annonce':      row.get('URL annonce'),
                'type_bien':        row.get('Type de bien'),
                'chambres':         self.to_int(row.get('Chambre')),
                'salles_bain':      self.to_int(row.get('Salle de bain')),
                'salons':           self.to_int(row.get('Salons')),
                'ascenseur':        bool(row.get('Ascenseur')),
                'balcon':           bool(row.get('Balcon')),
                'chauffage':        bool(row.get('Chauffage')),
                'climatisation':    bool(row.get('Climatisation')),
                'cuisine_equipee':  bool(row.get('Cuisine équipée')),
                'meuble':           bool(row.get('Meublé')),
                'parking':          bool(row.get('Parking')),
                'securite':         bool(row.get('Sécurité')),
                'terrasse':         bool(row.get('Terrasse')),
                'piscine':          bool(row.get('Piscine')),
                'nom_proprietaire': row.get('Nom Propriétaire'),
                'lien_boutique':    row.get('Lien Boutique'),
                'profil':           row.get('Profil'),
                'contact':          row.get('Contact'),
                'image_principale': main_img,
                'autres_images':    others,
                'nombre_images':    self.to_int(row.get('Nombre des images')),
                'proprietaire':     user,
            }
            try:
                Annonce.objects.update_or_create(
                    titre=row.get('Titre'), defaults=defaults
                )
                imported += 1
            except DataError as e:
                self.stdout.write(self.style.ERROR(
                    f"Ligne {idx+1} erreur BD: {e}, ignorée."
                ))

        self.stdout.write(self.style.SUCCESS(
            f"Import terminé : {imported} annonces importées."
        ))
