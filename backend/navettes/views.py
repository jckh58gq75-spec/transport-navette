from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q, Avg
from django.views.decorators.http import require_POST
import json
import random
import math

from .models import Navette, Trajet, Arret, User, Notification, Horaire, TrajetArret, ParentProfile
from .forms import NavetteForm, TrajetForm, ArretForm, HoraireForm, RegisterForm


def is_admin(user):
    return user.is_authenticated and user.is_admin()


# ─── AUTH ──────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        # Redirect based on role
        if request.user.role == 'parent':
            return redirect('parent_dashboard')
        if request.user.role == 'etudiant':
            return redirect('etudiant_dashboard')
        if request.user.role == 'chauffeur':
            return redirect('chauffeur_dashboard')
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            if not user.is_active:
                messages.error(request, 'Votre compte doit être activé par un administrateur avant connexion.')
                return render(request, 'registration/login.html')
            if user.role == 'parent':
                profile = getattr(user, 'parent_profile', None)
                if not profile or not profile.verified:
                    messages.error(request, 'Votre compte parent doit être vérifié par un administrateur avant connexion.')
                    return render(request, 'registration/login.html')
            login(request, user)
            messages.success(request, f'Bienvenue, {user.get_full_name() or user.username} !')
            # Role‑based redirect
            if user.role == 'parent':
                return redirect('parent_dashboard')
            if user.role == 'etudiant':
                return redirect('etudiant_dashboard')
            if user.role == 'chauffeur':
                return redirect('chauffeur_dashboard')
            return redirect('dashboard')
        messages.error(request, 'Identifiants incorrects.')
    return render(request, 'registration/login.html')


def register_view(request):
    if request.user.is_authenticated:
        if request.user.role == 'parent':
            return redirect('parent_dashboard')
        if request.user.role == 'etudiant':
            return redirect('etudiant_dashboard')
        if request.user.role == 'chauffeur':
            return redirect('chauffeur_dashboard')
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.is_active = False  # Wait for admin approval
        user.save()
        messages.success(request, 'Compte créé avec succès ! Un administrateur doit valider votre compte avant la connexion.')
        return redirect('login')
    return render(request, 'registration/register.html', {'form': form})

# ─── DASHBOARDS ────────────────────────────────────────────────────────────────

def etudiant_dashboard(request):
    if not request.user.is_authenticated or request.user.role != 'etudiant':
        return redirect('login')
    navette = request.user.current_navette
    if navette:
        navette.assigned_horaires = Horaire.objects.filter(navette=navette, actif=True).select_related('trajet')
    context = {'navette': navette}
    return render(request, 'navettes/etudiant_dashboard.html', context)

def chauffeur_dashboard(request):
    if not request.user.is_authenticated or request.user.role != 'chauffeur':
        return redirect('login')
    navettes = Navette.objects.filter(conducteur=request.user)
    
    # Attacher les étudiants assignés et les horaires à chaque navette
    for navette in navettes:
        navette.assigned_students = User.objects.filter(role='etudiant', current_navette=navette)
        navette.assigned_horaires = Horaire.objects.filter(navette=navette, actif=True).select_related('trajet')
        
    context = {'navettes': navettes}
    return render(request, 'navettes/chauffeur_dashboard.html', context)



def logout_view(request):
    logout(request)
    return redirect('login')


# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    if request.user.role == 'etudiant':
        return redirect('etudiant_dashboard')
    elif request.user.role == 'chauffeur':
        return redirect('chauffeur_dashboard')
    elif request.user.role == 'parent':
        return redirect('parent_dashboard')

    navettes = Navette.objects.select_related('trajet', 'conducteur').all()
    stats = {
        'total_navettes': navettes.count(),
        'en_service': navettes.filter(statut='en_service').count(),
        'hors_service': navettes.filter(statut='hors_service').count(),
        'maintenance': navettes.filter(statut='maintenance').count(),
        'total_trajets': Trajet.objects.filter(actif=True).count(),
        'total_arrets': Arret.objects.filter(actif=True).count(),
    }
    notifications = Notification.objects.filter(lu=False).order_by('-created_at')[:5]
    horaires_today = Horaire.objects.filter(actif=True).select_related('trajet', 'navette')[:10]
    return render(request, 'navettes/dashboard.html', {
        'navettes': navettes,
        'stats': stats,
        'notifications': notifications,
        'horaires': horaires_today,
    })


