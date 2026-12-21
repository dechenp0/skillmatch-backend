from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts.profile_views import ProfileConfirmView, ProfileView
from accounts.views import CVUploadView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/jobs/", include("jobs.urls")),
    path("api/cv/upload/", CVUploadView.as_view()),
    path("api/profile/", ProfileView.as_view()),
    path("api/profile/confirm/", ProfileConfirmView.as_view()),
]

# Serve uploaded profile photos during development.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
