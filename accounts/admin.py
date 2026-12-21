from django.contrib import admin

from .models import CVDocument, Education, EmailOTP, Experience, ProfileSkill, Skill, UserProfile


@admin.register(CVDocument)
class CVDocumentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "user", "status", "size", "uploaded_at")
    list_filter = ("status",)
    search_fields = ("original_name", "user__email")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name", "aliases")
    search_fields = ("name",)


@admin.register(ProfileSkill)
class ProfileSkillAdmin(admin.ModelAdmin):
    list_display = ("user", "skill", "source")
    list_filter = ("source",)
    search_fields = ("user__email", "skill__name")


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("user", "level", "degree", "institution", "year")
    list_filter = ("level",)
    search_fields = ("degree", "institution", "user__email")


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("user", "kind", "title", "organization", "duration_months")
    list_filter = ("kind",)
    search_fields = ("title", "organization", "user__email")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "email_verified")
    list_filter = ("email_verified",)


@admin.register(EmailOTP)
class EmailOTPAdmin(admin.ModelAdmin):
    list_display = ("user", "email", "purpose", "is_used", "expires_at", "created_at")
    list_filter = ("purpose", "is_used")
    search_fields = ("email", "user__email")
