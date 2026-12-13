from __future__ import annotations

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.utils.text import normalize_text


def score_job(job: Job, criteria: SearchCriteria) -> Job:
    title = normalize_text(job.title)
    location = normalize_text(job.location)
    body = normalize_text(
        " ".join(filter(None, [job.description, job.requirements, " ".join(job.skills)]))
    )
    score = 0.0
    reasons: list[str] = []
    matched_titles = [term for term in criteria.keywords if normalize_text(term) in title]
    if matched_titles:
        score += 30
        reasons.append(f"Title matches: {', '.join(matched_titles)}")
    elif any(normalize_text(term) in body for term in criteria.keywords):
        score += 15
        reasons.append("Keyword appears in description")
    matched_locations = [loc for loc in criteria.locations if normalize_text(loc) in location]
    if matched_locations:
        score += 20
        reasons.append(f"Location matches: {', '.join(matched_locations)}")
    elif not criteria.locations:
        score += 10
    matched_skills = [skill for skill in criteria.required_skills if normalize_text(skill) in body]
    if matched_skills:
        score += min(15, 5 * len(matched_skills))
        reasons.append(f"Required skills found: {', '.join(matched_skills)}")
    if criteria.work_mode and job.work_mode.lower() == criteria.work_mode.lower():
        score += 10
        reasons.append("Work mode matches")
    if criteria.remote and job.work_mode == "remote":
        score += 10
        reasons.append("Remote role")
    if criteria.qualification and normalize_text(criteria.qualification) in normalize_text(
        job.qualification or body
    ):
        score += 10
        reasons.append("Qualification appears in listing")
    if job.date_posted:
        score += 5
        reasons.append("Posting date is available")
    job.relevance_score = min(100, score)
    job.relevance_explanation = reasons or ["Limited matching information was available"]
    return job
