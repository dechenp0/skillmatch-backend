from django.conf import settings
from django.core.mail import send_mail

from .models import EmailOTP, UserProfile


def get_or_create_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def send_otp_email(user, email, purpose):
    """Create an OTP and send it to the given email. Returns the OTP object."""
    otp = EmailOTP.create_otp(user=user, email=email, purpose=purpose, minutes=10)

    if purpose == EmailOTP.Purpose.REGISTER:
        subject = "Verify your MatchYourSkills account"
        action = "complete your registration"
    else:
        subject = "Confirm your new email address"
        action = "confirm your email change"

    message = (
        f"Hello {user.first_name or 'there'},\n\n"
        f"Your verification code to {action} is: {otp.code}\n\n"
        f"This code expires in 10 minutes.\n\n"
        f"If you did not request this, you can ignore this email."
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
    return otp
