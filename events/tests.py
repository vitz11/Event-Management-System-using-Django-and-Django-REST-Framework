# events/tests.py

from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from .models import Event, RSVP, Review


class EventModelTest(TestCase):
    """Test Event model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            organizer=self.user,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
    
    def test_event_creation(self):
        """Test event is created successfully"""
        self.assertEqual(self.event.title, 'Test Event')
        self.assertEqual(self.event.organizer, self.user)
        self.assertTrue(self.event.is_public)
    
    def test_event_str(self):
        """Test event string representation"""
        self.assertEqual(str(self.event), 'Test Event')
    
    def test_is_upcoming(self):
        """Test is_upcoming property"""
        self.assertTrue(self.event.is_upcoming)
    
    def test_is_past(self):
        """Test is_past property"""
        self.assertFalse(self.event.is_past)
    
    def test_rsvp_count(self):
        """Test RSVP count property"""
        RSVP.objects.create(
            event=self.event,
            user=self.user,
            status='going'
        )
        self.assertEqual(self.event.rsvp_count, 1)
    
    def test_going_count(self):
        """Test going_count property"""
        RSVP.objects.create(
            event=self.event,
            user=self.user,
            status='going'
        )
        self.assertEqual(self.event.going_count, 1)
    
    def test_event_validation_end_time_before_start(self):
        """Test event validation fails when end_time is before start_time"""
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            event = Event(
                title='Invalid Event',
                description='Test',
                organizer=self.user,
                location='Test Location',
                start_time=timezone.now() + timedelta(days=2),
                end_time=timezone.now() + timedelta(days=1),
                is_public=True
            )
            event.full_clean()


class RSVPModelTest(TestCase):
    """Test RSVP model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            organizer=self.user,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        
        self.rsvp = RSVP.objects.create(
            event=self.event,
            user=self.user,
            status='going'
        )
    
    def test_rsvp_creation(self):
        """Test RSVP is created successfully"""
        self.assertEqual(self.rsvp.event, self.event)
        self.assertEqual(self.rsvp.user, self.user)
        self.assertEqual(self.rsvp.status, 'going')
    
    def test_rsvp_unique_constraint(self):
        """Test user can't RSVP twice to same event"""
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            RSVP.objects.create(
                event=self.event,
                user=self.user,
                status='maybe'
            )
    
    def test_rsvp_str(self):
        """Test RSVP string representation"""
        expected = f"{self.user.username} - {self.event.title} (going)"
        self.assertEqual(str(self.rsvp), expected)
    
    def test_rsvp_status_choices(self):
        """Test RSVP status choices"""
        rsvp_maybe = RSVP.objects.create(
            event=self.event,
            user=User.objects.create_user(username='user2', email='user2@test.com'),
            status='maybe'
        )
        self.assertEqual(rsvp_maybe.status, 'maybe')


