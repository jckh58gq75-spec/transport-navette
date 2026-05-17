# 🚌 NavShuttle — Application de Suivi des Navettes Universitaires

Application web Django pour le suivi en temps réel des navettes universitaires.

---

## 🏗 Structure du projet

```
navettes/
├── config/
│   ├── settings.py        # Configuration Django
│   ├── urls.py            # URLs principales
│   └── asgi.py            # Config ASGI + WebSocket
├── navettes/
│   ├── models.py          # Modèles (User, Navette, Trajet, Arrêt...)
│   ├── views.py           # Vues (Dashboard, API, CRUD)
│   ├── forms.py           # Formulaires
│   ├── urls.py            # URLs de l'application
│   ├── admin.py           # Interface admin
│   ├── consumers.py       # WebSocket (temps réel)
│   └── routing.py         # Routage WebSocket
├── templates/
│   ├── base.html          # Template de base
│   ├── navettes/
│   │   ├── dashboard.html
│   │   ├── carte.html     # Carte temps réel
│   │   ├── liste_navettes.html
│   │   ├── detail_navette.html
│   │   ├── horaires.html
│   │   └── ...
│   └── registration/
│       └── login.html
├── static/
├── requirements.txt
└── seed.py               # Données de démonstration
```

---

## 🚀 Installation

### 1. Cloner / créer le projet

```bash
mkdir navette_project && cd navette_project
# Copier tous les fichiers ici
```

### 2. Environnement virtuel

```bash
python -m venv venv
source venv/bin/activate          # Linux/Mac
# ou
venv\Scripts\activate             # Windows
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Initialiser Django

```bash
python manage.py makemigrations navettes
python manage.py migrate
```

### 5. Peupler la base (données de démo)

```bash
python manage.py shell < seed.py
```

### 6. Lancer le serveur

```bash
# Avec Daphne (WebSocket activé)
pip install daphne
daphne -p 8000 config.asgi:application

# Ou simple (sans WebSocket)
python manage.py runserver
```

### 7. Accéder à l'application

- 🌐 Application : http://localhost:8000
- 🔑 Admin Django : http://localhost:8000/admin
- Login : **admin** / **admin123**

---

## 🔑 Fonctionnalités

| Feature | Description |
|---|---|
| 🗺 Carte temps réel | Suivi GPS des navettes avec Leaflet + WebSocket |
| 📊 Dashboard | Statistiques en temps réel |
| 🚌 Gestion navettes | CRUD complet avec changement de statut |
| 🛣 Gestion trajets | Itinéraires, arrêts, horaires |
| 🔔 Notifications | Alertes retard, changement trajet |
| 👤 Authentification | Rôles Admin / Étudiant |
| 🔌 WebSocket | Mise à jour positions toutes les 2 secondes |
| 📡 API REST | `/api/positions/` pour données JSON |

---

## 🏛 Architecture

```
Navigateur ←─WebSocket──→ Django Channels (consumers.py)
                                    │
           ←─HTTP Polling──→ Django Views (views.py)
                                    │
                              PostgreSQL / SQLite
```

---

## 🔧 Technologies

- **Backend** : Django 4.2 + Django Channels
- **Temps réel** : WebSocket (channels) + polling fallback
- **Frontend** : Django Templates + Bootstrap 5
- **Carte** : Leaflet.js + OpenStreetMap
- **BDD** : SQLite (dev) → PostgreSQL (prod)

---

## 🌐 Déploiement (Production)

1. Changer `DEBUG = False` dans settings.py
2. Configurer PostgreSQL
3. Configurer Redis pour Channel Layers
4. Utiliser Daphne + Nginx + Gunicorn

---

## 📊 Modèles de données

```
User ──────────────── Navette
                         │
                      Trajet ──── TrajetArret ──── Arrêt
                         │
                      Horaire
                         
Notification ──────── Navette
```