# ─── SUIVI EN TEMPS RÉEL ───────────────────────────────────────────────────────

@login_required
def carte(request):
    navettes = Navette.objects.filter(
        statut='en_service'
    ).select_related('trajet').all()
    trajets = Trajet.objects.filter(actif=True).prefetch_related('arrets').all()
    return render(request, 'navettes/carte.html', {
        'navettes': navettes,
        'trajets': trajets,
    })


@login_required
def api_positions(request):
    """API JSON pour positions en temps réel (polling)."""
    if request.user.role == 'chauffeur':
        nav_qs = Navette.objects.filter(Q(statut='en_service') | Q(conducteur=request.user))
    else:
        nav_qs = Navette.objects.filter(statut='en_service')
        
    navettes = nav_qs.values(
        'id', 'immatriculation', 'latitude', 'longitude',
        'vitesse_kmh', 'cap', 'statut', 'trajet__nom', 'capacite',
    )
    data = []
    for n in navettes:
        eta = None
        data.append({
            'id': n['id'],
            'immatriculation': n['immatriculation'],
            'lat': n['latitude'],
            'lng': n['longitude'],
            'vitesse': round(n['vitesse_kmh'], 1),
            'cap': n['cap'],
            'statut': n['statut'],
            'trajet': n['trajet__nom'],
            'capacite': n['capacite'],
            'eta': eta,
        })
    return JsonResponse({'navettes': data, 'timestamp': timezone.now().isoformat()})


@login_required
@require_POST
def api_simuler_mouvement(request):
    """Simule le déplacement GPS de toutes les navettes en service."""
    if request.user.role == 'chauffeur':
        navettes = Navette.objects.filter(Q(statut='en_service') | Q(conducteur=request.user))
    else:
        navettes = Navette.objects.filter(statut='en_service')
        
    updated = []
    for navette in navettes:
        # Simulation: mouvement aléatoire autour de la position
        navette.vitesse_kmh = random.uniform(20, 60)
        navette.cap = (navette.cap + random.uniform(-15, 15)) % 360
        delta_lat = (navette.vitesse_kmh / 3600) * math.cos(math.radians(navette.cap)) * 0.005
        delta_lng = (navette.vitesse_kmh / 3600) * math.sin(math.radians(navette.cap)) * 0.005
        navette.latitude = round(navette.latitude + delta_lat, 6)
        navette.longitude = round(navette.longitude + delta_lng, 6)
        navette.save(update_fields=['latitude', 'longitude', 'vitesse_kmh', 'cap', 'derniere_mise_a_jour'])
        updated.append(navette.immatriculation)
    return JsonResponse({'updated': updated, 'count': len(updated)})


# ─── NAVETTES ──────────────────────────────────────────────────────────────────

@login_required
def liste_navettes(request):
    q = request.GET.get('q', '')
    statut = request.GET.get('statut', '')
    navettes = Navette.objects.select_related('trajet', 'conducteur').all()
    if q:
        navettes = navettes.filter(
            Q(immatriculation__icontains=q) | Q(modele__icontains=q)
        )
    if statut:
        navettes = navettes.filter(statut=statut)
    return render(request, 'navettes/liste_navettes.html', {
        'navettes': navettes, 'q': q, 'statut': statut,
        'statuts': Navette.STATUTS,
    })


@login_required
def detail_navette(request, pk):
    navette = get_object_or_404(Navette, pk=pk)
    notifications = navette.notifications.order_by('-created_at')[:10]
    horaires = navette.horaires.select_related('trajet').all()
    return render(request, 'navettes/detail_navette.html', {
        'navette': navette, 'notifications': notifications, 'horaires': horaires,
    })


