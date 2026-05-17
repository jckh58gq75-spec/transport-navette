from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Carte temps réel
    path('carte/', views.carte, name='carte'),
    path('api/positions/', views.api_positions, name='api_positions'),
    path('api/simuler/', views.api_simuler_mouvement, name='api_simuler'),

    # Navettes
    path('navettes/', views.liste_navettes, name='liste_navettes'),
    path('navettes/ajouter/', views.ajouter_navette, name='ajouter_navette'),
    path('navettes/<int:pk>/', views.detail_navette, name='detail_navette'),
    path('navettes/<int:pk>/modifier/', views.modifier_navette, name='modifier_navette'),
    path('navettes/<int:pk>/supprimer/', views.supprimer_navette, name='supprimer_navette'),
    path('navettes/<int:pk>/statut/', views.changer_statut_navette, name='changer_statut'),

    # Trajets
    path('trajets/', views.liste_trajets, name='liste_trajets'),
    path('trajets/ajouter/', views.ajouter_trajet, name='ajouter_trajet'),
    path('trajets/<int:pk>/', views.detail_trajet, name='detail_trajet'),
    path('trajets/<int:pk>/modifier/', views.modifier_trajet, name='modifier_trajet'),

    # Arrêts
    path('arrets/', views.liste_arrets, name='liste_arrets'),
    path('arrets/ajouter/', views.ajouter_arret, name='ajouter_arret'),

    # Horaires
    path('horaires/', views.horaires, name='horaires'),

    # Notifications
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:pk>/lu/', views.marquer_lu, name='marquer_lu'),
    path('api/notification/', views.envoyer_notification, name='envoyer_notification'),

    # Stats
    path('statistiques/', views.statistiques, name='statistiques'),

    # Parent
    path('parent/dashboard/', views.parent_dashboard, name='parent_dashboard'),
    path('etudiant/dashboard/', views.etudiant_dashboard, name='etudiant_dashboard'),
    path('chauffeur/dashboard/', views.chauffeur_dashboard, name='chauffeur_dashboard'),

    # Admin Management
    path('admin-users/', views.admin_users_dashboard, name='admin_users_dashboard'),
    path('admin-users/<int:user_id>/approve/', views.admin_approve_user, name='admin_approve_user'),
    path('admin-users/<int:user_id>/reject/', views.admin_reject_user, name='admin_reject_user'),
    path('admin-users/link-child/', views.admin_link_child, name='admin_link_child'),
    path('admin-users/<int:parent_id>/unlink-child/<int:child_id>/', views.admin_unlink_child, name='admin_unlink_child'),
    path('admin-users/assign-shuttle/', views.admin_assign_shuttle, name='admin_assign_shuttle'),
    path('admin-users/assign-driver/', views.admin_assign_driver, name='admin_assign_driver'),
    path('admin-users/create-trajet/', views.admin_create_trajet, name='admin_create_trajet'),
    path('admin-users/create-user/', views.admin_create_user, name='admin_create_user'),
    path('admin-users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin-users/<int:user_id>/toggle-status/', views.admin_toggle_user_status, name='admin_toggle_user_status'),
]
