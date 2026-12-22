import re

from .models import ProfileSkill, Skill

# Small limit: if we find less than this much text, the PDF is probably scanned (an image).
MIN_TEXT_LENGTH = 40


def clean_text(text):
    """Collapse extra spaces and blank lines but KEEP line breaks (needed for section headings)."""
    # turn Windows/Mac line endings into a normal newline
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # remove spaces/tabs around each line and collapse multiple spaces
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # remove empty lines, but keep a single blank line between sections
    cleaned = []
    for line in lines:
        if line:
            cleaned.append(line)
        elif cleaned and cleaned[-1] != "":
            cleaned.append("")  # keep one blank line
    return "\n".join(cleaned).strip()


def extract_text_from_pdf(file_path):
    """
    Read all pages of a PDF and return (text, error_message).
    - On success: (cleaned_text, None)
    - On failure: ("", "a clear message for the user")
    """
    try:
        import pdfplumber

        pages_text = []
        # pdfplumber opens the PDF page by page and pulls out the real text.
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                pages_text.append(page_text)

        text = clean_text("\n".join(pages_text))

        # If there is almost no text, it is likely a scanned/image PDF.
        if len(text) < MIN_TEXT_LENGTH:
            return "", "We could not find readable text in this PDF. Please upload a text-based PDF (not a scanned image)."

        return text, None

    except Exception:
        # Password-protected or damaged PDFs land here.
        return "", "We could not read this PDF. The file may be damaged or password-protected. Please upload a valid PDF."


def _skill_pattern(name):
    """
    Build a whole-word, case-insensitive regex for a skill name.
    We do not use \\b because it breaks symbols like C++ and C#.
    Instead we block letter/number characters around the name.
    - "Java" won't match "JavaScript" (next char is a letter).
    - "SQL" won't match "PostgreSQL" (previous char is a letter).
    - "C" won't match "C++" or "C#" (+/# blocked on the right for word-ended names).
    """
    escaped = re.escape(name)
    left = r"(?<![A-Za-z0-9])"
    if re.search(r"[A-Za-z0-9]$", name):
        # Block letters/numbers, +/#, and a dot followed by a letter (e.g. "Java.lang").
        right = r"(?![A-Za-z0-9+#]|\.[A-Za-z])"
    else:
        # Skills ending with symbols like C++ or C# just need no letter/number after.
        right = r"(?![A-Za-z0-9])"
    return re.compile(left + escaped + right, re.IGNORECASE)


def extract_skills_from_text(text):
    """
    Find which known skills appear in the CV text.
    Returns a list of unique Skill objects (matched by name or alias).
    """
    if not text:
        return []

    found = []
    seen_ids = set()

    for skill in Skill.objects.all():
        # Check the main name and all aliases.
        names_to_check = [skill.name] + (skill.aliases or [])
        for name in names_to_check:
            if not name or not name.strip():
                continue
            if _skill_pattern(name.strip()).search(text):
                if skill.id not in seen_ids:
                    found.append(skill)
                    seen_ids.add(skill.id)
                break  # this skill already matched, no need to check its other aliases

    return found


def save_user_skills_from_text(user, text):
    """
    Extract skills from text and sync them for the user.
    - Adds skills found in the new CV.
    - Removes old CV-sourced skills that are not in the new CV.
    - Keeps manually added skills.
    Returns the list of Skill objects that were found.
    """
    skills = extract_skills_from_text(text)
    new_skill_ids = {skill.id for skill in skills}

    # Remove CV-sourced skills that no longer appear in the latest uploaded CV.
    ProfileSkill.objects.filter(user=user, source=ProfileSkill.Source.CV).exclude(skill_id__in=new_skill_ids).delete()

    for skill in skills:
        # Keep existing row (including manual) if already present; otherwise add as CV-sourced.
        ProfileSkill.objects.get_or_create(
            user=user,
            skill=skill,
            defaults={"source": ProfileSkill.Source.CV},
        )
    return skills
