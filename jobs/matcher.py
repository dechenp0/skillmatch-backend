from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .models import Job

WEIGHTS = {"cosine": 0.4, "skill": 0.4, "education": 0.1, "experience": 0.1}
EDU = {"Bachelor": 1, "Master or higher": 2}

def match_jobs(skills, education, years, interest, top=10):
    jobs = list(Job.objects.filter(career_interest=interest, is_active=True))
    if not jobs:
        return []
    user = {s.strip().lower() for s in skills}
    docs = [f"{j.title} {j.description} {j.required_skills}" for j in jobs]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)
    sims = cosine_similarity(vec.transform([" ".join(user)]), matrix)[0]

    results = []
    for job, sim in zip(jobs, sims):
        need = [s for s in job.required_skills.split(";") if s]
        missing = [s for s in need if s.lower() not in user]
        scores = {"cosine": float(sim),
                  "skill": (len(need) - len(missing)) / max(len(need), 3) if need else None,
                  "education": None, "experience": None}
        if job.education_level in EDU:
            scores["education"] = min(EDU.get(education, 0) / EDU[job.education_level], 1)
        req = job.min_experience_years
        if req is not None:
            scores["experience"] = min(years / req, 1) if req else 1
        used = {k: v for k, v in scores.items() if v is not None}
        final = sum(WEIGHTS[k] * v for k, v in used.items()) / sum(WEIGHTS[k] for k in used)
        results.append({"job": job, "score": round(final * 100, 1),
                        "missing_skills": missing})
    return sorted(results, key=lambda r: r["score"], reverse=True)[:top]