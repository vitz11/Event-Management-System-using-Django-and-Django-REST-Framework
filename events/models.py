# events/models.py

from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q


class Event(models.Model):
    """
    Event model representing an event that users can RSVP to and review.
    """
    title = models.CharField(max_length=200)
    description = models.TextField()
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')
    location = models.CharField(max_length=200)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    is_public = models.BooleanField(default=True)
    invited_users = models.ManyToManyField(
        User,
        related_name='invited_events',
        blank=True,
        help_text='Users invited to this private event'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'event'
        verbose_name = 'Event'
        verbose_name_plural = 'Events'
        ordering = ['-start_time']
        indexes = [
            models.Index(fields=['organizer']),
            models.Index(fields=['is_public']),
            models.Index(fields=['start_time']),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        """Validate event data"""
        if self.end_time <= self.start_time:
            raise ValidationError({
                'end_time': 'End time must be after start time.'
            })

    def save(self, *args, **kwargs):
        """Override save to perform validations"""
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_upcoming(self):
        """Check if event is upcoming"""
        return self.start_time > timezone.now()

    @property
    def is_past(self):
        """Check if event has ended"""
        return self.end_time < timezone.now()

    @property
    def is_ongoing(self):
        """Check if event is currently happening"""
        now = timezone.now()
        return self.start_time <= now <= self.end_time

    @property
    def rsvp_count(self):
        """Get total RSVP count"""
        return self.rsvps.count()

    @property
    def going_count(self):
        """Get count of users going"""
        return self.rsvps.filter(status='going').count()

    @property
    def maybe_count(self):
        """Get count of users maybe going"""
        return self.rsvps.filter(status='maybe').count()

    @property
    def not_going_count(self):
        """Get count of users not going"""
        return self.rsvps.filter(status='not_going').count()

    @property
    def average_rating(self):
        """Get average review rating"""
        reviews = self.reviews.all()
        if not reviews.exists():
            return 0
        total_rating = sum(review.rating for review in reviews)
        return round(total_rating / reviews.count(), 2)


class RSVP(models.Model):
    """
    RSVP model for handling user responses to events.
    """
    STATUS_CHOICES = [
        ('going', 'Going'),
        ('maybe', 'Maybe'),
        ('not_going', 'Not Going'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='rsvps')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rsvps')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='going')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'rsvp'
        verbose_name = 'RSVP'
        verbose_name_plural = 'RSVPs'
        unique_together = ('event', 'user')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event', 'user']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.status})"


class Review(models.Model):
    """
    Review model for users to review events they've attended.
    """
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField()
    comment = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'review'
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'
        unique_together = ('event', 'user')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event', 'user']),
            models.Index(fields=['rating']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.rating}/5)"

    def clean(self):
        """Validate review data"""
        # Check rating is between 1 and 5
        if self.rating < 1 or self.rating > 5:
            raise ValidationError({
                'rating': 'Rating must be between 1 and 5.'
            })

        # Check if event has ended
        if self.event.end_time > timezone.now():
            raise ValidationError({
                'event': 'You can only review events that have ended.'
            })

    def save(self, *args, **kwargs):
        """Override save to perform validations"""
        self.full_clean()
        super().save(*args, **kwargs)