@login_required
@user_passes_test(is_admin)
def ajouter_navette(request):
    form = NavetteForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        navette = form.save()
        messages.success(request, f'Navette {navette.immatriculation} ajoutée.')
        return redirect('liste_navettes')
    return render(request, 'navettes/form_navette.html', {'form': form, 'titre': 'Ajouter une navette'})


@login_required
@user_passes_test(is_admin)
def modifier_navette(request, pk):
    navette = get_object_or_404(Navette, pk=pk)
    form = NavetteForm(request.POST or None, instance=navette)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Navette mise à jour.')
        return redirect('detail_navette', pk=pk)
    return render(request, 'navettes/form_navette.html', {
        'form': form, 'navette': navette, 'titre': 'Modifier la navette'
    })


@login_required
@user_passes_test(is_admin)
def supprimer_navette(request, pk):
    navette = get_object_or_404(Navette, pk=pk)
    if request.method == 'POST':
        navette.delete()
        messages.success(request, 'Navette supprimée.')
        return redirect('liste_navettes')
    return render(request, 'navettes/confirmer_suppression.html', {'objet': navette, 'type': 'navette'})


@login_required
@require_POST
def changer_statut_navette(request, pk):
    navette = get_object_or_404(Navette, pk=pk)
    if not (request.user.is_admin() or navette.conducteur == request.user):
        return JsonResponse({'success': False, 'error': 'Non autorisé'}, status=403)
    data = json.loads(request.body)
    nouveau_statut = data.get('statut')
    if nouveau_statut in dict(Navette.STATUTS):
        navette.statut = nouveau_statut
        navette.save(update_fields=['statut'])
        return JsonResponse({'success': True, 'statut': navette.get_statut_display()})
    return JsonResponse({'success': False, 'error': 'Statut invalide'}, status=400)


# ─── TRAJETS ───────────────────────────────────────────────────────────────────

@login_required
def liste_trajets(request):
    trajets = Trajet.objects.prefetch_related('arrets').annotate(
        nb_navettes=Count('navettes')
    ).filter(actif=True)
    return render(request, 'navettes/liste_trajets.html', {'trajets': trajets})


@login_required
def detail_trajet(request, pk):
    trajet = get_object_or_404(Trajet, pk=pk)
    arrets_ordonnes = TrajetArret.objects.filter(trajet=trajet).select_related('arret').order_by('ordre')
    horaires = trajet.horaires.select_related('navette').filter(actif=True)
    navettes_actives = trajet.navettes.filter(statut='en_service')
    return render(request, 'navettes/detail_trajet.html', {
        'trajet': trajet,
        'arrets_ordonnes': arrets_ordonnes,
        'horaires': horaires,
        'navettes_actives': navettes_actives,
    })


@login_required
@user_passes_test(is_admin)
def ajouter_trajet(request):
    form = TrajetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        trajet = form.save()
        messages.success(request, f'Trajet "{trajet.nom}" créé.')
        return redirect('liste_trajets')
    return render(request, 'navettes/form_trajet.html', {'form': form, 'titre': 'Créer un trajet'})


@login_required
@user_passes_test(is_admin)
def modifier_trajet(request, pk):
    trajet = get_object_or_404(Trajet, pk=pk)
    form = TrajetForm(request.POST or None, instance=trajet)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Trajet mis à jour.')
        return redirect('detail_trajet', pk=pk)
    return render(request, 'navettes/form_trajet.html', {'form': form, 'titre': 'Modifier le trajet', 'trajet': trajet})


# ─── ARRÊTS ────────────────────────────────────────────────────────────────────

@login_required
def liste_arrets(request):
    arrets = Arret.objects.filter(actif=True).annotate(nb_trajets=Count('trajets'))
    return render(request, 'navettes/liste_arrets.html', {'arrets': arrets})


