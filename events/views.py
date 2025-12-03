# events/views.py

from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import Event, RSVP, Review
from .serializers import (
    EventListSerializer, EventDetailSerializer, EventCreateUpdateSerializer,
    RSVPSerializer, ReviewSerializer
)
from .permissions import (
    IsOrganizerOrReadOnly, IsPrivateEventAccessible,
    CanCreateRSVP, CanReviewEvent
)
from .filters import EventFilter, RSVPFilter, ReviewFilter


class EventPagination(PageNumberPagination):
    """Custom pagination for events"""
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class EventViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Event model.
    Provides CRUD operations for events.
    """
    queryset = Event.objects.all()
    permission_classes = [IsOrganizerOrReadOnly, IsPrivateEventAccessible]
    pagination_class = EventPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = EventFilter
    search_fields = ['title', 'description', 'location', 'organizer__username']
    ordering_fields = ['start_time', 'created_at', 'title']
    ordering = ['-start_time']

    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'retrieve':
            return EventDetailSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return EventCreateUpdateSerializer
        return EventListSerializer

    def get_queryset(self):
        """Filter queryset based on user permissions"""
        user = self.request.user
        
        if not user.is_authenticated:
            # Non-authenticated users see only public events
            return Event.objects.filter(is_public=True)
        
        # Authenticated users see:
        # 1. All public events
        # 2. Their own events (public and private)
        # 3. Private events they're invited to
        return Event.objects.filter(
            Q(is_public=True) |
            Q(organizer=user) |
            Q(invited_users=user)
        ).distinct()

    def perform_create(self, serializer):
        """Create event with current user as organizer"""
        serializer.save(organizer=self.request.user)

    def perform_update(self, serializer):
        """Update event"""
        serializer.save()

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_events(self, request):
        """Get events organized by current user"""
        events = Event.objects.filter(organizer=request.user)
        page = self.paginate_queryset(events)
        
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_rsvps(self, request):
        """Get RSVPs created by current user"""
        rsvps = RSVP.objects.filter(user=request.user).select_related('event')
        events = [rsvp.event for rsvp in rsvps]
        
        page = self.paginate_queryset(events)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def reviews(self, request, pk=None):
        """Get all reviews for an event"""
        event = self.get_object()
        reviews = event.reviews.all()
        
        page = self.paginate_queryset(reviews)
        if page is not None:
            serializer = ReviewSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def rsvps(self, request, pk=None):
        """Get all RSVPs for an event"""
        event = self.get_object()
        rsvps = event.rsvps.all()
        
        page = self.paginate_queryset(rsvps)
        if page is not None:
            serializer = RSVPSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = RSVPSerializer(rsvps, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def rsvp(self, request, pk=None):
        """RSVP to an event"""
        event = self.get_object()
        status_choice = request.data.get('status', 'going')

        # Check if user is organizer
        if event.organizer == request.user:
            return Response(
                {'error': 'You cannot RSVP to your own event'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get or create RSVP
        rsvp, created = RSVP.objects.get_or_create(
            event=event,
            user=request.user,
            defaults={'status': status_choice}
        )

        if not created:
            rsvp.status = status_choice
            rsvp.save()

        serializer = RSVPSerializer(rsvp)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def update_rsvp(self, request, pk=None):
        """Update RSVP status for an event"""
        event = self.get_object()
        status_choice = request.data.get('status')

        if not status_choice:
            return Response(
                {'error': 'Status is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            rsvp = RSVP.objects.get(event=event, user=request.user)
            rsvp.status = status_choice
            rsvp.save()
            serializer = RSVPSerializer(rsvp)
            return Response(serializer.data)
        except RSVP.DoesNotExist:
            return Response(
                {'error': 'You have not RSVPed to this event'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['delete'], permission_classes=[IsAuthenticated])
    def delete_rsvp(self, request, pk=None):
        """Delete RSVP for an event"""
        event = self.get_object()

        try:
            rsvp = RSVP.objects.get(event=event, user=request.user)
            rsvp.delete()
            return Response(
                {'message': 'RSVP deleted successfully'},
                status=status.HTTP_204_NO_CONTENT
            )
        except RSVP.DoesNotExist:
            return Response(
                {'error': 'You have not RSVPed to this event'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def add_review(self, request, pk=None):
        """Add a review to an event"""
        event = self.get_object()

        # Check if event has ended
        if event.end_time > timezone.now():
            return Response(
                {'error': 'You can only review events that have ended'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if user already reviewed
        if Review.objects.filter(event=event, user=request.user).exists():
            return Response(
                {'error': 'You have already reviewed this event'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(event=event, user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RSVPViewSet(viewsets.ModelViewSet):
    """
    ViewSet for RSVP model.
    Read-only viewset for listing RSVPs.
    """
    queryset = RSVP.objects.all()
    serializer_class = RSVPSerializer
    permission_classes = [AllowAny]
    pagination_class = EventPagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = RSVPFilter
    ordering_fields = ['created_at', 'status']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filter RSVPs based on user"""
        user = self.request.user
        if user.is_authenticated:
            return RSVP.objects.all()
        # Non-authenticated users can see RSVPs only for public events
        return RSVP.objects.filter(event__is_public=True)


class ReviewViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Review model.
    Allows users to view and create reviews.
    """
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [AllowAny]
    pagination_class = EventPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = ReviewFilter
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filter reviews based on user"""
        user = self.request.user
        if user.is_authenticated:
            return Review.objects.all()
        # Non-authenticated users can see reviews only for public events
        return Review.objects.filter(event__is_public=True)