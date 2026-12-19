from django.db.utils import IntegrityError
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.db.models import Avg, Max
from .models import Reclamation
import decimal
from .models import Annonce
from .scrapper import MitulaScraper, MubawabScraper
from .forms import CommentaireForm, EvaluationForm, ProfileForm, ReclamationForm, SignUpForm, AnnonceForm, AnnonceFilterForm
from .models import Annonce, Evaluation, Postulation, Notification, Reclamation, Dialog, Message
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Q
import json
from django.core.paginator import Paginator
from django.core.serializers.json import DjangoJSONEncoder
from .forms import AnnonceFilterForm
from .scrapper import MitulaScraper, MubawabScraper  # Ajustez selon vos imports


User = get_user_model()

# Morocco's approximate latitude/longitude bounds
MOROCCO_LAT_MIN = 20.0
MOROCCO_LAT_MAX = 36.0
MOROCCO_LON_MIN = -17.0
MOROCCO_LON_MAX = -1.0

def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            role = form.cleaned_data['user_type']
            grp_name = {
                'admin': 'Admin',
                'proprietaire': 'Propriétaire',
                'locataire': 'Locataire',
            }[role]
            grp, _ = Group.objects.get_or_create(name=grp_name)
            user.groups.add(grp)
            if role == 'admin':
                user.is_staff = True
                user.save()
            login(request, user)
            return redirect('rental:home')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if user.groups.filter(name='Locataire').exists():
                return redirect('rental:home')
            return redirect('rental:home')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('rental:home')
def about_view(request):
    return render(request, 'about.html')
def première_page(request):
    return render(request, 'Première_page.html')
def search(request):
    city = request.GET.get('city', '')
    properties = []
    mitula_ads = []
    mubawab_ads = []
    
    if city:
        # Search in our database
        properties = Annonce.objects.filter(
            ville__icontains=city,
            is_available=True
        ).order_by('-date_creation')
        
        # Scrape from external sources
        city_formatted = city.strip().lower().replace(' ', '-')
        cache_key = f"scrape_{city_formatted}_1_5"  # Using default values for start_page and max_listings
        
        # Try to get from cache first
        cached = cache.get(cache_key)
        if cached:
            mitula_ads, mubawab_ads = cached.get('mitula', []), cached.get('mubawab', [])
        else:
            try:
                mitula_ads = MitulaScraper(city_formatted).scrape_all(start_page=1, max_listings=5)
            except Exception as e:
                print(f"Mitula scraping error: {e}")
                mitula_ads = []
                
            try:
                mubawab_ads = MubawabScraper(city_formatted).scrape_all(start_page=1, max_listings=5)
            except Exception as e:
                print(f"Mubawab scraping error: {e}")
                mubawab_ads = []
                
            # Cache the results for 10 minutes
            cache.set(cache_key, {'mitula': mitula_ads, 'mubawab': mubawab_ads}, 600)
    
    # Return the results to home.html
    return render(request, 'home.html', {
        'city': city,
        'properties': properties,
        'mitula_ads': mitula_ads,
        'mubawab_ads': mubawab_ads,
        'show_results': True  # Flag to indicate we should show results
    })

# from .scrappers import MitulaScraper, MubawabScraper  # Ajustez selon vos imports

class DecimalEncoder(DjangoJSONEncoder):
    """Custom JSON encoder to handle Decimal objects"""
    def default(self, obj):
        if isinstance(obj, decimal.Decimal):
            return float(obj)
        return super().default(obj)


class DecimalEncoder(DjangoJSONEncoder):
    """Custom JSON encoder to handle Decimal objects"""
    def default(self, obj):
        if isinstance(obj, decimal.Decimal):
            return float(obj)
        return super().default(obj)

