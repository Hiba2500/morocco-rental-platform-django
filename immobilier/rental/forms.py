from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Annonce, Postulation, Reclamation,Commentaire, Evaluation, LocataireComment

class CommentaireForm(forms.ModelForm):
    class Meta:
        model = Commentaire
        fields = ['contenu']  # Changed from 'texte' to 'contenu'
        widgets = {
            'contenu': forms.Textarea(attrs={  # Changed from 'texte' to 'contenu'
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ajoutez votre commentaire ici...'
            })
        }

class EvaluationForm(forms.ModelForm):
    class Meta:
        model = Evaluation
        fields = ['note', 'commentaire']  # Ajouter un champ de commentaire à l'évaluation
        widgets = {
            'note': forms.Select(attrs={'class': 'form-select'}, choices=[(i, '★' * i) for i in range(1, 6)]),
            'commentaire': forms.Textarea(attrs={
                'class': 'form-control mt-2',
                'rows': 2,
                'placeholder': 'Commentaire optionnel...'
            })
        }

class SignUpForm(UserCreationForm):
    email      = forms.EmailField(max_length=254, required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name  = forms.CharField(max_length=30, required=True)
    ROLE_CHOICES = [
       
        ('proprietaire', 'Propriétaire'),
        ('locataire', 'Locataire'),
    ]
    user_type = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.RadioSelect,
        label='Rôle'
    )

    class Meta:
        model  = User
        fields = [
            'username', 'first_name', 'last_name',
            'email', 'user_type', 'password1', 'password2'
        ]



class AnnonceForm(forms.ModelForm):
    class Meta:
        model = Annonce
        fields = [
            'titre', 'description', 'prix', 'adresse', 'ville', 'surface',
            'etage', 'image_principale', 'type_bien', 'chambres', 'salles_bain',
            'parking', 'terrasse', 'piscine', 'balcon', 'ascenseur',
            'securite', 'cuisine_equipee', 'url_annonce'
        ]
        widgets = {
            'titre':       forms.TextInput    (attrs={'class':'form-control', 'placeholder':'Ex. Appartement lumineux'}),
            'description': forms.Textarea     (attrs={'class':'form-control', 'rows':4,      'placeholder':'Décrivez votre bien…'}),
            'prix':        forms.NumberInput  (attrs={'class':'form-control', 'min':0}),
            'adresse':     forms.TextInput    (attrs={'class':'form-control', 'placeholder':'Rue, numéro…'}),
            'ville':       forms.TextInput    (attrs={'class':'form-control', 'placeholder':'Ex. Casablanca'}),
            'surface':     forms.NumberInput  (attrs={'class':'form-control', 'min':0}),
            'etage':       forms.NumberInput  (attrs={'class':'form-control'}),
            'chambres':    forms.NumberInput  (attrs={'class':'form-control', 'min':0}),
            'salles_bain': forms.NumberInput  (attrs={'class':'form-control', 'min':0}),
            'url_annonce': forms.URLInput     (attrs={'class':'form-control', 'placeholder':'https://…'}),
            'image_principale':forms.URLInput     (attrs={'class':'form-control', 'placeholder':'https://…'}),
            'type_bien':   forms.Select       (attrs={'class':'form-control'})  # Changed from TextInput to Select
            # Les champs booléens sont traités ci-dessous
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make sure type_bien uses the model's choices
        self.fields['type_bien'].choices = Annonce.TYPE_BIEN_CHOICES
        # Apply bootstrap class to checkboxes
        for name in ['parking','terrasse','piscine','balcon','ascenseur','securite','cuisine_equipee']:
            if name in self.fields:
                self.fields[name].widget.attrs.update({'class':'form-check-input'})
                
    def clean_type_bien(self):
        """Ensure that type_bien value is uppercase to match model choices"""
        type_bien = self.cleaned_data.get('type_bien')
        if type_bien:
            # Make sure it's uppercase to match the defined choices
            return type_bien.upper()
        return type_bien


# Modified AnnonceFilterForm in forms.py
class AnnonceFilterForm(forms.Form):
    # Existing fields
    titre = forms.CharField(required=False)
    ville = forms.CharField(required=False)
    surface_min = forms.IntegerField(required=False, min_value=0)
    surface_max = forms.IntegerField(required=False, min_value=0)
    prix_min = forms.IntegerField(required=False, min_value=0)
    prix_max = forms.IntegerField(required=False, min_value=0)
    etage = forms.IntegerField(required=False)
    secteur = forms.CharField(required=False)
    
    # Use the same choices as in the model
    type_bien = forms.ChoiceField(
        choices=[('', '---------')] + Annonce.TYPE_BIEN_CHOICES,  # Add empty option
        required=False
    )
    
    chambres = forms.IntegerField(required=False, min_value=0)
    salles_bain = forms.IntegerField(required=False, min_value=0)

    def clean(self):
        cleaned_data = super().clean()
        
        # Validation for min/max values
        surface_min = cleaned_data.get('surface_min')
        surface_max = cleaned_data.get('surface_max')
        if surface_min is not None and surface_max is not None and surface_min > surface_max:
            self.add_error('surface_max', 'La surface maximum doit être supérieure à la surface minimum')

        prix_min = cleaned_data.get('prix_min')
        prix_max = cleaned_data.get('prix_max')
        if prix_min is not None and prix_max is not None and prix_min > prix_max:
            self.add_error('prix_max', 'Le prix maximum doit être supérieur au prix minimum')

        return cleaned_data
        
    # We can keep this method to ensure consistency, but it shouldn't be necessary
    # if the form is using a proper Select widget with the correct choices
    def clean_type_bien(self):
        type_bien = self.cleaned_data.get('type_bien')
        return type_bien  # No need to convert to uppercase as the choices will match
class ContactForm(forms.Form):
    nom       = forms.CharField(max_length=100)
    prenom    = forms.CharField(max_length=100)
    email     = forms.EmailField()
    telephone = forms.CharField(max_length=20)
    message   = forms.CharField(widget=forms.Textarea(attrs={'rows':4}), label='Message')

class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
class ReclamationForm(forms.ModelForm):
    class Meta:
        model = Reclamation
        fields = ['annonce', 'type_reclamation', 'description']

    description = forms.CharField(widget=forms.Textarea(attrs={'placeholder': 'Décrivez votre réclamation'}))
    def __init__(self, *args, **kwargs):
        # Extract the 'user' argument from kwargs
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Add any custom logic using `self.user` if needed

class LocataireCommentForm(forms.ModelForm):
    class Meta:
        model = LocataireComment
        fields = ['contenu', 'rating', 'date_sejour']
        widgets = {
            'contenu': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Partagez votre expérience...'
            }),
            'rating': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 5,
                'placeholder': 'Note sur 5'
            }),
            'date_sejour': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            })
        }
        labels = {
            'contenu': 'Votre commentaire',
            'rating': 'Votre note',
            'date_sejour': 'Date de votre séjour'
        }