from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Annonce(models.Model):
    TYPE_BIEN_CHOICES = [
    ('APPARTEMENT', 'Appartement'),
    ('MAISON', 'Maison'),
    ('STUDIO', 'Studio'),
    ('VILLA', 'Villa'),
    ('DUPLEX', 'Duplex'),
    ('LOFT', 'Loft'),
    ('PENTHOUSE', 'Penthouse'),
    ('FERME', 'Ferme'),
    ('RIAD', 'Riad'),
    ('LOCAL_COMMERCIAL', 'Local Commercial'),
    ('TERRAIN', 'Terrain'),
        # Add more types as needed
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    prix = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])

    # Informations générales
    surface = models.DecimalField(max_digits=6, decimal_places=2)
    ville = models.CharField(max_length=100)
    adresse = models.CharField(max_length=255, blank=True, null=True)
    etage = models.IntegerField(blank=True, null=True)
    is_available = models.BooleanField(default=True)
    date_creation = models.DateTimeField(default=timezone.now)
    proprietaire = models.ForeignKey(User, on_delete=models.CASCADE)

    # Coordonnées géographiques pour la carte
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    # Données scrappées
    date_publication = models.DateField(blank=True, null=True)
    url_annonce = models.URLField(blank=True, null=True)
    type_bien = models.CharField(max_length=50, choices=TYPE_BIEN_CHOICES, blank=True, null=True)
    chambres = models.PositiveIntegerField(default=0)
    salles_bain = models.PositiveIntegerField(default=0)
    salons = models.PositiveIntegerField(default=0)

    # Équipements et options
    ascenseur = models.BooleanField(default=False)
    balcon = models.BooleanField(default=False)
    chauffage = models.BooleanField(default=False)
    climatisation = models.BooleanField(default=False)
    cuisine_equipee = models.BooleanField(default=False)
    meuble = models.BooleanField(default=False)
    parking = models.BooleanField(default=False)
    securite = models.BooleanField(default=False)
    terrasse = models.BooleanField(default=False)
    piscine = models.BooleanField(default=False)

    # Images
    image = models.ImageField(upload_to='annonces/', blank=True, null=True)
    image_principale = models.URLField(blank=True, null=True)
    autres_images = models.JSONField(blank=True, null=True)
    nombre_images = models.PositiveIntegerField(default=0)

    # Propriétaire et contact
    nom_proprietaire = models.CharField(max_length=200, blank=True, null=True)
    lien_boutique = models.URLField(blank=True, null=True)
    profil = models.URLField(blank=True, null=True)
    contact = models.CharField(max_length=255, blank=True, null=True)
    is_conform = models.BooleanField(default=False)

    def __str__(self):
        return self.titre
    
class Postulation(models.Model):
    STATUS_CHOICES = [
        ('PENDING',  'En attente'),
        ('ACCEPTED', 'Acceptée'),
        ('REJECTED', 'Refusée'),
    ]

    annonce   = models.ForeignKey(Annonce, on_delete=models.CASCADE, related_name='postulations')
    locataire = models.ForeignKey(User,    on_delete=models.CASCADE, related_name='postulations')
    nom       = models.CharField(max_length=100)
    prenom    = models.CharField(max_length=100)
    email     = models.EmailField()
    telephone = models.CharField(max_length=20)
    message   = models.TextField()
    date_postule = models.DateTimeField(auto_now_add=True)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')

    class Meta:
        unique_together = ('annonce', 'locataire')

    def __str__(self):
        return f"Postulation de {self.nom} {self.prenom} pour {self.annonce.titre}"


class Notification(models.Model):
    recipient   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notification')
    postulation = models.ForeignKey(Postulation, on_delete=models.CASCADE)
    message     = models.TextField()
    is_read     = models.BooleanField(default=False)
    created     = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notif à {self.recipient.username} – {self.message[:20]}"


class Commentaire(models.Model):
    annonce = models.ForeignKey(Annonce, on_delete=models.CASCADE, related_name='commentaires')
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE)
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_creation']

    def __str__(self):
        return f"تعليق من {self.utilisateur.username}"

class Evaluation(models.Model):
    annonce = models.ForeignKey(Annonce, on_delete=models.CASCADE, related_name='evaluations')
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE)
    note = models.IntegerField(  # اسم الحقل هنا هو 'note'
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=[(i, '★' * i) for i in range(1, 6)]
    )

    commentaire = models.TextField(blank=True, null=True)  # Ad
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('annonce', 'utilisateur')
        verbose_name = "تقييم"
        verbose_name_plural = "التقييمات"

    def __str__(self):
        return f"{self.note} نجوم من {self.utilisateur.username}"

# باقي النماذج الأخرى (Postulation, Notification, Reclamation...)

class Reclamation(models.Model):
    TYPE_RECLAMATION_CHOICES = [
        ('TECHNICAL', 'Technique'),
        ('ANNOUNCE',  'Sur annonce'),
    ]
    STATUT_CHOICES = [
        ('PENDING',     'En attente'),
        ('IN_PROGRESS', 'En cours'),
        ('RESOLVED',    'Résolue'),
        ('REJECTED',    'Rejetée'),
    ]

    utilisateur    = models.ForeignKey(User, on_delete=models.CASCADE)
    annonce        = models.ForeignKey(Annonce, on_delete=models.SET_NULL, null=True, blank=True)
    description    = models.TextField()
    type_reclamation = models.CharField(max_length=10, choices=TYPE_RECLAMATION_CHOICES, default='ANNOUNCE')
    statut         = models.CharField(max_length=50, choices=STATUT_CHOICES, default='PENDING')
    date_creation  = models.DateTimeField(auto_now_add=True)
    reponse_admin  = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Réclamation #{self.id} – {self.get_type_reclamation_display()}"

class LocataireComment(models.Model):
    annonce = models.ForeignKey('Annonce', on_delete=models.CASCADE, related_name='locataire_comments')
    locataire = models.ForeignKey(User, on_delete=models.CASCADE)
    contenu = models.TextField(verbose_name="Commentaire")
    rating = models.IntegerField(
        null=True, 
        blank=True,
        verbose_name="Note",
        help_text="Note sur 5"
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_sejour = models.DateField(
        null=True, 
        blank=True,
        verbose_name="Date du séjour"
    )

    class Meta:
        verbose_name = "Commentaire de locataire"
        verbose_name_plural = "Commentaires de locataires"
        ordering = ['-date_creation']

    def __str__(self):
        return f"Commentaire de {self.locataire.username} sur {self.annonce.titre}"

class Dialog(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_dialogs')
    opponent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='opponent_dialogs')
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('owner', 'opponent')

    def __str__(self):
        return f'Dialog between {self.owner.username} and {self.opponent.username}'

class Message(models.Model):
    dialog = models.ForeignKey(Dialog, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    text = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['created']

    def __str__(self):
        return f'Message from {self.sender.username} in {self.dialog}'
