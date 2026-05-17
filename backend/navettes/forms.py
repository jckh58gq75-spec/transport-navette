from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Navette, Trajet, Arret, Horaire


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, label='Prénom', required=True)
    last_name = forms.CharField(max_length=50, label='Nom', required=True)
    email = forms.EmailField(label='Email', required=True)
    telephone = forms.CharField(max_length=20, label='Téléphone', required=False)
    role = forms.ChoiceField(
        choices=[
            ('etudiant', 'Étudiant'),
            ('parent', 'Parent'),
            ('chauffeur', 'Chauffeur'),
        ],
        label='Rôle / Type de compte',
        required=True
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'telephone', 'role']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class NavetteForm(forms.ModelForm):
    class Meta:
        model = Navette
        fields = ['immatriculation', 'modele', 'capacite', 'statut', 'trajet', 'conducteur', 'latitude', 'longitude']
        widgets = {
            'immatriculation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: 12345-A-6'}),
            'modele': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Mercedes Sprinter'}),
            'capacite': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 100}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
            'trajet': forms.Select(attrs={'class': 'form-select'}),
            'conducteur': forms.Select(attrs={'class': 'form-select'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['trajet'].empty_label = '— Aucun trajet —'
        self.fields['conducteur'].empty_label = '— Aucun conducteur —'
        self.fields['conducteur'].queryset = User.objects.filter(is_active=True)


class TrajetForm(forms.ModelForm):
    class Meta:
        model = Trajet
        fields = ['nom', 'description', 'duree_estimee', 'distance_km', 'actif']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'duree_estimee': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'distance_km': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': 0}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ArretForm(forms.ModelForm):
    class Meta:
        model = Arret
        fields = ['nom', 'latitude', 'longitude', 'description', 'actif']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class HoraireForm(forms.ModelForm):
    class Meta:
        model = Horaire
        fields = ['trajet', 'navette', 'heure_depart', 'jour', 'actif']
        widgets = {
            'trajet': forms.Select(attrs={'class': 'form-select'}),
            'navette': forms.Select(attrs={'class': 'form-select'}),
            'heure_depart': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'jour': forms.Select(attrs={'class': 'form-select'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
