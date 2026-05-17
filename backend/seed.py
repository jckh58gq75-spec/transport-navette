"""
Script pour peupler la base de données avec des données de démo.
Exécuter : python manage.py shell < seed.py
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from navettes.models import User, Navette, Trajet, Arret, TrajetArret, Horaire, Notification
from datetime import time

print("🌱 Création des données de démonstration...")

# USERS
admin = User.objects.create_superuser(
    username='admin', password='admin123',
    email='admin@univ.ma', first_name='Ahmed', last_name='Admin', role='admin'
)
etudiant = User.objects.get_or_create(
    username='etudiant1',
    defaults=dict(password='etudiant123', first_name='Fatima', last_name='Benali',
                  email='fatima@etud.ma', role='etudiant')
)[0]
print(f"  ✅ Admin: admin / admin123")

# ARRÊTS — autour de Casablanca
arrets_data = [
    ('Faculté des Sciences', 33.5760, -7.6100),
    ('Résidence Universitaire', 33.5810, -7.5950),
    ('Complexe Sportif', 33.5690, -7.5880),
    ('Bibliothèque Centrale', 33.5735, -7.5920),
    ('Administration', 33.5720, -7.5905),
    ('Cafétéria Campus', 33.5745, -7.5870),
    ('Arrêt Maarif', 33.5850, -7.6200),
    ('Arrêt Ain Diab', 33.5650, -7.6800),
]
arrets = []
for nom, lat, lng in arrets_data:
    a, _ = Arret.objects.get_or_create(nom=nom, defaults={'latitude': lat, 'longitude': lng})
    arrets.append(a)
print(f"  ✅ {len(arrets)} arrêts créés")

# TRAJETS
t1 = Trajet.objects.get_or_create(nom='Ligne A — Campus Principal', defaults={
    'description': 'Liaison principale entre la faculté et les résidences',
    'duree_estimee': 25, 'distance_km': 3.5
})[0]

t2 = Trajet.objects.get_or_create(nom='Ligne B — Maarif Express', defaults={
    'description': 'Navette rapide vers le quartier Maarif',
    'duree_estimee': 35, 'distance_km': 5.2
})[0]

t3 = Trajet.objects.get_or_create(nom='Ligne C — Ain Diab', defaults={
    'description': 'Liaison bord de mer',
    'duree_estimee': 45, 'distance_km': 8.0
})[0]

# Arrêts du trajet 1
for i, (arret, heure) in enumerate(zip(arrets[:5], [
    time(7, 0), time(7, 8), time(7, 15), time(7, 20), time(7, 25)
])):
    TrajetArret.objects.get_or_create(trajet=t1, arret=arret, defaults={'ordre': i+1, 'heure_passage': heure})

print(f"  ✅ 3 trajets créés")

# NAVETTES
navettes_data = [
    ('12345-A-6', 'Mercedes Sprinter', 35, 'en_service', t1, 33.5731, -7.5898),
    ('67890-B-6', 'Peugeot Boxer', 20, 'en_service', t2, 33.5810, -7.5950),
    ('11111-C-6', 'Ford Transit', 15, 'a_larret', t1, 33.5760, -7.6100),
    ('22222-D-6', 'Renault Master', 25, 'en_service', t3, 33.5690, -7.5880),
    ('33333-E-6', 'Iveco Daily', 30, 'maintenance', None, 33.5720, -7.5905),
    ('44444-F-6', 'Mercedes Citaro', 50, 'hors_service', None, 33.5745, -7.5870),
]
navettes = []
for immat, modele, cap, statut, trajet, lat, lng in navettes_data:
    n, _ = Navette.objects.get_or_create(immatriculation=immat, defaults={
        'modele': modele, 'capacite': cap, 'statut': statut,
        'trajet': trajet, 'latitude': lat, 'longitude': lng,
        'vitesse_kmh': 35 if statut == 'en_service' else 0,
    })
    navettes.append(n)
print(f"  ✅ {len(navettes)} navettes créées")

# HORAIRES
jours = ['lun', 'mar', 'mer', 'jeu', 'ven']
for jour in jours:
    for heure in [time(7, 0), time(9, 0), time(11, 0), time(13, 0), time(15, 0), time(17, 0)]:
        Horaire.objects.get_or_create(
            trajet=t1, navette=navettes[0], heure_depart=heure, jour=jour,
            defaults={'actif': True}
        )
print(f"  ✅ Horaires créés")

# NOTIFICATIONS
notifs = [
    ('Retard Ligne A', 'La navette 12345-A-6 accuse 10 minutes de retard.', 'retard', navettes[0]),
    ('Changement de trajet', 'La navette 67890-B-6 est redirigée via l\'avenue Hassan II.', 'changement', navettes[1]),
    ('Maintenance programmée', 'La navette 33333-E-6 sera en maintenance demain.', 'info', navettes[4]),
    ('Service rétabli', 'La ligne A fonctionne normalement.', 'info', None),
]
for titre, msg, typ, nav in notifs:
    n = Notification.objects.create(titre=titre, message=msg, type_notification=typ)
    if nav:
        n.navette = nav
        n.save()
print(f"  ✅ {len(notifs)} notifications créées")

print("\n✨ Base de données initialisée avec succès !")
print("\n🔑 Connexion admin : admin / admin123")
print("🌐 Lancer le serveur : python manage.py runserver")
