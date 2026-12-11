"""SEO: titles, descriptions, tags, hashtags, chapters and an SEO score."""
import re
from sqlalchemy.orm import Session
from ..models.content import Project
from ..models.production import SeoMetadata

def seo_score(title: str, description: str, tags: list[str]) -> float:
    score = 0.0
    if 30 <= len(title) <= 70: score += 30
    elif title: score += 15
    if len(description) >= 200: score += 25
    elif description: score += 10
    if 5 <= len(tags) <= 15: score += 25
    elif tags: score += 10
    if "#" in description: score += 10
    if re.search(r"\d{1,2}:\d{2}", description): score += 10
    return round(min(100.0, score), 1)

def build_chapters(total_seconds: int, scenes: list[str]) -> list[dict]:
    if not scenes: return []
    step = max(30, total_seconds // len(scenes))
    chapters = []
    for i, name in enumerate(scenes):
        secs = i * step
        chapters.append({"start": f"{secs//60:02d}:{secs%60:02d}", "title": name[:60]})
    return chapters

def generate_seo(db: Session, project: Project, script_body: str = "", keywords: list[str] | None = None) -> SeoMetadata:
    keywords = keywords or []
    title = project.title[:100]
    tags = list(dict.fromkeys([*keywords, project.niche, "youtube"] ))[:15]
    hashtags = ["#" + re.sub(r"[^a-z0-9]", "", k.lower().replace(" ", "")) for k in tags[:5] if k]
    description = (f"{project.description or project.title}\n\n"
                   f"In this video: {script_body[:400]}\n\n{' '.join(hashtags)}")
    chapters = build_chapters(project.target_duration_seconds, ["Intro", "Main content", "Examples", "Summary"])
    score = seo_score(title, description, tags)
    seo = SeoMetadata(project_id=project.id, title=title, description=description,
                      tags=tags, hashtags=hashtags, chapters=chapters, seo_score=score)
    db.add(seo); db.commit(); db.refresh(seo)
    return seo
