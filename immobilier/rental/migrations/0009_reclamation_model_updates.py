from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):

    dependencies = [
        ('rental', '0008_rename_date_reponse_reclamation_date_resolution_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='reclamation',
            name='reponse_admin',
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='reclamation',
            name='annonce',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='rental.annonce'),
        ),
    ]
