import re
from datetime import datetime

# Headings we look for. We map them to a section name.
SECTION_HEADINGS = {
    "education": "education",
    "academic": "education",
    "qualification": "education",
    "qualifications": "education",
    "skills": "skills",
    "technical skills": "skills",
    "skill": "skills",
    "projects": "projects",
    "project": "projects",
    "academic projects": "projects",
    "personal projects": "projects",
    "experience": "experience",
    "work experience": "experience",
    "employment": "experience",
    "internship": "internships",
    "internships": "internships",
    "internship experience": "internships",
    "training": "internships",
}

# Month names for parsing date ranges like "Jan 2024 - Mar 2024".
MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def split_into_sections(text):
    """
    Split CV text into sections by heading lines.
    Returns a dict like {"education": "...", "projects": "...", "experience": "..."}.
    Lines that look like a known heading start a new section.
    """
    sections = {}
    current = "other"
    sections[current] = []

    for raw_line in (text or "").split("\n"):
        line = raw_line.strip()
        # A heading is a short line that matches a known heading (ignoring ":" and spaces).
        normalized = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if normalized in SECTION_HEADINGS and len(line) <= 40:
            current = SECTION_HEADINGS[normalized]
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(raw_line)

    # Join lines back into text blocks.
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def detect_education_level(text):
    """Detect education level from words in the text."""
    t = (text or "").lower()
    # Check specific patterns. Order matters (master before bachelor).
    # Use (?<!\w)/(?!\w) instead of \b so symbols like "+2" are detected.
    if re.search(r"(?<!\w)(\+2|10\+2|plus\s*two|plus\s*2|higher\s*secondary|grade\s*12|class\s*12|intermediate)(?!\w)", t):
        return "plus2"
    if re.search(r"\b(diploma)\b", t):
        return "diploma"
    if re.search(r"\b(master|m\.?sc|m\.?a|mba|mca|m\.?tech|mtech|m\.?e\b|post\s*graduate)\b", t):
        return "master"
    if re.search(r"\b(bachelor|bca|bit|bsc|b\.?sc|b\.?e\b|be\b|b\.?tech|btech|bba|bbs|bim|b\.?a\b|undergraduate)\b", t):
        return "bachelor"
    return "other"


