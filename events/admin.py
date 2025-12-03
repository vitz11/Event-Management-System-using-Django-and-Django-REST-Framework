# events/admin.py

from django.contrib import admin
from .models import Event, RSVP, Review


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'organizer', 'location', 'start_time', 'end_time', 'is_public', 'created_at']
    search_fields = ['title', 'description', 'location', 'organizer__username']
    list_filter = ['is_public', 'start_time', 'created_at']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['invited_users']
    
    fieldsets = (
        ('Event Information', {
            'fields': ('title', 'description', 'organizer')
        }),
        ('Event Details', {
            'fields': ('location', 'start_time', 'end_time')
        }),
        ('Privacy Settings', {
            'fields': ('is_public', 'invited_users')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('organizer')


@admin.register(RSVP)
class RSVPAdmin(admin.ModelAdmin):
    list_display = ['event', 'user', 'status', 'created_at']
    search_fields = ['event__title', 'user__username']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('event', 'user')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['event', 'user', 'rating', 'created_at']
    search_fields = ['event__title', 'user__username', 'comment']
    list_filter = ['rating', 'created_at']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Review Information', {
            'fields': ('event', 'user', 'rating')
        }),
        ('Review Content', {
            'fields': ('comment',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('event', 'user')