from django.urls import path

from .views import LatestMatchView, MatchHistoryView, MatchJobsView, MatchRunDetailView

urlpatterns = [
    path("match/", MatchJobsView.as_view()),
    path("match/latest/", LatestMatchView.as_view()),
    path("match/history/", MatchHistoryView.as_view()),
    path("match/history/<int:run_id>/", MatchRunDetailView.as_view()),
]
