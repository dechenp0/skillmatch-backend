from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CVDocument, Education, EmailOTP, Experience, ProfileSkill
from .otp_service import get_or_create_profile, send_otp_email
from .serializers import (
    AccountUpdateSerializer,
    ChangePasswordSerializer,
    CVDocumentSerializer,
    CVUploadSerializer,
    EducationSerializer,
    EmailChangeRequestSerializer,
    EmailChangeVerifySerializer,
    ExperienceSerializer,
    LoginSerializer,
    ProfileSkillSerializer,
    RegisterSerializer,
    ResendOTPSerializer,
    UserSerializer,
    VerifyOTPSerializer,
)
from .utils import extract_text_from_pdf, save_user_skills_from_text
from .parse_service import save_education_and_experience


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """The frontend calls this once so the browser receives the csrftoken cookie."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []  # CSRF is enforced by csrf_protect above

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)  # returns 400 with field errors
        data = serializer.validated_data
        email = data["email"].lower()

        # If an unverified account already exists for this email, update it and resend OTP.
        user = User.objects.filter(username__iexact=email).first()
        if user and not user.is_active:
            user.email = email
            user.first_name = data["name"]
            user.set_password(data["password"])
            user.save()
        else:
            # Create a new account as inactive until the email OTP is verified.
            user = User.objects.create_user(
                username=email,
                email=email,
                first_name=data["name"],
                password=data["password"],
                is_active=False,
            )

        get_or_create_profile(user)
        send_otp_email(user, email, EmailOTP.Purpose.REGISTER)

        return Response(
            {"detail": "OTP sent to your email. Please verify to complete registration.", "email": email},
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect, name="dispatch")
class VerifyOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        code = serializer.validated_data["code"]

        user = User.objects.filter(username__iexact=email).first()
        if not user:
            return Response({"detail": "Invalid email or code."}, status=status.HTTP_400_BAD_REQUEST)

        otp = (
            EmailOTP.objects.filter(
                user=user, email=email, purpose=EmailOTP.Purpose.REGISTER, is_used=False
            )
            .order_by("-created_at")
            .first()
        )
        if not otp or otp.is_expired() or otp.code != code:
            if otp and not otp.is_expired():
                otp.attempts += 1
                otp.save(update_fields=["attempts"])
            return Response({"detail": "Invalid or expired OTP code."}, status=status.HTTP_400_BAD_REQUEST)

        otp.is_used = True
        otp.save(update_fields=["is_used"])

        user.is_active = True
        user.save(update_fields=["is_active"])
        profile = get_or_create_profile(user)
        profile.email_verified = True
        profile.save(update_fields=["email_verified"])

        login(request, user)
        return Response(UserSerializer(user, context={"request": request}).data)


@method_decorator(csrf_protect, name="dispatch")
class ResendOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ResendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        purpose = serializer.validated_data["purpose"]

        user = User.objects.filter(username__iexact=email).first()
        if not user:
            return Response({"detail": "No account found for this email."}, status=status.HTTP_400_BAD_REQUEST)

        if purpose == EmailOTP.Purpose.REGISTER:
            if user.is_active:
                return Response({"detail": "This account is already verified. Please log in."}, status=status.HTTP_400_BAD_REQUEST)
            send_otp_email(user, email, EmailOTP.Purpose.REGISTER)
        else:
            return Response({"detail": "Use the profile settings to change your email."}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"detail": "A new OTP was sent to your email."})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = authenticate(request, username=data["email"].lower(), password=data["password"])
        if user is None:
            # Give a clear message if account exists but is not verified yet.
            existing = User.objects.filter(username__iexact=data["email"].lower(), is_active=False).first()
            if existing:
                return Response(
                    {"detail": "Please verify your email first. Check your OTP code.", "needs_verification": True},
                    status=status.HTTP_403_FORBIDDEN,
                )
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        login(request, user)
        if not data["remember"]:
            request.session.set_expiry(0)  # session ends when the browser closes
        return Response(UserSerializer(user, context={"request": request}).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]  # SessionAuthentication also checks CSRF here

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Returns the logged-in user. Used by the frontend to protect the dashboard."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        get_or_create_profile(request.user)
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        # Update basic account info (name).
        serializer = AccountUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.first_name = serializer.validated_data["name"]
        request.user.save(update_fields=["first_name"])
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["old_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        # Keep the user logged in after password change.
        login(request, request.user)
        return Response({"detail": "Password updated."})


class EmailChangeRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = EmailChangeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_email = serializer.validated_data["new_email"].lower()
        send_otp_email(request.user, new_email, EmailOTP.Purpose.EMAIL_CHANGE)
        return Response({"detail": "OTP sent to the new email address.", "new_email": new_email})


class EmailChangeVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = EmailChangeVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_email = serializer.validated_data["new_email"].lower()
        code = serializer.validated_data["code"]

        otp = (
            EmailOTP.objects.filter(
                user=request.user, email=new_email, purpose=EmailOTP.Purpose.EMAIL_CHANGE, is_used=False
            )
            .order_by("-created_at")
            .first()
        )
        if not otp or otp.is_expired() or otp.code != code:
            return Response({"detail": "Invalid or expired OTP code."}, status=status.HTTP_400_BAD_REQUEST)

        # Make sure email is still free.
        if User.objects.filter(username__iexact=new_email).exclude(pk=request.user.pk).exists():
            return Response({"detail": "An account with this email already exists."}, status=status.HTTP_400_BAD_REQUEST)

        otp.is_used = True
        otp.save(update_fields=["is_used"])

        request.user.email = new_email
        request.user.username = new_email
        request.user.save(update_fields=["email", "username"])
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ProfilePhotoView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request):
        photo = request.FILES.get("photo")
        if not photo:
            return Response({"detail": "Please select an image file."}, status=status.HTTP_400_BAD_REQUEST)
        if not photo.content_type in ("image/jpeg", "image/png", "image/webp"):
            return Response({"detail": "Only JPG, PNG, or WEBP images are allowed."}, status=status.HTTP_400_BAD_REQUEST)
        if photo.size > 2 * 1024 * 1024:
            return Response({"detail": "Image is too large. Maximum size is 2 MB."}, status=status.HTTP_400_BAD_REQUEST)

        profile = get_or_create_profile(request.user)
        profile.photo = photo
        profile.save(update_fields=["photo"])
        return Response(UserSerializer(request.user, context={"request": request}).data)


@method_decorator(csrf_protect, name="dispatch")
class CVUploadView(APIView):
    permission_classes = [IsAuthenticated]
    # MultiPartParser lets this endpoint accept a file upload (multipart/form-data).
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = CVUploadSerializer(data=request.data, context={"request": request})
        # This runs the file checks (type, size, real PDF header).
        serializer.is_valid(raise_exception=True)
        cv = serializer.save()

        # Read the saved PDF from disk and pull out the text.
        text, error = extract_text_from_pdf(cv.file.path)
        if error:
            cv.status = CVDocument.Status.FAILED
            cv.extracted_text = ""
            cv.save(update_fields=["status", "extracted_text"])
            # Return a clear, separate error message for the frontend.
            return Response(
                {"detail": error, "status": cv.status, "id": cv.id},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Text was found successfully.
        cv.extracted_text = text
        cv.status = CVDocument.Status.EXTRACTED
        cv.save(update_fields=["extracted_text", "status"])

        # Stage 2: find skills in the extracted text and save them for this user.
        save_user_skills_from_text(request.user, text)

        # Stage 3: parse education and experience from the text and save them.
        save_education_and_experience(request.user, cv, text)

        data = CVDocumentSerializer(cv).data
        data["skills"] = ProfileSkillSerializer(
            ProfileSkill.objects.filter(user=request.user).select_related("skill"), many=True
        ).data
        data["education"] = EducationSerializer(
            Education.objects.filter(cv=cv), many=True
        ).data
        data["experiences"] = ExperienceSerializer(
            Experience.objects.filter(cv=cv), many=True
        ).data
        return Response(data, status=status.HTTP_201_CREATED)


class CVListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Only return CVs that belong to the logged-in user.
        cvs = CVDocument.objects.filter(user=request.user)
        return Response(CVDocumentSerializer(cvs, many=True).data)
