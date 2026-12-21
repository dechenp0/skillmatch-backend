from .models import CVDocument, Education, Experience, ProfileSkill
from .serializers import (
    CVDocumentSerializer,
    CVUploadSerializer,
    EducationSerializer,
    ExperienceSerializer,
    ProfileSkillSerializer,
)
from .utils import extract_text_from_pdf, save_user_skills_from_text
from .cv_parser import parse_cv_text


def save_education_and_experience(user, cv, text):
    """Parse CV text and replace this CV's education/experience rows with fresh parsed data."""
    parsed = parse_cv_text(text)

    # Remove old parsed rows for this CV, then save the new ones.
    Education.objects.filter(cv=cv).delete()
    Experience.objects.filter(cv=cv).delete()

    for item in parsed["education"]:
        Education.objects.create(user=user, cv=cv, **item)

    for item in parsed["experiences"]:
        Experience.objects.create(user=user, cv=cv, **item)
