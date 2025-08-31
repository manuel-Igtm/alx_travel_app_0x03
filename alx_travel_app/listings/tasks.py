from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

@shared_task
def send_booking_confirmation_email(user_email, booking_id):
    subject = "Booking Confirmation"
    message = f"Your booking with ID {booking_id} has been confirmed. Thank you for choosing ALX Travel!"
    from_email = settings.EMAIL_HOST_USER or "noreply@alxtravel.com"
    recipient_list = [user_email]

    send_mail(subject, message, from_email, recipient_list)
    return f"Booking confirmation email sent to {user_email}"
