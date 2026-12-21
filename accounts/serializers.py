from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import CVDocument, Education, Experience, ProfileSkill, Skill, UserProfile


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        value = value.lower()
        # Allow re-register only if previous account exists but is not active (not verified yet).
        existing = User.objects.filter(username__iexact=value).first()
        if existing and existing.is_active:
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_password(self, value):
        # Uses Django's built-in rules (minimum length, not too common, not all numbers)
        validate_password(value)
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    remember = serializers.BooleanField(required=False, default=False)


class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="first_name")
    photo = serializers.SerializerMethodField()
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "name", "photo", "email_verified"]

    def get_photo(self, obj):
        profile = getattr(obj, "profile", None)
        if profile and profile.photo:
            request = self.context.get("request")
            url = profile.photo.url
            return request.build_absolute_uri(url) if request else url
        return None

    def get_email_verified(self, obj):
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.email_verified)


class VerifyOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=6, min_length=6)


class ResendOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    purpose = serializers.ChoiceField(choices=["register", "email_change"])


# This serializer checks the uploaded CV file and creates the CV record.
class CVUploadSerializer(serializers.ModelSerializer):
    # Make the file required and return a clear message when it is missing.
    file = serializers.FileField(required=True, error_messages={"required": "Please select a PDF file to upload."})

    class Meta:
        model = CVDocument
        fields = ["id", "file", "original_name", "size", "extracted_text", "status", "uploaded_at"]
        # These fields are filled by the server, not by the user.
        read_only_fields = ["id", "original_name", "size", "extracted_text", "status", "uploaded_at"]

    def validate_file(self, uploaded_file):
        name = uploaded_file.name or ""
        size = uploaded_file.size or 0

        # 1) Only allow PDF files (by extension).
        if not name.lower().endswith(".pdf"):
            raise serializers.ValidationError("Only PDF files are allowed. Please upload a .pdf file.")

        # 2) Limit the file size to 5 MB.
        max_bytes = 5 * 1024 * 1024
        if size > max_bytes:
            raise serializers.ValidationError("This file is too large. The maximum size is 5 MB.")

        # 3) Check the real file header. A real PDF starts with "%PDF-".
        header = uploaded_file.read(5)
        uploaded_file.seek(0)  # move back to the start so Django can save the file later
        if header != b"%PDF-":
            raise serializers.ValidationError("This does not look like a real PDF file. Please upload a valid PDF.")

        return uploaded_file

    def create(self, validated_data):
        uploaded_file = validated_data["file"]
        # Save the original file name and size, and link the CV to the logged-in user.
        return CVDocument.objects.create(
            user=self.context["request"].user,
            file=uploaded_file,
            original_name=uploaded_file.name,
            size=uploaded_file.size,
            status=CVDocument.Status.UPLOADED,
        )


# This serializer is used to show the CV and its extracted text back to the frontend.
class CVDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CVDocument
        fields = ["id", "original_name", "size", "extracted_text", "status", "uploaded_at"]


# Shows a user's saved skills (used after upload / for profile display).
class ProfileSkillSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = ProfileSkill
        fields = ["id", "name", "source"]


class EducationSerializer(serializers.ModelSerializer):
    level_display = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Education
        fields = ["id", "level", "level_display", "degree", "institution", "year", "raw_text"]
        read_only_fields = ["id"]


class ExperienceSerializer(serializers.ModelSerializer):
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)

    class Meta:
        model = Experience
        fields = [
            "id", "kind", "kind_display", "title", "organization",
            "start_date", "end_date", "duration_months", "raw_text",
        ]
        read_only_fields = ["id"]


# --- Serializers used when the user edits/saves their profile (Stage 4) ---

class SkillNameSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)

    def validate_name(self, value):
        value = " ".join(value.strip().split())
        if not value:
            raise serializers.ValidationError("Skill name cannot be empty.")
        return value


class EducationInputSerializer(serializers.Serializer):
    level = serializers.ChoiceField(choices=Education.Level.choices, default=Education.Level.OTHER)
    degree = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    institution = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    year = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")


class ExperienceInputSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=Experience.Kind.choices)
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    organization = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    start_date = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    end_date = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    duration_months = serializers.IntegerField(required=False, allow_null=True, min_value=0)


class ProfileSaveSerializer(serializers.Serializer):
    skills = SkillNameSerializer(many=True, required=False, default=list)
    education = EducationInputSerializer(many=True, required=False, default=list)
    experiences = ExperienceInputSerializer(many=True, required=False, default=list)


# --- Account settings serializers ---

class AccountUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value, self.context.get("user"))
        return value


class EmailChangeRequestSerializer(serializers.Serializer):
    new_email = serializers.EmailField()

    def validate_new_email(self, value):
        value = value.lower()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value


class EmailChangeVerifySerializer(serializers.Serializer):
    new_email = serializers.EmailField()
    code = serializers.CharField(max_length=6, min_length=6)