@login_required
@user_passes_test(is_admin)
def ajouter_arret(request):
    form = ArretForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        arret = form.save()
        messages.success(request, f'Arrêt "{arret.nom}" ajouté.')
        return redirect('liste_arrets')
    return render(request, 'navettes/form_arret.html', {'form': form, 'titre': 'Ajouter un arrêt'})


# ─── HORAIRES ──────────────────────────────────────────────────────────────────

@login_required
def horaires(request):
    trajet_id = request.GET.get('trajet')
    jour = request.GET.get('jour')
    horaires_qs = Horaire.objects.select_related('trajet', 'navette').filter(actif=True)
    
    # Isolation des horaires par rôle
    if request.user.role == 'etudiant':
        if request.user.current_navette:
            horaires_qs = horaires_qs.filter(navette=request.user.current_navette)
        else:
            horaires_qs = horaires_qs.none()
    elif request.user.role == 'chauffeur':
        horaires_qs = horaires_qs.filter(navette__conducteur=request.user)
    elif request.user.role == 'parent':
        if hasattr(request.user, 'parent_profile'):
            children_navettes = request.user.parent_profile.children.filter(current_navette__isnull=False).values_list('current_navette', flat=True)
            horaires_qs = horaires_qs.filter(navette_id__in=children_navettes)
        else:
            horaires_qs = horaires_qs.none()
            
    if trajet_id:
        horaires_qs = horaires_qs.filter(trajet_id=trajet_id)
    if jour:
        horaires_qs = horaires_qs.filter(jour=jour)
        
    trajets = Trajet.objects.filter(actif=True)
    
    # Restreindre les filtres de trajets pour l'étudiant
    if request.user.role == 'etudiant' and request.user.current_navette and request.user.current_navette.trajet:
        trajets = trajets.filter(id=request.user.current_navette.trajet.id)
        
    return render(request, 'navettes/horaires.html', {
        'horaires': horaires_qs,
        'trajets': trajets,
        'jours': Horaire.JOURS,
        'trajet_selectionne': trajet_id,
        'jour_selectionne': jour,
    })


# ─── NOTIFICATIONS ─────────────────────────────────────────────────────────────

@login_required
def notifications(request):
    if request.user.is_admin():
        notifs = Notification.objects.all()
    elif request.user.role == 'chauffeur':
        notifs = Notification.objects.filter(
            Q(destinataires=request.user) |
            Q(navette__conducteur=request.user) |
            Q(navette__isnull=True, destinataires__isnull=True)
        ).distinct()
    elif request.user.role == 'etudiant':
        notifs = Notification.objects.filter(
            Q(destinataires=request.user) |
            Q(navette=request.user.current_navette) |
            Q(navette__isnull=True, destinataires__isnull=True)
        ).distinct()
    elif request.user.role == 'parent':
        try:
            children_navette_ids = request.user.parent_profile.children.filter(
                current_navette__isnull=False
            ).values_list('current_navette_id', flat=True)
        except Exception:
            children_navette_ids = []
        notifs = Notification.objects.filter(
            Q(destinataires=request.user) |
            Q(navette_id__in=children_navette_ids) |
            Q(navette__isnull=True, destinataires__isnull=True)
        ).distinct()
    else:
        notifs = Notification.objects.none()
        
    notifs = notifs.order_by('-created_at')[:50]
    return render(request, 'navettes/notifications.html', {'notifications': notifs})


@login_required
@require_POST
def marquer_lu(request, pk):
    notif = get_object_or_404(Notification, pk=pk)
    notif.lu = True
    notif.save()
    return JsonResponse({'success': True})


@login_required
@user_passes_test(is_admin)
@require_POST
def envoyer_notification(request):
    data = json.loads(request.body)
    notif = Notification.objects.create(
        titre=data['titre'],
        message=data['message'],
        type_notification=data.get('type', 'info'),
    )
    if data.get('navette_id'):
        notif.navette_id = data['navette_id']
        notif.save()
    return JsonResponse({'success': True, 'id': notif.id})


