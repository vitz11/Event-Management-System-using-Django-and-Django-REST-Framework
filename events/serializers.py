# events/serializers.py

from rest_framework import serializers
from django.contrib.auth.models import User
from django.utils import timezone
from .models import Event, RSVP, Review


class EventOrganizerSerializer(serializers.ModelSerializer):
    """Serializer for event organizer info"""
    profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile']

    def get_profile(self, obj):
        if hasattr(obj, 'profile'):
            from accounts.serializers import UserProfileSerializer
            return UserProfileSerializer(obj.profile).data
        return None


class RSVPSerializer(serializers.ModelSerializer):
    """Serializer for RSVP model"""
    user_details = EventOrganizerSerializer(source='user', read_only=True)

    class Meta:
        model = RSVP
        fields = ['id', 'event', 'user', 'user_details', 'status', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate_status(self, value):
        """Validate status choices"""
        valid_statuses = ['going', 'maybe', 'not_going']
        if value not in valid_statuses:
            raise serializers.ValidationError(
                f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        return value


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for Review model"""
    user_details = EventOrganizerSerializer(source='user', read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'event', 'user', 'user_details', 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate_rating(self, value):
        """Validate rating is between 1 and 5"""
        if not isinstance(value, int) or value < 1 or value > 5:
            raise serializers.ValidationError(
                "Rating must be an integer between 1 and 5."
            )
        return value


class EventListSerializer(serializers.ModelSerializer):
    """Serializer for listing events"""
    organizer = EventOrganizerSerializer(read_only=True)
    rsvp_count = serializers.SerializerMethodField()
    going_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    user_rsvp_status = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'organizer', 'location',
            'start_time', 'end_time', 'is_public', 'created_at', 'updated_at',
            'rsvp_count', 'going_count', 'average_rating', 'user_rsvp_status'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_rsvp_count(self, obj):
        return obj.rsvp_count

    def get_going_count(self, obj):
        return obj.going_count

    def get_average_rating(self, obj):
        return obj.average_rating

    def get_user_rsvp_status(self, obj):
        """Get current user's RSVP status for this event"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                rsvp = RSVP.objects.get(event=obj, user=request.user)
                return rsvp.status
            except RSVP.DoesNotExist:
                return None
        return None


class EventDetailSerializer(serializers.ModelSerializer):
    """Serializer for event detail view"""
    organizer = EventOrganizerSerializer(read_only=True)
    rsvps = RSVPSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    invited_users = EventOrganizerSerializer(many=True, read_only=True)
    rsvp_count = serializers.SerializerMethodField()
    going_count = serializers.SerializerMethodField()
    maybe_count = serializers.SerializerMethodField()
    not_going_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    user_rsvp_status = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'organizer', 'location',
            'start_time', 'end_time', 'is_public', 'invited_users',
            'created_at', 'updated_at', 'rsvps', 'reviews',
            'rsvp_count', 'going_count', 'maybe_count', 'not_going_count',
            'average_rating', 'user_rsvp_status'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_rsvp_count(self, obj):
        return obj.rsvp_count

    def get_going_count(self, obj):
        return obj.going_count

    def get_maybe_count(self, obj):
        return obj.maybe_count

    def get_not_going_count(self, obj):
        return obj.not_going_count

    def get_average_rating(self, obj):
        return obj.average_rating

    def get_user_rsvp_status(self, obj):
        """Get current user's RSVP status"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                rsvp = RSVP.objects.get(event=obj, user=request.user)
                return rsvp.status
            except RSVP.DoesNotExist:
                return None
        return None


class EventCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating events"""

    class Meta:
        model = Event
        fields = [
            'title', 'description', 'location',
            'start_time', 'end_time', 'is_public', 'invited_users'
        ]

    def validate(self, data):
        """Validate event times"""
        if data.get('end_time') and data.get('start_time'):
            if data['end_time'] <= data['start_time']:
                raise serializers.ValidationError({
                    'end_time': 'End time must be after start time.'
                })
        return data

    def create(self, validated_data):
        """Create event with current user as organizer"""
        request = self.context.get('request')
        validated_data['organizer'] = request.user
        return super().create(validated_data)