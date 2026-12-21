from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Job

WEIGHTS = {"cosine": 0.4, "skill": 0.4, "education": 0.1, "experience": 0.1}
EDU = {"Bachelor": 1, "Master or higher": 2}


def match_jobs(skills, education, years, interest, top=10, min_score=25, min_skill_matches=1):
    jobs = list(Job.objects.filter(career_interest=interest, is_active=True))
    if not jobs:
        return []
    user = {s.strip().lower() for s in skills if s and str(s).strip()}
    docs = [f"{j.title} {j.description} {j.required_skills}" for j in jobs]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)
    sims = cosine_similarity(vec.transform([" ".join(user)]), matrix)[0]

    results = []
    for job, sim in zip(jobs, sims):
        need = [s.strip() for s in job.required_skills.split(";") if s and s.strip()]
        missing = [s for s in need if s.lower() not in user]
        matched = len(need) - len(missing)
        scores = {
            "cosine": float(sim),
            "skill": matched / max(len(need), 3) if need else None,
            "education": None,
            "experience": None,
        }
        if job.education_level in EDU:
            scores["education"] = min(EDU.get(education, 0) / EDU[job.education_level], 1)
        req = job.min_experience_years
        if req is not None:
            scores["experience"] = min(years / req, 1) if req else 1
        used = {k: v for k, v in scores.items() if v is not None}
        final = sum(WEIGHTS[k] * v for k, v in used.items()) / sum(WEIGHTS[k] for k in used)
        score = round(final * 100, 1)

        # Hide weak/unrelated matches. A job is shown only when there is real
        # skill overlap, or very strong profile relevance for that job.
        has_skill_match = matched >= min_skill_matches
        if need:
            if not has_skill_match and scores["cosine"] < 0.10:
                continue
        if score < min_score and not has_skill_match:
            continue

        pct = lambda v: None if v is None else round(v * 100, 1)
        results.append(
            {
                "job": job,
                "score": score,
                "cosine_score": pct(scores["cosine"]),
                "skill_score": pct(scores["skill"]),
                "education_score": pct(scores["education"]),
                "experience_score": pct(scores["experience"]),
                "missing_skills": missing,
            }
        )
    return sorted(results, key=lambda r: r["score"], reverse=True)[:top]