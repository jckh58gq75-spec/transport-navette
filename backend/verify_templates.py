import os
import sys
import django
from django.template import loader
from django.conf import settings
from django.apps import apps

sys.path.insert(0, os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

templates = set()
for d in settings.TEMPLATES[0]['DIRS']:
    d = str(d)
    if os.path.isdir(d):
        for root, _, files in os.walk(d):
            for f in files:
                if f.endswith('.html'):
                    templates.add(os.path.relpath(os.path.join(root, f), d).replace('\\', '/'))

for app in apps.get_app_configs():
    app_templates = os.path.join(app.path, 'templates')
    if os.path.isdir(app_templates):
        for root, _, files in os.walk(app_templates):
            for f in files:
                if f.endswith('.html'):
                    templates.add(os.path.relpath(os.path.join(root, f), app_templates).replace('\\', '/'))

print('Found', len(templates), 'templates')
for tpl in sorted(templates):
    loader.get_template(tpl)
print('All templates compiled successfully')