# ─── STATISTIQUES (admin) ──────────────────────────────────────────────────────

@login_required
@user_passes_test(is_admin)
def statistiques(request):
    total_etudiants = User.objects.filter(role='etudiant').count()
    total_parents = User.objects.filter(role='parent').count()
    total_chauffeurs = User.objects.filter(role='chauffeur').count()
    total_admins = User.objects.filter(role='admin').count()
    
    active_users = User.objects.filter(is_active=True).count()
    inactive_users = User.objects.filter(is_active=False).count()
    
    total_navettes = Navette.objects.count()
    en_service = Navette.objects.filter(statut='en_service').count()
    hors_service = Navette.objects.filter(statut='hors_service').count()
    maintenance = Navette.objects.filter(statut='maintenance').count()
    
    stats = {
        'total_etudiants': total_etudiants,
        'total_parents': total_parents,
        'total_chauffeurs': total_chauffeurs,
        'total_admins': total_admins,
        
        'active_users': active_users,
        'inactive_users': inactive_users,
        
        'total_navettes': total_navettes,
        'en_service': en_service,
        'hors_service': hors_service,
        'maintenance': maintenance,
        
        'trajets_actifs': Trajet.objects.filter(actif=True).count(),
        'total_arrets': Arret.objects.filter(actif=True).count(),
        'notifications_non_lues': Notification.objects.filter(lu=False).count(),
    }
    return render(request, 'navettes/statistiques.html', {'stats': stats})


@login_required
def parent_dashboard(request):
    # Accessible aux parents et aux admins
    if request.user.role == 'parent':
        profile = getattr(request.user, 'parent_profile', None)
        if not profile or not profile.verified:
            messages.error(request, "Votre compte parent doit être vérifié par un administrateur.")
            return redirect('login')
    elif not request.user.is_superuser:
        messages.error(request, "Accès refusé.")
        return redirect('dashboard')

    profile = getattr(request.user, 'parent_profile', None)
    children = []
    if profile:
        children = profile.children.select_related('current_navette').all()
    children_info = []
    for child in children:
        navette = getattr(child, 'current_navette', None)
        children_info.append({
            'child': child,
            'navette': navette,
        })
    return render(request, 'navettes/parent_dashboard.html', {'children_info': children_info})


# ─── GESTION UTILISATEURS (ADMIN) ──────────────────────────────────────────────

