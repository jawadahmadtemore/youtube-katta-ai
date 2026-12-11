"""Thumbnails: generate variants and score them for CTR potential."""
import re
from sqlalchemy.orm import Session
from ..models.content import Project
from ..models.production import Thumbnail
from ..providers.image import BaseImageProvider, MockImageProvider

def score_thumbnail(title: str, variant: str) -> float:
    score = 0.5
    if len(title) <= 50: score += 0.15
    if any(w in title.lower() for w in ("how", "why", "secret", "best", "free", "new")): score += 0.15
    if re.search(r"\d", title): score += 0.1
    if variant == "B": score += 0.05
    return round(min(0.99, score), 2)

async def generate_thumbnails(db: Session, project: Project, title: str,
                              image_provider: BaseImageProvider | None = None) -> list[Thumbnail]:
    image_provider = image_provider or MockImageProvider()
    out: list[Thumbnail] = []
    for variant in ("A", "B"):
        path = await image_provider.generate(
            f"YouTube thumbnail, bold text, high contrast, about: {title} (variant {variant})",
            size="1280x720", out_path=f"/tmp/thumb_{project.id}_{variant}.png")
        thumb = Thumbnail(project_id=project.id, storage_key=path, variant=variant,
                          ctr_estimate=score_thumbnail(title, variant), is_selected=1 if variant == "A" else 0)
        db.add(thumb); out.append(thumb)
    db.commit()
    return out
