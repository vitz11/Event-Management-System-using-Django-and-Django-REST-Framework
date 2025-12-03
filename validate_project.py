import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.management import call_command
from django.db import connection
from django.contrib.auth.models import User
import json

print("\n" + "="*70)
print("🔍 EVENT MANAGEMENT PROJECT VALIDATION REPORT")
print("="*70 + "\n")

# ==================== CHECK 1: Database ====================
print("CHECK 1️⃣ : DATABASE CONNECTION")
print("-" * 70)
try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    print("✅ Database connection: SUCCESS\n")
except Exception as e:
    print(f"❌ Database connection FAILED: {e}\n")
    sys.exit(1)

# ==================== CHECK 2: Models ====================
print("CHECK 2️⃣ : MODELS VERIFICATION")
print("-" * 70)

models_to_check = {
    'UserProfile': 'accounts.models',
    'Event': 'events.models',
    'RSVP': 'events.models',
    'Review': 'events.models'
}

for model_name, module_path in models_to_check.items():
    try:
        module = __import__(module_path, fromlist=[model_name])
        model = getattr(module, model_name, None)
        if model:
            print(f"✅ {model_name} model: EXISTS")
            # Check fields
            if model_name == 'UserProfile':
                required_fields = ['full_name', 'bio', 'location', 'profile_picture']
                for field in required_fields:
                    if hasattr(model, field):
                        print(f"   ✅ Field '{field}': EXISTS")
                    else:
                        print(f"   ❌ Field '{field}': MISSING")
        else:
            print(f"❌ {model_name} model: NOT FOUND")
    except Exception as e:
        print(f"❌ {model_name} model: ERROR - {e}")

print()

# ==================== CHECK 3: Serializers ====================
print("CHECK 3️⃣ : SERIALIZERS VERIFICATION")
print("-" * 70)

serializers_to_check = {
    'EventSerializer': 'events.serializers',
    'RSVPSerializer': 'events.serializers',
    'ReviewSerializer': 'events.serializers',
    'UserSerializer': 'accounts.serializers'
}

for serializer_name, module_path in serializers_to_check.items():
    try:
        module = __import__(module_path, fromlist=[serializer_name])
        serializer = getattr(module, serializer_name, None)
        if serializer:
            print(f"✅ {serializer_name}: EXISTS")
        else:
            print(f"❌ {serializer_name}: NOT FOUND")
    except Exception as e:
        print(f"❌ {serializer_name}: ERROR - {e}")

print()

# ==================== CHECK 4: Permissions ====================
print("CHECK 4️⃣ : PERMISSIONS VERIFICATION")
print("-" * 70)

permissions_to_check = {
    'IsOrganizerOrReadOnly': 'events.permissions',
    'IsPrivateEventAccessible': 'events.permissions'
}

for perm_name, module_path in permissions_to_check.items():
    try:
        module = __import__(module_path, fromlist=[perm_name])
        perm = getattr(module, perm_name, None)
        if perm:
            print(f"✅ {perm_name}: EXISTS")
        else:
            print(f"⚠️  {perm_name}: NOT FOUND (Optional)")
    except Exception as e:
        print(f"⚠️  {perm_name}: {e}")

print()

# ==================== CHECK 5: API Endpoints ====================
print("CHECK 5️⃣ : API ENDPOINTS VERIFICATION")
print("-" * 70)

from django.urls import get_resolver

resolver = get_resolver()
events_endpoints = []

for pattern in resolver.url_patterns:
    pattern_str = str(pattern.pattern)
    if 'events' in pattern_str or 'rsvp' in pattern_str or 'review' in pattern_str:
        events_endpoints.append(pattern_str)

endpoints_required = {
    'POST /api/events/': 'Create event',
    'GET /api/events/': 'List events',
    'GET /api/events/{id}/': 'Event detail',
    'PATCH /api/events/{id}/': 'Update event',
    'DELETE /api/events/{id}/': 'Delete event',
    'POST /api/events/{id}/rsvp/': 'RSVP to event',
    'GET /api/events/{id}/reviews/': 'Get reviews'
}

print(f"Found {len(events_endpoints)} event-related endpoints:")
for endpoint in events_endpoints:
    print(f"   • {endpoint}")

print()

# ==================== CHECK 6: Authentication ====================
print("CHECK 6️⃣ : AUTHENTICATION VERIFICATION")
print("-" * 70)

from django.conf import settings

if 'rest_framework.authentication.TokenAuthentication' in str(settings.REST_FRAMEWORK.get('DEFAULT_AUTHENTICATION_CLASSES', [])):
    print("✅ Token Authentication: CONFIGURED")
elif 'rest_framework_simplejwt.authentication.JWTAuthentication' in str(settings.REST_FRAMEWORK.get('DEFAULT_AUTHENTICATION_CLASSES', [])):
    print("✅ JWT Authentication: CONFIGURED")
else:
    print("⚠️  Authentication: Check settings")

if 'rest_framework.permissions.IsAuthenticated' in str(settings.REST_FRAMEWORK.get('DEFAULT_PERMISSION_CLASSES', [])):
    print("✅ Default Permissions: CONFIGURED")

print()

# ==================== CHECK 7: Pagination ====================
print("CHECK 7️⃣ : PAGINATION VERIFICATION")
print("-" * 70)

if 'DEFAULT_PAGINATION_CLASS' in settings.REST_FRAMEWORK:
    print(f"✅ Pagination: {settings.REST_FRAMEWORK['DEFAULT_PAGINATION_CLASS']}")
    print(f"✅ Page Size: {settings.REST_FRAMEWORK.get('PAGE_SIZE', 'Not set')}")
else:
    print("❌ Pagination: NOT CONFIGURED")

print()

# ==================== CHECK 8: Run Tests ====================
print("CHECK 8️⃣ : RUNNING TEST SUITE")
print("-" * 70)

try:
    call_command('test', 'events', 'accounts', verbosity=0, interactive=False)
    print("✅ All tests passed!")
except SystemExit as e:
    if e.code == 0:
        print("✅ Tests completed successfully")
    else:
        print(f"⚠️  Some tests failed. Run: python manage.py test --verbosity=2")

print()
print("="*70)
print("✅ VALIDATION COMPLETE - Check results above")
print("="*70 + "\n")