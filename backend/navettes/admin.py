from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Navette, Trajet, Arret, TrajetArret, Notification, Horaire, ParentProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'get_full_name', 'email', 'role', 'current_navette', 'is_active']
    list_filter = ['role', 'is_active']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Informations supplémentaires', {'fields': ('role', 'telephone', 'photo', 'current_navette')}),
    )


class TrajetArretInline(admin.TabularInline):
    model = TrajetArret
    extra = 1
    fields = ['arret', 'ordre', 'heure_passage']


@admin.register(Navette)
class NavetteAdmin(admin.ModelAdmin):
    list_display = ['immatriculation', 'modele', 'statut', 'trajet', 'capacite', 'vitesse_kmh', 'derniere_mise_a_jour']
    list_filter = ['statut', 'trajet']
    search_fields = ['immatriculation', 'modele']
    list_editable = ['statut']
    readonly_fields = ['derniere_mise_a_jour', 'created_at']

    fieldsets = (
        ('Informations', {'fields': ('immatriculation', 'modele', 'capacite', 'conducteur')}),
        ('Service', {'fields': ('statut', 'trajet')}),
        ('Position GPS', {'fields': ('latitude', 'longitude', 'vitesse_kmh', 'cap', 'derniere_mise_a_jour')}),
    )


@admin.register(Trajet)
class TrajetAdmin(admin.ModelAdmin):
    list_display = ['nom', 'duree_estimee', 'distance_km', 'actif']
    list_filter = ['actif']
    search_fields = ['nom']
    inlines = [TrajetArretInline]


@admin.register(Arret)
class ArretAdmin(admin.ModelAdmin):
    list_display = ['nom', 'latitude', 'longitude', 'actif']
    list_filter = ['actif']
    search_fields = ['nom']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['titre', 'type_notification', 'navette', 'lu', 'created_at']
    list_filter = ['type_notification', 'lu']
    search_fields = ['titre', 'message']
    actions = ['marquer_comme_lu']

    def marquer_comme_lu(self, request, queryset):
        queryset.update(lu=True)
        self.message_user(request, f"{queryset.count()} notification(s) marquée(s) comme lue(s).")
    marquer_comme_lu.short_description = 'Marquer comme lu'


@admin.register(Horaire)
class HoraireAdmin(admin.ModelAdmin):
    list_display = ['trajet', 'navette', 'jour', 'heure_depart', 'actif']
    list_filter = ['jour', 'actif', 'trajet']


@admin.register(ParentProfile)
class ParentProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'verified']
    list_filter = ['verified']
    filter_horizontal = ['children']
    fieldsets = (
        (None, {'fields': ('user', 'verified')}),
        ('Enfants', {'fields': ('children',)}),
    )
