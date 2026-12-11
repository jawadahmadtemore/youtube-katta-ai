"""Visuals: generate scene images / clips via image + video providers."""
from sqlalchemy.orm import Session
from ..models.content import Project, Storyboard
from ..models.production import MediaAsset
from ..providers.image import BaseImageProvider, MockImageProvider
from ..providers.video import BaseVideoProvider, MockVideoProvider

async def generate_visuals(db: Session, project: Project, storyboard: Storyboard,
                           image_provider: BaseImageProvider | None = None,
                           video_provider: BaseVideoProvider | None = None) -> list[MediaAsset]:
    image_provider = image_provider or MockImageProvider()
    video_provider = video_provider or MockVideoProvider()
    assets: list[MediaAsset] = []
    for scene in storyboard.scenes:
        path = await image_provider.generate(scene.visual_prompt, out_path=f"/tmp/scene_{scene.id}.png")
        asset = MediaAsset(project_id=project.id, kind="image", storage_key=path,
                           url=path, prompt=scene.visual_prompt, width=1920, height=1080)
        db.add(asset); assets.append(asset)
    db.commit()
    return assets
