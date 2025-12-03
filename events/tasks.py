# events/tasks.py

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Event, RSVP


@shared_task
def send_event_update_email(event_id, action, recipient_email):
    """
    Send email notification for event updates
    Args:
        event_id: ID of the event
        action: 'created', 'updated', or 'cancelled'
        recipient_email: Email address of recipient
    """
    try:
        event = Event.objects.get(id=event_id)
        
        if action == 'created':
            subject = f'New Event Created: {event.title}'
            message = f'''
            Hello,
            
            A new event has been created:
            
            Title: {event.title}
            Location: {event.location}
            Start Time: {event.start_time}
            End Time: {event.end_time}
            
            Description:
            {event.description}
            
            Best regards,
            Event Management Team
            '''
        elif action == 'updated':
            subject = f'Event Updated: {event.title}'
            message = f'''
            Hello,
            
            An event you RSVP'd to has been updated:
            
            Title: {event.title}
            Location: {event.location}
            Start Time: {event.start_time}
            End Time: {event.end_time}
            
            Description:
            {event.description}
            
            Please check the event details for more information.
            
            Best regards,
            Event Management Team
            '''
        elif action == 'cancelled':
            subject = f'Event Cancelled: {event.title}'
            message = f'''
            Hello,
            
            Unfortunately, the following event has been cancelled:
            
            Title: {event.title}
            Location: {event.location}
            Originally Scheduled: {event.start_time}
            
            We apologize for any inconvenience.
            
            Best regards,
            Event Management Team
            '''
        else:
            return
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@eventmanagement.com',
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        
        return f'Email sent to {recipient_email}'
        
    except Event.DoesNotExist:
        return f'Event with id {event_id} not found'
    except Exception as e:
        return f'Error sending email: {str(e)}'


@shared_task
def send_rsvp_confirmation_email(rsvp_id, recipient_email):
    """
    Send RSVP confirmation email
    Args:
        rsvp_id: ID of the RSVP
        recipient_email: Email address of recipient
    """
    try:
        rsvp = RSVP.objects.select_related('event').get(id=rsvp_id)
        event = rsvp.event
        
        status_text = {
            'going': 'confirmed your attendance',
            'maybe': 'marked as maybe attending',
            'not_going': 'declined'
        }
        
        subject = f'RSVP Confirmation: {event.title}'
        message = f'''
        Hello,
        
        You have {status_text.get(rsvp.status, 'RSVP\'d')} for the following event:
        
        Title: {event.title}
        Location: {event.location}
        Start Time: {event.start_time}
        End Time: {event.end_time}
        
        Your RSVP Status: {rsvp.get_status_display()}
        
        Event Description:
        {event.description}
        
        We look forward to seeing you!
        
        Best regards,
        Event Management Team
        '''
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@eventmanagement.com',
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        
        return f'RSVP confirmation sent to {recipient_email}'
        
    except RSVP.DoesNotExist:
        return f'RSVP with id {rsvp_id} not found'
    except Exception as e:
        return f'Error sending email: {str(e)}'


@shared_task
def send_event_reminder(event_id):
    """
    Send reminder emails to all users who RSVP'd 'going' to an event
    This can be scheduled to run 24 hours before event starts
    """
    try:
        event = Event.objects.get(id=event_id)
        
        # Get all users who are going
        going_rsvps = RSVP.objects.filter(event=event, status='going').select_related('user')
        
        subject = f'Reminder: {event.title} starts tomorrow!'
        
        for rsvp in going_rsvps:
            message = f'''
            Hello {rsvp.user.username},
            
            This is a reminder that you RSVP'd to the following event:
            
            Title: {event.title}
            Location: {event.location}
            Start Time: {event.start_time}
            End Time: {event.end_time}
            
            We look forward to seeing you there!
            
            Best regards,
            Event Management Team
            '''
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@eventmanagement.com',
                recipient_list=[rsvp.user.email],
                fail_silently=True,
            )
        
        return f'Reminders sent to {going_rsvps.count()} users'
        
    except Event.DoesNotExist:
        return f'Event with id {event_id} not found'
    except Exception as e:
        return f'Error sending reminders: {str(e)}'