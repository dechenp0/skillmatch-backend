from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CVDocument, Education, Experience, ProfileSkill, Skill
from .serializers import (
    CVDocumentSerializer,
    EducationSerializer,
    ExperienceInputSerializer,
    ExperienceSerializer,
    ProfileSaveSerializer,
    ProfileSkillSerializer,
    SkillNameSerializer,
)


def get_latest_cv(user):
    # Latest uploaded CV for this user (any status).
    return CVDocument.objects.filter(user=user).order_by("-uploaded_at").first()


def get_profile_payload(user):
    cv = get_latest_cv(user)
    skills = ProfileSkill.objects.filter(user=user).select_related("skill")
    education = Education.objects.filter(user=user, cv=cv) if cv else Education.objects.none()
    experiences = Experience.objects.filter(user=user, cv=cv) if cv else Experience.objects.none()
    return {
        "cv": CVDocumentSerializer(cv).data if cv else None,
        "skills": ProfileSkillSerializer(skills, many=True).data,
        "education": EducationSerializer(education, many=True).data,
        "experiences": ExperienceSerializer(experiences, many=True).data,
    }


def save_profile_data(user, validated_data):
    """Save edited skills/education/experience for the user."""
    cv = get_latest_cv(user)

    # --- Skills ---
    desired_names = []
    seen = set()
    for item in validated_data.get("skills", []):
        name = item["name"].strip()
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        desired_names.append(name)

    # Match existing Skill by name case-insensitively, or create a new one.
    desired_skill_ids = []
    for name in desired_names:
        skill = Skill.objects.filter(name__iexact=name).first()
        if not skill:
            # Also try aliases (simple check).
            skill = Skill.objects.filter(aliases__icontains=name).first()
        if not skill:
            skill = Skill.objects.create(name=name, aliases=[])
        # Keep existing source if already linked; new ones are manual.
        ProfileSkill.objects.get_or_create(
            user=user, skill=skill, defaults={"source": ProfileSkill.Source.MANUAL}
        )
        desired_skill_ids.append(skill.id)

    # Remove skills the user removed.
    ProfileSkill.objects.filter(user=user).exclude(skill_id__in=desired_skill_ids).delete()

    # --- Education ---
    # Replace education rows for this CV with the edited ones.
    if cv:
        Education.objects.filter(user=user, cv=cv).delete()
        for item in validated_data.get("education", []):
            Education.objects.create(user=user, cv=cv, **item)

    # --- Experience ---
    if cv:
        Experience.objects.filter(user=user, cv=cv).delete()
        for item in validated_data.get("experiences", []):
            # Make sure projects never count as employment time.
            if item.get("kind") == Experience.Kind.PROJECT:
                item["duration_months"] = None
            Experience.objects.create(user=user, cv=cv, **item)

    return cv


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Only the logged-in user's own profile.
        return Response(get_profile_payload(request.user))

    def put(self, request):
        serializer = ProfileSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        save_profile_data(request.user, serializer.validated_data)
        return Response(get_profile_payload(request.user))


@method_decorator(csrf_protect, name="dispatch")
class ProfileConfirmView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Save any edits sent with confirm, then mark CV as confirmed.
        serializer = ProfileSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cv = save_profile_data(request.user, serializer.validated_data)

        if not cv:
            return Response({"detail": "No CV found. Please upload a CV first."}, status=status.HTTP_400_BAD_REQUEST)

        cv.status = CVDocument.Status.CONFIRMED
        cv.save(update_fields=["status"])

        payload = get_profile_payload(request.user)
        payload["message"] = "Profile confirmed."
        return Response(payload)