@login_required
@user_passes_test(is_admin)
def admin_users_dashboard(request):
    pending_users = User.objects.filter(is_active=False).order_by('-date_joined')
    parents = ParentProfile.objects.select_related('user').prefetch_related('children').all()
    students = User.objects.filter(role='etudiant', is_active=True).select_related('current_navette').all()
    chauffeurs = User.objects.filter(role='chauffeur', is_active=True).all()
    trajets = Trajet.objects.all()
    navettes = Navette.objects.all()
    trajet_form = TrajetForm()
    
    return render(request, 'navettes/admin_users.html', {
        'pending_users': pending_users,
        'parents': parents,
        'students': students,
        'chauffeurs': chauffeurs,
        'trajets': trajets,
        'navettes': navettes,
        'trajet_form': trajet_form,
    })


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_approve_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    user.is_active = True
    user.save()
    
    # If the user is a parent, verify their profile automatically
    if user.role == 'parent':
        profile, created = ParentProfile.objects.get_or_create(user=user)
        profile.verified = True
        profile.save()
        
    messages.success(request, f"Le compte de {user.get_full_name() or user.username} a été approuvé avec succès.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_reject_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    name = user.get_full_name() or user.username
    user.delete()
    messages.warning(request, f"La demande de création de compte pour {name} a été rejetée.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_link_child(request):
    parent_id = request.POST.get('parent_id')
    child_id = request.POST.get('child_id')
    
    parent_profile = get_object_or_404(ParentProfile, pk=parent_id)
    child = get_object_or_404(User, pk=child_id, role='etudiant')
    
    parent_profile.children.add(child)
    messages.success(request, f"L'étudiant {child.get_full_name() or child.username} a été lié au parent {parent_profile.user.get_full_name() or parent_profile.user.username}.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_unlink_child(request, parent_id, child_id):
    parent_profile = get_object_or_404(ParentProfile, pk=parent_id)
    child = get_object_or_404(User, pk=child_id, role='etudiant')
    
    parent_profile.children.remove(child)
    messages.info(request, f"L'association entre l'étudiant {child.get_full_name() or child.username} et le parent {parent_profile.user.get_full_name() or parent_profile.user.username} a été supprimée.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_assign_shuttle(request):
    student_id = request.POST.get('student_id')
    shuttle_id = request.POST.get('shuttle_id')
    
    student = get_object_or_404(User, pk=student_id, role='etudiant')
    if shuttle_id:
        shuttle = get_object_or_404(Navette, pk=shuttle_id)
        student.current_navette = shuttle
        messages.success(request, f"La navette {shuttle.immatriculation} a été assignée à l'étudiant {student.get_full_name() or student.username}.")
    else:
        student.current_navette = None
        messages.info(request, f"La navette assignée à l'étudiant {student.get_full_name() or student.username} a été retirée.")
        
    student.save()
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_assign_driver(request):
    driver_id = request.POST.get('driver_id')
    shuttle_id = request.POST.get('shuttle_id')
    
    driver = get_object_or_404(User, pk=driver_id, role='chauffeur')
    
    # Detach driver from any other navette first
    Navette.objects.filter(conducteur=driver).update(conducteur=None)
    
    if shuttle_id:
        shuttle = get_object_or_404(Navette, pk=shuttle_id)
        shuttle.conducteur = driver
        shuttle.save()
        messages.success(request, f"La navette {shuttle.immatriculation} a été assignée au chauffeur {driver.get_full_name() or driver.username}.")
    else:
        messages.info(request, f"Le chauffeur {driver.get_full_name() or driver.username} n'a plus de navette assignée.")
        
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_create_trajet(request):
    form = TrajetForm(request.POST)
    if form.is_valid():
        trajet = form.save()
        messages.success(request, f"Le trajet '{trajet.nom}' a été créé avec succès.")
    else:
        messages.error(request, "Impossible de créer le trajet. Veuillez vérifier les informations saisies.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_create_user(request):
    username = request.POST.get('username')
    email = request.POST.get('email')
    first_name = request.POST.get('first_name')
    last_name = request.POST.get('last_name')
    telephone = request.POST.get('telephone')
    role = request.POST.get('role')
    password = request.POST.get('password')
    
    if User.objects.filter(username=username).exists():
        messages.error(request, "Ce nom d'utilisateur est déjà pris.")
        return redirect('admin_users_dashboard')
        
    user = User.objects.create_user(
        username=username,
        email=email,
        first_name=first_name,
        last_name=last_name,
        telephone=telephone,
        role=role,
        password=password,
        is_active=True
    )
    
    if role == 'parent':
        profile, created = ParentProfile.objects.get_or_create(user=user)
        profile.verified = True
        profile.save()
        
    messages.success(request, f"L'utilisateur {user.get_full_name() or user.username} ({user.get_role_display()}) a été créé avec succès.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_delete_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
        return redirect('admin_users_dashboard')
        
    name = user.get_full_name() or user.username
    user.delete()
    messages.warning(request, f"L'utilisateur {name} a été supprimé définitivement.")
    return redirect('admin_users_dashboard')


@login_required
@user_passes_test(is_admin)
@require_POST
def admin_toggle_user_status(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if user == request.user:
        messages.error(request, "Vous ne pouvez pas suspendre votre propre compte.")
        return redirect('admin_users_dashboard')
        
    user.is_active = not user.is_active
    user.save()
    
    status = "activé" if user.is_active else "suspendu"
    messages.info(request, f"Le compte de {user.get_full_name() or user.username} a été {status}.")
    return redirect('admin_users_dashboard')