def _extract_year(text):
    """Find a graduation/year like 2024 or a range like 2020-2024."""
    m = re.search(r"\b(20\d{2})\s*[-–to]+\s*(20\d{2}|present|current)\b", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    years = re.findall(r"\b(20\d{2})\b", text)
    if years:
        # return the last year mentioned (often graduation year)
        return years[-1] if len(years) == 1 else f"{years[0]}-{years[-1]}"
    return ""


def _extract_institution(text):
    """Pick a line that looks like an institution/school/college/university."""
    for line in text.split("\n"):
        line = line.strip()
        if re.search(r"\b(university|college|school|institute|academy|campus)\b", line, re.IGNORECASE):
            return line[:255]
    return ""


def parse_education(section_text):
    """
    Parse the education section into a list of dicts.
    Each block/line is checked for level, degree, institution, year.
    """
    if not section_text:
        return []

    # Split into blocks by blank lines; if none, treat each non-empty line as a block.
    blocks = [b.strip() for b in re.split(r"\n\s*\n", section_text) if b.strip()]
    if len(blocks) <= 1:
        # try splitting by lines that look like separate entries
        lines = [l.strip() for l in section_text.split("\n") if l.strip()]
        # group lines: a line starting a new degree/level starts a new block
        blocks = []
        current = []
        for line in lines:
            if current and re.search(r"(?<!\w)(\+2|10\+2|plus\s*two|plus\s*2)(?!\w)|\b(bachelor|master|diploma|bca|bit|bsc|b\.?sc|b\.?tech|btech|mba|mca|higher\s*secondary)\b", line, re.IGNORECASE):
                blocks.append("\n".join(current))
                current = [line]
            else:
                current.append(line)
        if current:
            blocks.append("\n".join(current))

    results = []
    for block in blocks:
        level = detect_education_level(block)
        year = _extract_year(block)
        institution = _extract_institution(block)
        # Degree: use the first line that mentions a degree/level keyword, else first line.
        degree = ""
        for line in block.split("\n"):
            line = line.strip()
            if re.search(r"(?<!\w)(\+2|10\+2|plus\s*two|plus\s*2)(?!\w)|\b(bachelor|master|diploma|bca|bit|bsc|b\.?sc|b\.?tech|btech|be\b|mba|mca|bba|bbs|bim|higher\s*secondary|secondary|intermediate)\b", line, re.IGNORECASE):
                degree = line[:255]
                break
        if not degree:
            # fall back to first non-empty line
            for line in block.split("\n"):
                if line.strip():
                    degree = line.strip()[:255]
                    break

        # Skip empty/useless blocks.
        if not (degree or institution or year) and level == "other":
            continue

        results.append({
            "level": level,
            "degree": degree,
            "institution": institution,
            "year": year,
            "raw_text": block[:1000],
        })
    return results


def _parse_month_year(token):
    """Parse 'Jan 2024' / 'January 2024' / '2024' into (year, month)."""
    token = token.strip().strip(",")
    m = re.match(r"([A-Za-z]+)\s+(\d{4})", token)
    if m:
        month = MONTHS.get(m.group(1).lower()[:3]) or MONTHS.get(m.group(1).lower())
        if month:
            return int(m.group(2)), month
    m = re.match(r"(\d{4})", token)
    if m:
        return int(m.group(1)), 1
    return None


def parse_date_range(text):
    """
    Find a date range like 'Jan 2024 - Mar 2024' or '2023 - Present'.
    Returns (start_str, end_str, duration_months_or_None).
    """
    # Pattern: Month Year - Month Year / Present
    pattern = r"([A-Za-z]{3,9}\s+\d{4}|\d{4})\s*[-–to]+\s*([A-Za-z]{3,9}\s+\d{4}|\d{4}|Present|Current|Now|Ongoing)"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return "", "", None

    start_str = m.group(1).strip()
    end_str = m.group(2).strip()

    start = _parse_month_year(start_str)
    if end_str.lower() in ("present", "current", "now", "ongoing"):
        now = datetime.now()
        end = (now.year, now.month)
        end_str = "Present"
    else:
        end = _parse_month_year(end_str)

    if not start or not end:
        return start_str, end_str, None

    months = (end[0] - start[0]) * 12 + (end[1] - start[1]) + 1
    if months < 0:
        months = None
    return start_str, end_str, months


def _split_experience_items(section_text):
    """Split a section into item blocks (by blank lines, or by date-range lines)."""
    blocks = [b.strip() for b in re.split(r"\n\s*\n", section_text) if b.strip()]
    if blocks:
        return blocks
    # fallback: one block
    return [section_text.strip()] if section_text.strip() else []


def parse_experiences(section_text, kind):
    """
    Parse an experience/projects section into a list of dicts.
    kind is one of: 'project', 'internship', 'job'.
    Projects never get duration_months counted as employment time.
    """
    if not section_text:
        return []

    items = _split_experience_items(section_text)
    results = []
    for item in items:
        lines = [l.strip() for l in item.split("\n") if l.strip()]
        if not lines:
            continue

        # Get date range from the whole block first.
        start_date, end_date, duration_months = parse_date_range(item)

        title = lines[0][:255]
        # If the title line contains the date range, remove the date part from the title.
        date_pattern = r"([A-Za-z]{3,9}\s+\d{4}|\d{4})\s*[-–to]+\s*([A-Za-z]{3,9}\s+\d{4}|\d{4}|Present|Current|Now|Ongoing)"
        title = re.sub(date_pattern, "", title, flags=re.IGNORECASE).strip(" -–|,")[:255]

        organization = ""
        for line in lines[1:]:
            # skip lines that are just a date range
            if re.search(date_pattern, line, re.IGNORECASE) and len(re.sub(date_pattern, "", line, flags=re.IGNORECASE).strip(" -–|,")) == 0:
                continue
            # prefer a line that looks like a company/org name
            if re.search(r"\b(company|pvt|ltd|inc|corp|solutions|technologies|studio|agency|labs|soft|systems|university|college)\b", line, re.IGNORECASE):
                organization = line[:255]
                break
            if not organization:
                organization = line[:255]

        # IMPORTANT: projects are never turned into employment time.
        if kind == "project":
            duration_months = None

        results.append({
            "kind": kind,
            "title": title,
            "organization": organization,
            "start_date": start_date,
            "end_date": end_date,
            "duration_months": duration_months,
            "raw_text": item[:1000],
        })
    return results


def parse_cv_text(text):
    """
    Parse full CV text into education and experience lists.
    Returns {"education": [...], "experiences": [...]}.
    """
    sections = split_into_sections(text or "")

    education = parse_education(sections.get("education", ""))

    experiences = []
    # Projects section -> kind project
    experiences += parse_experiences(sections.get("projects", ""), "project")
    # Internships section -> kind internship
    experiences += parse_experiences(sections.get("internships", ""), "internship")
    # Experience section -> kind job (work experience). If heading said internship it was routed above.
    experiences += parse_experiences(sections.get("experience", ""), "job")

    return {"education": education, "experiences": experiences}
