from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .matcher import match_jobs
from .matching_service import profile_for_matching
from .models import MatchResult, MatchRun

CAREER_INTERESTS = {
    "Data Science",
    "Data Engineering",
    "Data Analytics and BI",
    "AI and Machine Learning",
    "QA / Testing",
    "Frontend",
    "Backend",
    "DevOps and Cloud",
    "Full Stack",
    "Software Development",
    "Mobile",
    "Web Development",
    "Cybersecurity",
    "ERP and CRM",
    "Database Administration",
    "Other IT",
}


def _serialize_job(job, result):
    required = [s.strip() for s in (job.required_skills or "").split(";") if s and s.strip()]
    return {
        "job_id": job.id,
        "record_id": job.record_id,
        "title": job.title,
        "company": job.company,
        "description": job.description,
        "career_interest": job.career_interest,
        "education_level": job.education_level,
        "min_experience_years": job.min_experience_years,
        "required_skills": required,
        "missing_skills": result["missing_skills"],
        "score": result["score"],
        "cosine_score": result["cosine_score"],
        "skill_score": result["skill_score"],
        "education_score": result["education_score"],
        "experience_score": result["experience_score"],
    }


def _serialize_run_result(match):
    required = [s.strip() for s in (match.job.required_skills or "").split(";") if s and s.strip()]
    missing = [s for s in (match.missing_skills or "").split(";") if s]
    return {
        "job_id": match.job.id,
        "record_id": match.job.record_id,
        "title": match.job.title,
        "company": match.job.company,
        "description": match.job.description,
        "career_interest": match.job.career_interest,
        "education_level": match.job.education_level,
        "min_experience_years": match.job.min_experience_years,
        "required_skills": required,
        "missing_skills": missing,
        "score": match.score,
        "cosine_score": match.cosine_score,
        "skill_score": match.skill_score,
        "education_score": match.education_score,
        "experience_score": match.experience_score,
    }


def _serialize_run_summary(run):
    results = list(run.results.all())
    best = max((r.score for r in results), default=None)
    return {
        "id": run.id,
        "career_interest": run.career_interest,
        "created_at": run.created_at,
        "jobs_found": len(results),
        "best_score": best,
    }


@method_decorator(csrf_protect, name="dispatch")
class MatchJobsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        interest = (request.data.get("career_interest") or "").strip()
        if interest not in CAREER_INTERESTS:
            return Response({"detail": "Select a valid career interest."}, status=status.HTTP_400_BAD_REQUEST)

        profile, error = profile_for_matching(request.user)
        if error:
            return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)

        ranked = match_jobs(profile["skills"], profile["education"], profile["years"], interest, top=10)
        run = MatchRun.objects.create(user=request.user, career_interest=interest)

        results = []
        for item in ranked:
            MatchResult.objects.create(
                run=run,
                job=item["job"],
                score=item["score"],
                cosine_score=item["cosine_score"],
                skill_score=item["skill_score"],
                education_score=item["education_score"],
                experience_score=item["experience_score"],
                missing_skills=";".join(item["missing_skills"]),
            )
            results.append(_serialize_job(item["job"], item))

        return Response(
            {
                "run_id": run.id,
                "career_interest": interest,
                "count": len(results),
                "results": results,
            }
        )


class LatestMatchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        run = MatchRun.objects.filter(user=request.user).order_by("-created_at").first()
        if not run:
            return Response({"run": None, "results": []})

        items = [_serialize_run_result(match) for match in run.results.select_related("job").order_by("-score", "id")]
        return Response(
            {
                "run": {
                    "id": run.id,
                    "career_interest": run.career_interest,
                    "created_at": run.created_at,
                },
                "results": items,
            }
        )


class MatchHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        runs = MatchRun.objects.filter(user=request.user).order_by("-created_at").prefetch_related("results")
        return Response({"runs": [_serialize_run_summary(run) for run in runs]})


@method_decorator(csrf_protect, name="dispatch")
class MatchRunDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, run_id):
        run = MatchRun.objects.filter(user=request.user, id=run_id).prefetch_related("results__job").first()
        if not run:
            return Response({"detail": "Match run not found."}, status=status.HTTP_404_NOT_FOUND)
        items = [_serialize_run_result(match) for match in run.results.select_related("job").order_by("-score", "id")]
        return Response({"run": _serialize_run_summary(run), "results": items})

    def delete(self, request, run_id):
        run = MatchRun.objects.filter(user=request.user, id=run_id).first()
        if not run:
            return Response({"detail": "Match run not found."}, status=status.HTTP_404_NOT_FOUND)
        run.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
