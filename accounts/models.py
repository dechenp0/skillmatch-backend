import uuid
from datetime import timedelta
import random

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone

# CV files are stored in a private folder (no public URL), so other people cannot download them.
private_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def cv_upload_path(instance, filename):
    # Save the file with a random UUID name. The real name is stored in original_name only.
    return f"cvs/user_{instance.user_id}/{uuid.uuid4().hex}.pdf"


class CVDocument(models.Model):
    # Status shows what stage the CV is in.
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        EXTRACTED = "extracted", "Extracted"
        FAILED = "failed", "Failed"
        CONFIRMED = "confirmed", "Confirmed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cvs")
    file = models.FileField(upload_to=cv_upload_path, storage=private_storage)
    original_name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    extracted_text = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.original_name} ({self.status})"


class Skill(models.Model):
    # Canonical skill name shown in the app (e.g. "JavaScript").
    name = models.CharField(max_length=100, unique=True)
    # Other names people write for the same skill (e.g. ["JS", "Java Script"]).
    aliases = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class ProfileSkill(models.Model):
    # Where this skill came from.
    class Source(models.TextChoices):
        CV = "cv", "CV"
        MANUAL = "manual", "Manual"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="profile_skills")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.CV)

    class Meta:
        # Same skill should not be saved twice for the same user.
        unique_together = ("user", "skill")
        ordering = ["skill__name"]

    def __str__(self):
        return f"{self.user_id} - {self.skill.name} ({self.source})"


class Education(models.Model):
    # Education level detected from the CV text.
    class Level(models.TextChoices):
        PLUS_TWO = "plus2", "Plus Two (+2)"
        DIPLOMA = "diploma", "Diploma"
        BACHELOR = "bachelor", "Bachelor"
        MASTER = "master", "Master"
        OTHER = "other", "Other"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="educations")
    cv = models.ForeignKey(CVDocument, on_delete=models.CASCADE, related_name="educations")
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.OTHER)
    degree = models.CharField(max_length=255, blank=True)
    institution = models.CharField(max_length=255, blank=True)
    year = models.CharField(max_length=50, blank=True)
    raw_text = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_level_display()} - {self.degree or self.institution}"


class Experience(models.Model):
    # Three kinds are kept separate. Only internship/job count as employment time.
    class Kind(models.TextChoices):
        PROJECT = "project", "Project"
        INTERNSHIP = "internship", "Internship"
        JOB = "job", "Job"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="experiences")
    cv = models.ForeignKey(CVDocument, on_delete=models.CASCADE, related_name="experiences")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=255, blank=True)
    organization = models.CharField(max_length=255, blank=True)
    start_date = models.CharField(max_length=50, blank=True)
    end_date = models.CharField(max_length=50, blank=True)
    # Duration in months. For projects this stays None (projects are not employment time).
    duration_months = models.PositiveIntegerField(null=True, blank=True)
    raw_text = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_kind_display()} - {self.title}"


def profile_photo_path(instance, filename):
    # Store profile photos by user id.
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"profile_photos/user_{instance.user_id}.{ext}"


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    photo = models.ImageField(upload_to=profile_photo_path, blank=True, null=True)
    email_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile: {self.user_id}"


class EmailOTP(models.Model):
    class Purpose(models.TextChoices):
        REGISTER = "register", "Register"
        EMAIL_CHANGE = "email_change", "Email change"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_otps")
    email = models.EmailField()  # the email the OTP was sent to
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def is_expired(self):
        return timezone.now() > self.expires_at

    @staticmethod
    def generate_code():
        # 6-digit numeric OTP.
        return f"{random.randint(100000, 999999)}"

    @classmethod
    def create_otp(cls, user, email, purpose, minutes=10):
        # Invalidate old unused OTPs for same purpose/email.
        cls.objects.filter(user=user, purpose=purpose, is_used=False).update(is_used=True)
        return cls.objects.create(
            user=user,
            email=email,
            code=cls.generate_code(),
            purpose=purpose,
            expires_at=timezone.now() + timedelta(minutes=minutes),
        )
