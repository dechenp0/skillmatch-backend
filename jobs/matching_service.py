from accounts.models import CVDocument, Education, Experience, ProfileSkill

EDU_MAP = {"bachelor": "Bachelor", "master": "Master or higher"}
RANK = {"other": 0, "plus2": 0, "diploma": 0, "bachelor": 1, "master": 2}


def profile_for_matching(user):
    cv = CVDocument.objects.filter(user=user).order_by("-uploaded_at").first()
    if not cv or cv.status != CVDocument.Status.CONFIRMED:
        return None, "Please upload and confirm your CV profile first."

    names = set()
    for ps in ProfileSkill.objects.filter(user=user).select_related("skill"):
        if ps.skill and ps.skill.name:
            names.add(ps.skill.name.strip().lower())
        for alias in (ps.skill.aliases or []):
            alias = str(alias).strip().lower()
            if alias:
                names.add(alias)

    best = None
    for edu in Education.objects.filter(user=user, cv=cv):
        if best is None or RANK.get(edu.level, 0) > RANK.get(best.level, 0):
            best = edu
    education = EDU_MAP.get(best.level, "") if best else ""

    months = sum(
        (exp.duration_months or 0)
        for exp in Experience.objects.filter(
            user=user, cv=cv, kind__in=[Experience.Kind.INTERNSHIP, Experience.Kind.JOB]
        )
    )
    years = months / 12.0
    return {"skills": sorted(names), "education": education, "years": years}, None
