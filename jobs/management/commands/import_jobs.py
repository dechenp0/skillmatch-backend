import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand
from jobs.models import Job

class Command(BaseCommand):
    def handle(self, *args, **options):
        path = settings.BASE_DIR / "jobs" / "data" / "fresher_it_jobs.csv"
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        for r in df.to_dict("records"):
            years = r["min_experience_years"]
            Job.objects.update_or_create(record_id=r["record_id"], defaults={
                "title": r["job_title"],
                "company": r["company_name"],
                "description": r["job_description"],
                "career_interest": r["career_interest"],
                "required_skills": r["required_skills"],
                "education_level": r["education_level"],
                "min_experience_years": int(float(years)) if years else None,
            })
        self.stdout.write(f"Imported {len(df)} jobs")