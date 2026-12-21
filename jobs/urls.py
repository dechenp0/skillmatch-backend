from django.urls import path

from .views import LatestMatchView, MatchJobsView

urlpatterns = [
    path("match/", MatchJobsView.as_view()),
    path("match/latest/", LatestMatchView.as_view()),
]