from django.core.paginator import Paginator 
from types import SimpleNamespace
def home(request): 
    # Get all filter parameters
    filters = {
        'titre': request.GET.get('titre', ''),
        'ville': request.GET.get('ville', ''),
        'surface_min': request.GET.get('surface_min'),
        'surface_max': request.GET.get('surface_max'),
        'prix_min': request.GET.get('prix_min'),
        'prix_max': request.GET.get('prix_max'),
        'etage': request.GET.get('etage'),
        'secteur': request.GET.get('secteur', ''),
        'type_bien': request.GET.get('type_bien', ''),
        'chambres': request.GET.get('chambres'),
        'salles_bain': request.GET.get('salles_bain'),
        'source': request.GET.get('source', '')
    }

    # Initialize lists for different sources
    mitula_ads = []
    mubawab_ads = []
    local_properties = []

    # Get local properties with filters
    local_properties = Annonce.objects.filter(is_available=True)
    
    # Apply filters to local properties
    if filters['titre']:
        local_properties = local_properties.filter(titre__icontains=filters['titre'])
    if filters['ville']:
        local_properties = local_properties.filter(ville__icontains=filters['ville'])
    if filters['surface_min']:
        local_properties = local_properties.filter(surface__gte=filters['surface_min'])
    if filters['surface_max']:
        local_properties = local_properties.filter(surface__lte=filters['surface_max'])
    if filters['prix_min']:
        local_properties = local_properties.filter(prix__gte=filters['prix_min'])
    if filters['prix_max']:
        local_properties = local_properties.filter(prix__lte=filters['prix_max'])
    if filters['etage']:
        local_properties = local_properties.filter(etage=filters['etage'])
    if filters['secteur']:
        local_properties = local_properties.filter(secteur__icontains=filters['secteur'])
    if filters['type_bien']:
        local_properties = local_properties.filter(type_bien=filters['type_bien'])
    if filters['chambres']:
        local_properties = local_properties.filter(chambres=filters['chambres'])
    if filters['salles_bain']:
        local_properties = local_properties.filter(salles_bain=filters['salles_bain'])

    local_properties = local_properties.order_by('-date_creation')

    # Get external listings for major cities
    major_cities = ['casablanca', 'rabat', 'marrakech', 'tanger', 'agadir']
    all_mitula_ads = []
    all_mubawab_ads = []

    for city in major_cities:
        city_formatted = city.strip().lower().replace(' ', '-')
        cache_key = f"scrape_{city_formatted}_1_5"

        cached = cache.get(cache_key)
        if cached:
            city_mitula_ads, city_mubawab_ads = cached.get('mitula', []), cached.get('mubawab', [])
        else:
            try:
                city_mitula_ads = MitulaScraper(city_formatted).scrape_all(start_page=1, max_listings=5)
            except Exception as e:
                print(f"Mitula scraping error for {city}: {e}")
                city_mitula_ads = []
            try:
                city_mubawab_ads = MubawabScraper(city_formatted).scrape_all(start_page=1, max_listings=5)
            except Exception as e:
                print(f"Mubawab scraping error for {city}: {e}")
                city_mubawab_ads = []
            cache.set(cache_key, {'mitula': city_mitula_ads, 'mubawab': city_mubawab_ads}, 600)
        
        all_mitula_ads.extend(city_mitula_ads)
        all_mubawab_ads.extend(city_mubawab_ads)

    # Filter external listings
    def filter_external_listings(ads, source):
        filtered_ads = []
        for ad in ads:
            # Skip if source filter is specified and doesn't match
            if filters['source'] and source != filters['source']:
                continue

            # Apply filters
            if filters['titre'] and filters['titre'].lower() not in ad.get('titre', '').lower():
                continue
            if filters['ville'] and filters['ville'].lower() not in ad.get('location', '').lower():
                continue
            if filters['surface_min'] and float(ad.get('surface', 0)) < float(filters['surface_min']):
                continue
            if filters['surface_max'] and float(ad.get('surface', 0)) > float(filters['surface_max']):
                continue
            if filters['prix_min'] and float(ad.get('prix', 0)) < float(filters['prix_min']):
                continue
            if filters['prix_max'] and float(ad.get('prix', 0)) > float(filters['prix_max']):
                continue
            if filters['type_bien'] and filters['type_bien'].lower() not in ad.get('type', '').lower():
                continue
            if filters['chambres'] and int(ad.get('chambres', 0)) != int(filters['chambres']):
                continue
            if filters['salles_bain'] and int(ad.get('salles_bain', 0)) != int(filters['salles_bain']):
                continue

            filtered_ads.append(ad)
        return filtered_ads

    # Apply filters to external listings
    mitula_ads = filter_external_listings(all_mitula_ads, 'mitula')
    mubawab_ads = filter_external_listings(all_mubawab_ads, 'mubawab')

    # Convert to objects
    mitula_objects = [SimpleNamespace(**ad, source='mitula') for ad in mitula_ads]
    mubawab_objects = [SimpleNamespace(**ad, source='mubawab') for ad in mubawab_ads]

    # Add source to local properties
    local_properties = list(local_properties)
    for prop in local_properties:
        prop.source = 'local'

    # Combine all listings
    all_ads = local_properties + mitula_objects + mubawab_objects

    # Sort by price
    def safe_float(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def sort_key(ad):
        return safe_float(getattr(ad, 'prix', 0))

    all_ads.sort(key=sort_key, reverse=True)

    # Get map data
    map_annonces = Annonce.objects.filter(
        is_available=True,
        latitude__isnull=False,
        longitude__isnull=False,
        latitude__gte=MOROCCO_LAT_MIN,
        latitude__lte=MOROCCO_LAT_MAX,
        longitude__gte=MOROCCO_LON_MIN,
        longitude__lte=MOROCCO_LON_MAX
    )[:20]

    annonces_map_data = []
    for annonce in map_annonces:
        annonce_dict = {
            'id': annonce.id,
            'titre': annonce.titre,
            'ville': annonce.ville,
            'prix': float(annonce.prix) if annonce.prix else 0,
            'latitude': float(annonce.latitude),
            'longitude': float(annonce.longitude),
            'description': annonce.description[:100] + '...' if len(annonce.description) > 100 else annonce.description,
            'secteur': getattr(annonce, 'secteur', ''),
        }
        annonces_map_data.append(annonce_dict)

    context = {
        'all_ads': all_ads,
        'map_annonces_count': len(map_annonces),
        'annonces_map_data': json.dumps(annonces_map_data, cls=DecimalEncoder),
        'show_results': True
    }

    return render(request, 'home.html', context)


@login_required
def annonce_detail(request, pk):
    annonce = get_object_or_404(Annonce, pk=pk)
    avg_rating = annonce.evaluations.aggregate(Avg('note'))['note__avg'] or 0

    is_locataire = request.user.groups.filter(name='Locataire').exists()
    is_proprietaire = request.user.groups.filter(name='Propriétaire').exists()

    # Dynamically create equipment_list
    equipment_list = []
    if annonce.ascenseur: equipment_list.append('Ascenseur')
    if annonce.balcon: equipment_list.append('Balcon')
    if annonce.chauffage: equipment_list.append('Chauffage')
    if annonce.climatisation: equipment_list.append('Climatisation')
    if annonce.cuisine_equipee: equipment_list.append('Cuisine équipée')
    if annonce.meuble: equipment_list.append('Meublé')
    if annonce.parking: equipment_list.append('Parking')
    if annonce.securite: equipment_list.append('Sécurité')
    if annonce.terrasse: equipment_list.append('Terrasse')
    if annonce.piscine: equipment_list.append('Piscine')

    # Handle POST requests first, prioritizing chat messages
    if request.method == 'POST':
        # Handle chat messages
        if request.user.is_authenticated and request.user != annonce.proprietaire and 'chat_message' in request.POST:
            message_text = request.POST.get('chat_message', '').strip()
            print(f"DEBUG: Received chat message POST. Text: '{message_text}'") # Debug print
            if message_text:
                try:
                    # Get or create dialog directly here for message creation
                    dialog, created = Dialog.objects.get_or_create(
                        owner=request.user,
                        opponent=annonce.proprietaire
                    )
                    Message.objects.create(
                        dialog=dialog,
                        sender=request.user,
                        text=message_text
                    )
                    print("DEBUG: Message saved successfully.") # Debug print
                    return JsonResponse({'status': 'success', 'message': message_text, 'sender_username': request.user.username})
                except Exception as e:
                    print(f"ERROR: Failed to save chat message: {e}") # Debug print
                    return JsonResponse({'status': 'error', 'message': 'Erreur interne du serveur lors de l\'envoi du message.'}, status=500)
            else:
                return JsonResponse({'status': 'error', 'message': 'Message cannot be empty.'}, status=400)

        # Handle comments
        if 'comment' in request.POST:
            comment_form = CommentaireForm(request.POST)
            if comment_form.is_valid() and request.user != annonce.proprietaire:
                comment = comment_form.save(commit=False)
                comment.annonce = annonce
                comment.utilisateur = request.user
 
                comment.save()
                return redirect('rental:annonce_detail', pk=annonce.pk)

        # Handle ratings
        elif 'rating' in request.POST:
            rating_form = EvaluationForm(request.POST)
            if rating_form.is_valid() and request.user != annonce.proprietaire:
                Evaluation.objects.update_or_create(
                    annonce=annonce,
                    utilisateur=request.user,
                    defaults={
                        'note': rating_form.cleaned_data['note'],
                        'commentaire': rating_form.cleaned_data.get('commentaire', '')
                    }
                )
                return redirect('rental:annonce_detail', pk=annonce.pk)

    # Chat logic for GET request (initial page load)
    dialog = None
    chat_messages = []
    if request.user.is_authenticated and request.user != annonce.proprietaire:
        dialog, created = Dialog.objects.get_or_create(
            owner=request.user,
            opponent=annonce.proprietaire
        )
        chat_messages = Message.objects.filter(dialog=dialog).order_by('created')

    # 🟢 Construction de la liste d'images pour le carrousel
    images = []

    if annonce.image:
        images.append(request.build_absolute_uri(annonce.image.url))
    if annonce.image_principale:
        images.append(annonce.image_principale)
    if annonce.autres_images:
        images.extend(annonce.autres_images)

    # Supprimer les doublons
    images = list(dict.fromkeys(images))

    return render(request, 'annonce_detail.html', {
        'annonce': annonce,
        'avg_rating': round(avg_rating, 1),
        'comment_form': CommentaireForm(),
        'rating_form': EvaluationForm(),
        'images': images,  # ✅ à utiliser dans le carrousel
        'is_locataire': is_locataire,
        'is_proprietaire': is_proprietaire,
        'equipment_list': equipment_list,
        'dialog': dialog,
        'chat_messages': chat_messages,
    })

@login_required
def create_annonce(request):
    if not request.user.groups.filter(name='Propriétaire').exists():
        return render(request, 'access_denied.html')

    if request.method == 'POST':
        form = AnnonceForm(request.POST, request.FILES)
        if form.is_valid():
            annonce = form.save(commit=False)
            annonce.proprietaire = request.user
            
            # Handle the main image upload
            if 'image' in request.FILES:
                annonce.image = request.FILES['image']
                # Set the image_principale to the URL of the uploaded image
                annonce.image_principale = request.build_absolute_uri(annonce.image.url)
            
            annonce.save()
            return redirect('rental:annonces_list')
    else:
        form = AnnonceForm()

    return render(request, 'create_annonce.html', {'form': form})

@login_required
def annonces_list(request):
    user = request.user
    if user.groups.filter(name='Locataire').exists():
        qs = Annonce.objects.filter(is_available=True)
    elif user.groups.filter(name='Propriétaire').exists():
        qs = Annonce.objects.filter(proprietaire=user)
    else:
        return render(request, 'access_denied.html')

    # Préparer une liste d'images pour chaque annonce
    annonces_with_images = []
    for annonce in qs:
        images = []
        # 1) image principale
        if annonce.image_principale:
            images.append(annonce.image_principale)
        # 2) autres images stockées en JSONField (liste de URLs)
        if annonce.autres_images:
            images.extend(annonce.autres_images)
        # On attache dynamiquement cet attribut à l'objet
        annonce.images = images
        annonces_with_images.append(annonce)

    return render(request, 'annonces_list.html', {
        'annonces': annonces_with_images
    })
def mes_annonces(request):
    # Filtrer uniquement les annonces de l'utilisateur connecté
    qs = Annonce.objects.filter(proprietaire=request.user)
    
    annonces_with_data = []
    for annonce in qs:
        avg_rating = annonce.evaluations.aggregate(Avg('note'))['note__avg'] or 0
        annonce.avg_rating = round(avg_rating, 1)
        
        images = []
        if annonce.image_principale:
            images.append(annonce.image_principale)
        if annonce.autres_images:
            images.extend(annonce.autres_images)
        annonce.images = images
        
        annonces_with_data.append(annonce)
    
    return render(request, 'mes_annonces.html', {
        'annonces': annonces_with_data
})
@login_required
def postuler_annonce(request, annonce_id):
    annonce = get_object_or_404(Annonce, pk=annonce_id)
    if request.method == 'POST':
        nom       = request.POST.get('nom', '').strip()
        prenom    = request.POST.get('prenom', '').strip()
        email     = request.POST.get('email', '').strip()
        telephone = request.POST.get('telephone', '').strip()
        message   = request.POST.get('message', '').strip()

        if not all([nom, prenom, email, telephone, message]):
            return render(request, 'postuler.html', {
                'annonce': annonce,
                'error': "Tous les champs sont obligatoires."
            })

        if Postulation.objects.filter(annonce=annonce, locataire=request.user).exists():
            return render(request, 'postuler.html', {
                'annonce': annonce,
                'error': "Vous avez déjà postulé à cette annonce."
            })

        try:
            post = Postulation.objects.create(
                annonce=annonce,
                locataire=request.user,
                nom=nom,
                prenom=prenom,
                email=email,
                telephone=telephone,
                message=message,
                status="PENDING"
            )
            Notification.objects.create(
                recipient=annonce.proprietaire,
                postulation=post,
                message=f"{request.user.username} a postulé à votre annonce «{annonce.titre}».",
            )
        except IntegrityError:
            return render(request, 'postuler.html', {
                'annonce': annonce,
                'error': "Une erreur est survenue : vous avez peut‑être déjà postulé."
            })

        return redirect('rental:annonce_detail', pk=annonce.pk)

    return render(request, 'postuler.html', {'annonce': annonce})

@login_required
def notifications_list(request):
    notes = Notification.objects.filter(recipient=request.user).order_by('-created')
    return render(request, 'notifications.html', {'notifications': notes})

@login_required
def notifications_details(request, pk):
    """
    Détail d'une notification (identifiée par 'pk').
    """
    note = get_object_or_404(Notification, pk=pk, recipient=request.user)

    if not note.is_read:
        note.is_read = True
        note.save()

    # Si c'est une notif de postulation, on récupère l'objet Postulation
    if not hasattr(note, 'postulation'):
        return redirect('rental:notifications_list')

    postu    = note.postulation
    is_owner = request.user == postu.annonce.proprietaire

    # Traitement POST (accept/refuse)
    if is_owner and request.method == 'POST':
        action = request.POST.get('action')
        if action == 'accepted':
            postu.status = 'ACCEPTED'
        elif action == 'refused':
            postu.status = 'REFUSED'
        else:
            return HttpResponseForbidden()
        postu.save()

        Notification.objects.create(
            recipient=postu.locataire,
            postulation=postu,
            message=f"Votre candidature pour « {postu.annonce.titre} » a été {postu.get_status_display()}.",
        )
        return redirect('rental:notifications_details', pk=pk)

    return render(request, 'notifications_details.html', {
        'postulation': postu,
        'is_owner':    is_owner,
    })


@login_required
def repondre_postulation(request, postulation_id, action):
    postu = get_object_or_404(Postulation, pk=postulation_id)
    if request.user != postu.annonce.proprietaire:
        return HttpResponseForbidden()

    if action == 'accepted':
        postu.status = Postulation.ACCEPTED
    elif action == 'refused':
        postu.status = Postulation.REFUSED
    postu.save()

    Notification.objects.create(
        recipient=postu.locataire,
        postulation=postu,
        message=f"Votre demande pour «{postu.annonce.titre}» a été {postu.get_status_display()}.",
    )

    return redirect('rental:notifications')
@login_required
def profile(request):
    return render(request, 'registration/profile.html')

@login_required
def profile_edit(request):
    # Instancier les deux formulaires
    profile_form = ProfileForm(request.POST or None, instance=request.user)
    pwd_form     = PasswordChangeForm(user=request.user, data=request.POST or None)

    if request.method == 'POST':
        # Quel bouton a été cliqué ?
        if 'submit_profile' in request.POST and profile_form.is_valid():
            profile_form.save()
            messages.success(request, "Vos informations ont été mises à jour.")
            return redirect('rental:profile_edit')

        if 'submit_password' in request.POST and pwd_form.is_valid():
            user = pwd_form.save()
            update_session_auth_hash(request, user)  # Garde l'utilisateur connecté
            messages.success(request, "Votre mot de passe a été changé.")
            return redirect('rental:profile_edit')

    return render(request, 'registration/profile_edit.html', {
        'profile_form': profile_form,
        'pwd_form':     pwd_form,
    })



def mes_reclamations(request):
    reclamations = Reclamation.objects.filter(utilisateur=request.user).order_by('-date_creation')
    return render(request, 'mes_reclamations.html', {'reclamations': reclamations})


def creer_reclamation(request):
    if request.method == 'POST':
        form = ReclamationForm(request.POST, user=request.user)
        if form.is_valid():
            reclamation = form.save(commit=False)
            reclamation.utilisateur = request.user
            if form.cleaned_data.get('titre_annonce'):
                reclamation.annonce = form.cleaned_data['titre_annonce']
            reclamation.save()
            return redirect('rental:mes_reclamations')
    else:
        form = ReclamationForm(user=request.user)
    return render(request, 'creer_reclamation.html', {'form': form})

@login_required
def detail_reclamation(request, id):
    reclamation = Reclamation.objects.get(id=id, utilisateur=request.user)
    return render(request, 'detail_reclamation.html', {'reclamation': reclamation})

def admin_reclamations(request):
    reclamations = Reclamation.objects.all()
    return render(request, 'reclamations/admin_reclamations.html', {'reclamations': reclamations})

def update_reclamation(request, id):
    reclamation = get_object_or_404(Reclamation, id=id)
    if request.method == 'POST':
        reclamation.statut = request.POST.get('statut')
        reclamation.reponse_admin = request.POST.get('reponse')
        reclamation.save()
        return redirect('admin_reclamations')
    return render(request, 'reclamations/update_reclamation.html', {'reclamation': reclamation})
    
@login_required
def edit_annonce(request, annonce_id):
    """Vue pour permettre au propriétaire de modifier son annonce."""
    annonce = get_object_or_404(Annonce, pk=annonce_id)
    
    # Vérifier que l'utilisateur est bien le propriétaire de cette annonce
    if request.user != annonce.proprietaire:
        return render(request, 'access_denied.html')
    
    if request.method == 'POST':
        form = AnnonceForm(request.POST, request.FILES, instance=annonce)
        if form.is_valid():
            form.save()
            messages.success(request, "L'annonce a été modifiée avec succès.")
            return redirect('rental:annonce_detail', annonce_id=annonce.pk)
    else:
        form = AnnonceForm(instance=annonce)
    
    return render(request, 'edit_annonce.html', {'form': form, 'annonce': annonce})

@login_required
def delete_annonce(request, annonce_id):
    """Vue pour permettre au propriétaire de supprimer son annonce."""
    annonce = get_object_or_404(Annonce, pk=annonce_id)
    
    # Vérifier que l'utilisateur est bien le propriétaire de cette annonce
    if request.user != annonce.proprietaire:
        return render(request, 'access_denied.html')
    
    if request.method == 'POST':
        # Supprimer l'annonce et rediriger vers la liste des annonces
        annonce_titre = annonce.titre
        annonce.delete()
        messages.success(request, f"L'annonce '{annonce_titre}' a été supprimée avec succès.")
        return redirect('rental:annonces_list')
    
    # Si la méthode est GET, afficher la page de confirmation
    return render(request, 'delete_annonce.html', {'annonce': annonce})



class DecimalEncoder(DjangoJSONEncoder):
    """Custom JSON encoder to handle Decimal objects"""
    def default(self, obj):
        if isinstance(obj, decimal.Decimal):
            return float(obj)
        return super().default(obj)

def map_annonces(request):
    # Get annonces with valid coordinates
    annonces = Annonce.objects.filter(
        latitude__isnull=False, 
        longitude__isnull=False
    ).select_related()  # Add select_related if you have foreign keys
    
    # Convert QuerySet to list of dictionaries
    annonces_data = []
    for annonce in annonces:
        annonce_dict = {
            'id': annonce.id,
            'titre': annonce.titre,
            'ville': annonce.ville,
            'prix': float(annonce.prix) if annonce.prix else 0,
            'latitude': float(annonce.latitude),
            'longitude': float(annonce.longitude),
            'description': annonce.description[:100] + '...' if len(annonce.description) > 100 else annonce.description,
            # Add URL for annonce detail if you have one
            # 'url': reverse('rental:annonce_detail', args=[annonce.id])
        }
        annonces_data.append(annonce_dict)
    
    context = {
        'annonces_json': json.dumps(annonces_data, cls=DecimalEncoder),
        'annonces_count': len(annonces_data),
    }
    
    return render(request, 'map_annonces.html', context)

@login_required
def chat_list(request):
    """View to show all chat dialogs for the current user, ordered by last message."""
    user = request.user
    dialogs = Dialog.objects.filter(
        Q(owner=user) | Q(opponent=user)
    ).annotate(last_message_time=Max('messages__created')).filter(last_message_time__isnull=False).order_by('-last_message_time')
    
    # Get the other user and last message for each dialog
    for dialog in dialogs:
        dialog.other_user = dialog.opponent if dialog.owner == user else dialog.owner
        dialog.last_message = dialog.messages.last()
        # Calculate unread count for the current user in this dialog
        dialog.unread_count = Message.objects.filter(
            dialog=dialog, 
            is_read=False
        ).exclude(sender=request.user).count()
    
    return render(request, 'chat/chat_list.html', {
        'dialogs': dialogs
    })

@login_required
def chat_room(request, dialog_id):
    """View for individual chat room with a specific user"""
    dialog = get_object_or_404(Dialog, id=dialog_id)
    
    # Ensure the current user is part of this dialog
    if request.user != dialog.owner and request.user != dialog.opponent:
        return HttpResponseForbidden("You are not part of this conversation.")

    other_user = dialog.opponent if dialog.owner == request.user else dialog.owner
    
    if request.method == 'POST':
        message_text = request.POST.get('message', '').strip()
        if message_text:
            Message.objects.create(
                dialog=dialog,
                sender=request.user,
                text=message_text
            )
            return redirect('rental:chat_room', dialog_id=dialog.id)
    
    # Get messages for this dialog
    messages = Message.objects.filter(dialog=dialog).order_by('created')
    
    # Mark unread messages as read
    messages.filter(sender=other_user, is_read=False).update(is_read=True)
    
    return render(request, 'chat/chat_room.html', {
        'dialog': dialog,
        'other_user': other_user,
        'messages': messages
    })

@login_required
def start_chat(request, user_id):
    """View to start a new chat with a user"""
    other_user = get_object_or_404(User, id=user_id)
    
    # Try to find an existing dialog first
    dialog = Dialog.objects.filter(
        (Q(owner=request.user) & Q(opponent=other_user)) |
        (Q(owner=other_user) & Q(opponent=request.user))
    ).first()

    if not dialog:
        dialog = Dialog.objects.create(
            owner=request.user,
            opponent=other_user
        )
    
    return redirect('rental:chat_room', dialog_id=dialog.id)