class ReviewModelTest(TestCase):
    """Test Review model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create a past event
        self.past_event = Event.objects.create(
            title='Past Event',
            description='Test Description',
            organizer=self.user,
            location='Test Location',
            start_time=timezone.now() - timedelta(days=2),
            end_time=timezone.now() - timedelta(days=1),
            is_public=True
        )
    
    def test_review_creation(self):
        """Test review is created successfully"""
        review = Review.objects.create(
            event=self.past_event,
            user=self.user,
            rating=5,
            comment='Great event!'
        )
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, 'Great event!')
    
    def test_review_unique_constraint(self):
        """Test user can only review an event once"""
        from django.db import IntegrityError
        Review.objects.create(
            event=self.past_event,
            user=self.user,
            rating=5,
            comment='Great event!'
        )
        with self.assertRaises(IntegrityError):
            Review.objects.create(
                event=self.past_event,
                user=self.user,
                rating=4,
                comment='Good event!'
            )
    
    def test_review_rating_validation(self):
        """Test review rating must be between 1 and 5"""
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            review = Review(
                event=self.past_event,
                user=self.user,
                rating=6,
                comment='Invalid rating'
            )
            review.full_clean()
    
    def test_review_str(self):
        """Test review string representation"""
        review = Review.objects.create(
            event=self.past_event,
            user=self.user,
            rating=5,
            comment='Great event!'
        )
        expected = f"{self.user.username} - {self.past_event.title} (5/5)"
        self.assertEqual(str(review), expected)


class EventAPITest(APITestCase):
    """Test Event API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        
        # Create users
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        
        # Create event
        self.event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            organizer=self.user1,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
    
    def test_list_events_unauthenticated(self):
        """Test listing events without authentication"""
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_create_event_authenticated(self):
        """Test creating event with authentication"""
        self.client.force_authenticate(user=self.user1)
        
        data = {
            'title': 'New Event',
            'description': 'New Description',
            'location': 'New Location',
            'start_time': (timezone.now() + timedelta(days=2)).isoformat(),
            'end_time': (timezone.now() + timedelta(days=2, hours=2)).isoformat(),
            'is_public': True
        }
        
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Event.objects.count(), 2)
    
    def test_create_event_unauthenticated(self):
        """Test creating event without authentication fails"""
        data = {
            'title': 'New Event',
            'description': 'New Description',
            'location': 'New Location',
            'start_time': (timezone.now() + timedelta(days=2)).isoformat(),
            'end_time': (timezone.now() + timedelta(days=2, hours=2)).isoformat(),
            'is_public': True
        }
        
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_update_event_as_organizer(self):
        """Test organizer can update event"""
        self.client.force_authenticate(user=self.user1)
        
        data = {'title': 'Updated Event Title'}
        response = self.client.patch(
            f'/api/events/{self.event.id}/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, 'Updated Event Title')
    
    def test_update_event_as_non_organizer(self):
        """Test non-organizer cannot update event"""
        self.client.force_authenticate(user=self.user2)
        
        data = {'title': 'Updated Event Title'}
        response = self.client.patch(
            f'/api/events/{self.event.id}/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_delete_event_as_organizer(self):
        """Test organizer can delete event"""
        self.client.force_authenticate(user=self.user1)
        
        response = self.client.delete(f'/api/events/{self.event.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Event.objects.count(), 0)
    
    def test_delete_event_as_non_organizer(self):
        """Test non-organizer cannot delete event"""
        self.client.force_authenticate(user=self.user2)
        
        response = self.client.delete(f'/api/events/{self.event.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Event.objects.count(), 1)


class RSVPAPITest(APITestCase):
    """Test RSVP API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        
        self.event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            organizer=self.user1,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
    
    def test_rsvp_to_event(self):
        """Test user can RSVP to an event"""
        self.client.force_authenticate(user=self.user2)
        
        data = {'status': 'going'}
        response = self.client.post(
            f'/api/events/{self.event.id}/rsvp/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(RSVP.objects.count(), 1)
        rsvp = RSVP.objects.first()
        self.assertEqual(rsvp.user, self.user2)
        self.assertEqual(rsvp.status, 'going')
    
    def test_update_rsvp_status(self):
        """Test user can update RSVP status"""
        RSVP.objects.create(
            event=self.event,
            user=self.user2,
            status='going'
        )
        
        self.client.force_authenticate(user=self.user2)
        
        data = {'status': 'maybe'}
        response = self.client.patch(
            f'/api/events/{self.event.id}/update_rsvp/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rsvp = RSVP.objects.get(event=self.event, user=self.user2)
        self.assertEqual(rsvp.status, 'maybe')
    
    def test_get_event_rsvps(self):
        """Test getting RSVPs for an event"""
        RSVP.objects.create(
            event=self.event,
            user=self.user2,
            status='going'
        )
        
        response = self.client.get(f'/api/events/{self.event.id}/rsvps/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data), 0)
    
    def test_get_my_rsvps(self):
        """Test user can get their RSVPs"""
        RSVP.objects.create(
            event=self.event,
            user=self.user2,
            status='going'
        )
        
        self.client.force_authenticate(user=self.user2)
        response = self.client.get('/api/events/my_rsvps/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ReviewAPITest(APITestCase):
    """Test Review API endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        
        # Create a past event
        self.past_event = Event.objects.create(
            title='Past Event',
            description='Test Description',
            organizer=self.user1,
            location='Test Location',
            start_time=timezone.now() - timedelta(days=2),
            end_time=timezone.now() - timedelta(days=1),
            is_public=True
        )
    
    def test_add_review_to_past_event(self):
        """Test user can add review to past event"""
        self.client.force_authenticate(user=self.user2)
        
        data = {
            'rating': 5,
            'comment': 'Great event!'
        }
        
        response = self.client.post(
            f'/api/events/{self.past_event.id}/add_review/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)
    
    def test_cannot_review_upcoming_event(self):
        """Test user cannot review upcoming event"""
        upcoming_event = Event.objects.create(
            title='Upcoming Event',
            description='Test',
            organizer=self.user1,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        
        self.client.force_authenticate(user=self.user2)
        
        data = {
            'rating': 5,
            'comment': 'Great event!'
        }
        
        response = self.client.post(
            f'/api/events/{upcoming_event.id}/add_review/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_cannot_review_twice(self):
        """Test user cannot review same event twice"""
        Review.objects.create(
            event=self.past_event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        
        self.client.force_authenticate(user=self.user2)
        
        data = {
            'rating': 4,
            'comment': 'Good event!'
        }
        
        response = self.client.post(
            f'/api/events/{self.past_event.id}/add_review/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_get_event_reviews(self):
        """Test getting reviews for an event"""
        Review.objects.create(
            event=self.past_event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        
        response = self.client.get(f'/api/events/{self.past_event.id}/reviews/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)  # <-- change 'reviews' to 'results'
    
    def test_list_all_reviews(self):
        """Test listing all reviews"""
        Review.objects.create(
            event=self.past_event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        
        response = self.client.get('/api/reviews/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class EventFilterTest(APITestCase):
    """Test Event filtering"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.user = User.objects.create_user(
            username='organizer',
            email='org@example.com',
            password='pass123'
        )
        
        self.public_event = Event.objects.create(
            title='Public Event',
            description='Public',
            organizer=self.user,
            location='Location 1',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        
        self.private_event = Event.objects.create(
            title='Private Event',
            description='Private',
            organizer=self.user,
            location='Location 2',
            start_time=timezone.now() + timedelta(days=2),
            end_time=timezone.now() + timedelta(days=2, hours=2),
            is_public=False
        )
    
    def test_filter_by_title(self):
        """Test filtering events by title"""
        response = self.client.get('/api/events/?title=Public')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_filter_by_location(self):
        """Test filtering events by location"""
        response = self.client.get('/api/events/?location=Location%201')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_filter_public_events(self):
        """Test filtering public events"""
        response = self.client.get('/api/events/?is_public=true')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)


class EventViewsTest(APITestCase):
    """Test custom Event views"""
    
    def setUp(self):
        self.client = APIClient()
        
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@example.com',
            password='pass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='pass123'
        )
        
        self.event1 = Event.objects.create(
            title='Event 1',
            description='Test',
            organizer=self.user1,
            location='Location 1',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )
        
        self.event2 = Event.objects.create(
            title='Event 2',
            description='Test',
            organizer=self.user1,
            location='Location 2',
            start_time=timezone.now() + timedelta(days=2),
            end_time=timezone.now() + timedelta(days=2, hours=2),
            is_public=True
        )
    
    def test_get_my_events(self):
        """Test getting events organized by current user"""
        self.client.force_authenticate(user=self.user1)
        
        response = self.client.get('/api/events/my_events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)
    
    def test_get_my_events_no_auth(self):
        """Test getting my_events requires authentication"""
        response = self.client.get('/api/events/my_events/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_retrieve_event_detail(self):
        """Test retrieving event detail"""
        response = self.client.get(f'/api/events/{self.event1.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Event 1')