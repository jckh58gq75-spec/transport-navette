"""navettes/consumers.py — WebSocket temps réel"""
import json
import asyncio
import random
import math
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone


class NavetteConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_name = 'navettes_live'
        await self.channel_layer.group_add(self.room_name, self.channel_name)
        await self.accept()
        # Démarrer la boucle de simulation
        self.simulation_task = asyncio.create_task(self.simuler_boucle())

    async def disconnect(self, close_code):
        if hasattr(self, 'simulation_task'):
            self.simulation_task.cancel()
        await self.channel_layer.group_discard(self.room_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        action = data.get('action')
        if action == 'ping':
            await self.send(text_data=json.dumps({'type': 'pong', 'time': timezone.now().isoformat()}))

    async def navette_update(self, event):
        await self.send(text_data=json.dumps(event['data']))

    async def simuler_boucle(self):
        """Envoie des mises à jour de position toutes les 2 secondes."""
        while True:
            try:
                navettes_data = await self.get_navettes_data()
                await self.channel_layer.group_send(
                    self.room_name,
                    {'type': 'navette_update', 'data': {'type': 'positions', 'navettes': navettes_data}}
                )
                await asyncio.sleep(2)
            except asyncio.CancelledError:
                break
            except Exception as e:
                await asyncio.sleep(5)

    @database_sync_to_async
    def get_navettes_data(self):
        from .models import Navette
        navettes = Navette.objects.filter(statut='en_service').select_related('trajet')
        result = []
        for n in navettes:
            # Simulation du mouvement
            n.vitesse_kmh = random.uniform(25, 55)
            n.cap = (n.cap + random.uniform(-10, 10)) % 360
            delta_lat = (n.vitesse_kmh / 3600) * math.cos(math.radians(n.cap)) * 0.003
            delta_lng = (n.vitesse_kmh / 3600) * math.sin(math.radians(n.cap)) * 0.003
            n.latitude = round(n.latitude + delta_lat, 6)
            n.longitude = round(n.longitude + delta_lng, 6)
            n.save(update_fields=['latitude', 'longitude', 'vitesse_kmh', 'cap', 'derniere_mise_a_jour'])
            result.append({
                'id': n.id,
                'immatriculation': n.immatriculation,
                'lat': n.latitude,
                'lng': n.longitude,
                'vitesse': round(n.vitesse_kmh, 1),
                'cap': round(n.cap, 1),
                'trajet': n.trajet.nom if n.trajet else 'N/A',
                'capacite': n.capacite,
            })
        return result
