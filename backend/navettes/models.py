from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
import math


class User(AbstractUser):
    ROLES = [
        ('admin', 'Administrateur'),
        ('etudiant', 'Étudiant'),
        ('parent', 'Parent'),
        ('chauffeur', 'Chauffeur'),
    ]
    role = models.CharField(max_length=20, choices=ROLES, default='etudiant')
    telephone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to='photos/', blank=True, null=True)
    # Optionnel: navette actuelle associée à l'utilisateur (ex. élève/passager)
    current_navette = models.ForeignKey('Navette', null=True, blank=True, on_delete=models.SET_NULL, related_name='passagers')

    class Meta:
        verbose_name = 'Utilisateur'

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    def is_admin(self):
        return self.role == 'admin'


class ParentProfile(models.Model):
    """Profil pour les parents permettant d'associer plusieurs enfants (Users)."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='parent_profile')
    children = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='parents',
        blank=True,
        limit_choices_to={'role': 'etudiant'}
    )
    verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Profil Parent'

    def __str__(self):
        return f"Parent: {self.user.get_full_name() or self.user.username}"


@receiver(post_save, sender=User)
def ensure_parent_profile(sender, instance, created, **kwargs):
    if instance.role == 'parent':
        ParentProfile.objects.get_or_create(user=instance)


class Arret(models.Model):
    nom = models.CharField(max_length=100)
    latitude = models.FloatField()
    longitude = models.FloatField()
    description = models.TextField(blank=True)
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Arrêt'
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Trajet(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    arrets = models.ManyToManyField(Arret, through='TrajetArret', related_name='trajets')
    duree_estimee = models.PositiveIntegerField(help_text='Durée en minutes', default=30)
    distance_km = models.FloatField(default=0)
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Trajet'
        ordering = ['nom']

    def __str__(self):
        return self.nom

    def get_arrets_ordonnes(self):
        return self.arrets.through.objects.filter(trajet=self).order_by('ordre')


class TrajetArret(models.Model):
    trajet = models.ForeignKey(Trajet, on_delete=models.CASCADE)
    arret = models.ForeignKey(Arret, on_delete=models.CASCADE)
    ordre = models.PositiveIntegerField()
    heure_passage = models.TimeField()

    class Meta:
        ordering = ['ordre']
        unique_together = ['trajet', 'ordre']
        verbose_name = "Arrêt du trajet"

    def __str__(self):
        return f"{self.trajet.nom} → {self.arret.nom} (#{self.ordre})"


class Navette(models.Model):
    STATUTS = [
        ('en_service', 'En service'),
        ('a_larret', 'À l\'arrêt'),
        ('hors_service', 'Hors service'),
        ('maintenance', 'Maintenance'),
    ]

    immatriculation = models.CharField(max_length=20, unique=True)
    modele = models.CharField(max_length=100)
    capacite = models.PositiveIntegerField(default=50)
    statut = models.CharField(max_length=20, choices=STATUTS, default='a_larret')
    trajet = models.ForeignKey(Trajet, null=True, blank=True, on_delete=models.SET_NULL, related_name='navettes')
    conducteur = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='navettes_conduites')

    # Position GPS simulée
    latitude = models.FloatField(default=33.5731)   # Casablanca par défaut
    longitude = models.FloatField(default=-7.5898)
    vitesse_kmh = models.FloatField(default=0)
    cap = models.FloatField(default=0, help_text='Direction en degrés (0=Nord)')
    
    derniere_mise_a_jour = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Navette'
        ordering = ['immatriculation']

    def __str__(self):
        return f"{self.immatriculation} - {self.modele}"

    def get_eta_arret_suivant(self):
        """Calcule le temps d'arrivée estimé au prochain arrêt."""
        if self.vitesse_kmh > 0 and self.trajet:
            arrets = list(self.trajet.arrets.all())
            if arrets:
                prochain = arrets[0]
                dist = self._distance_vers(prochain.latitude, prochain.longitude)
                minutes = (dist / self.vitesse_kmh) * 60
                return round(minutes)
        return None

    def _distance_vers(self, lat2, lon2):
        """Formule de Haversine pour calculer la distance en km."""
        R = 6371
        dlat = math.radians(lat2 - self.latitude)
        dlon = math.radians(lon2 - self.longitude)
        a = (math.sin(dlat/2)**2 +
             math.cos(math.radians(self.latitude)) *
             math.cos(math.radians(lat2)) *
             math.sin(dlon/2)**2)
        c = 2 * math.asin(math.sqrt(a))
        return R * c


class Notification(models.Model):
    TYPES = [
        ('retard', 'Retard'),
        ('changement', 'Changement de trajet'),
        ('info', 'Information'),
        ('alerte', 'Alerte'),
    ]

    titre = models.CharField(max_length=200)
    message = models.TextField()
    type_notification = models.CharField(max_length=20, choices=TYPES, default='info')
    navette = models.ForeignKey(Navette, null=True, blank=True, on_delete=models.CASCADE, related_name='notifications')
    destinataires = models.ManyToManyField(User, blank=True, related_name='notifications_recues')
    lu = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Notification'
        ordering = ['-created_at']

    def __str__(self):
        return self.titre


class Horaire(models.Model):
    JOURS = [
        ('lun', 'Lundi'), ('mar', 'Mardi'), ('mer', 'Mercredi'),
        ('jeu', 'Jeudi'), ('ven', 'Vendredi'), ('sam', 'Samedi'),
    ]

    trajet = models.ForeignKey(Trajet, on_delete=models.CASCADE, related_name='horaires')
    navette = models.ForeignKey(Navette, on_delete=models.CASCADE, related_name='horaires')
    heure_depart = models.TimeField()
    jour = models.CharField(max_length=3, choices=JOURS)
    actif = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Horaire'
        ordering = ['jour', 'heure_depart']

    def __str__(self):
        return f"{self.trajet.nom} - {self.get_jour_display()} à {self.heure_depart}"
