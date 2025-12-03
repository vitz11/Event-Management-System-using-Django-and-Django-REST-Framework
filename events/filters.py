# events/filters.py

import django_filters
from django.db.models import Q
from .models import Event, RSVP, Review


class EventFilter(django_filters.FilterSet):
    """
    Custom filter for Event model.
    Allows filtering by:
    - title (search)
    - location (search)
    - organizer
    - is_public
    - start_time (range)
    - end_time (range)
    """
    title = django_filters.CharFilter(
        field_name='title',
        lookup_expr='icontains',
        label='Search by title'
    )
    location = django_filters.CharFilter(
        field_name='location',
        lookup_expr='icontains',
        label='Search by location'
    )
    organizer = django_filters.CharFilter(
        field_name='organizer__username',
        lookup_expr='icontains',
        label='Filter by organizer username'
    )
    is_public = django_filters.BooleanFilter(
        field_name='is_public',
        label='Public events only'
    )
    start_time = django_filters.DateTimeFromToRangeFilter(
        field_name='start_time',
        label='Start time range'
    )
    end_time = django_filters.DateTimeFromToRangeFilter(
        field_name='end_time',
        label='End time range'
    )
    ordering = django_filters.OrderingFilter(
        fields=(
            ('start_time', 'start_time'),
            ('-start_time', 'start_time_desc'),
            ('created_at', 'created_at'),
            ('-created_at', 'created_at_desc'),
            ('title', 'title'),
        ),
        label='Order by'
    )

    class Meta:
        model = Event
        fields = ['title', 'location', 'organizer', 'is_public', 'start_time', 'end_time']


class RSVPFilter(django_filters.FilterSet):
    """Filter for RSVP model"""
    event = django_filters.NumberFilter(field_name='event__id')
    status = django_filters.ChoiceFilter(
        choices=RSVP.STATUS_CHOICES
    )

    class Meta:
        model = RSVP
        fields = ['event', 'user', 'status']


class ReviewFilter(django_filters.FilterSet):
    """Filter for Review model"""
    event = django_filters.NumberFilter(field_name='event__id')
    rating = django_filters.RangeFilter(field_name='rating')

    class Meta:
        model = Review
        fields = ['event', 'user', 'rating']