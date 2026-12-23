from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Job

WEIGHTS = {"cosine": 0.4, "skill": 0.4, "education": 0.1, "experience": 0.1}
EDU = {"Bachelor": 1, "Master or higher": 2}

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


def match_jobs(skills, education, years, interest, top=10, min_score=25, min_skill_matches=1):
    interest = (interest or "").strip()
    known = interest in CAREER_INTERESTS
    qs = Job.objects.filter(is_active=True)
    if known:
        qs = qs.filter(career_interest=interest)
    jobs = list(qs)
    if not jobs:
        return []

    user = {s.strip().lower() for s in skills if s and str(s).strip()}
    docs = [f"{j.title} {j.description} {j.required_skills} {j.career_interest}" for j in jobs]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)

    # For custom interests (e.g. "UI/UX"), include the interest text in the query so
    # jobs mentioning it rank higher, while still matching on the user's skills/profile.
    query = " ".join(sorted(user))
    if not known and interest:
        query = f"{query} {interest}".strip()
    sims = cosine_similarity(vec.transform([query or interest]), matrix)[0]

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

        # Hide weak/unrelated matches. For custom interests, rely on overall profile fit
        # (skills/education/experience/text similarity) so related jobs can appear even
        # when the typed interest is not an exact dataset category.
        has_skill_match = matched >= min_skill_matches
        if known:
            if need and not has_skill_match and scores["cosine"] < 0.10:
                continue
            if score < min_score:
                continue
        else:
            if score < min_score:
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