from django.conf import settings
from django.db import models


class Job(models.Model):
    record_id = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    career_interest = models.CharField(max_length=60, db_index=True)
    required_skills = models.TextField()
    education_level = models.CharField(max_length=30)
    min_experience_years = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)


class MatchRun(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    career_interest = models.CharField(max_length=60)
    created_at = models.DateTimeField(auto_now_add=True)


class MatchResult(models.Model):
    run = models.ForeignKey(MatchRun, on_delete=models.CASCADE, related_name="results")
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    score = models.FloatField()
    cosine_score = models.FloatField(null=True, blank=True)
    skill_score = models.FloatField(null=True, blank=True)
    education_score = models.FloatField(null=True, blank=True)
    experience_score = models.FloatField(null=True, blank=True)
    missing_skills = models.TextField(blank=True)