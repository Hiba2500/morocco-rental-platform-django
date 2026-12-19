# -*- coding: utf-8 -*-
from django.db import migrations

class Migration(migrations.Migration):

    # NOTE : on pointe sur la migration 0013 pour s’assurer qu’elle
    #        ne s’exécute qu’après celle-ci
    dependencies = [
        ('rental', '0013_remove_annonce_secteur_annonce_autres_images_and_more'),
    ]

    operations = [
        # plus aucune opération : migration « vide »
    ]
