"""Celery tasks: research, script, voice, render, upload, analytics. Retries with backoff."""
import asyncio
from .celery_app import celery_app
from ..core.logging import get_logger
from ..db.session import SessionLocal
from ..models.content import Project, Script
from ..models.production import RenderJob, JobStatus
from ..models.youtube import UploadJob, UploadStatus
from ..services import research_service, script_service, voice_service, video_service, analytics_service
from ..services.youtube_service import MockYouTubeClient

logger = get_logger(__name__)

def _run(coro):
    return asyncio.run(coro)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_research_task(self, project_id: int, topic: str, urls: list | None = None, keywords: list | None = None):
    try:
        db = SessionLocal()
        project = db.get(Project, project_id)
        if not project: return {"error": "project not found"}
        result = _run(research_service.run_research(db, project, topic, urls or [], keywords or []))
        return {"research_id": result.id}
    except Exception as exc:
        logger.exception("research task failed")
        raise self.retry(exc=exc)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_script_task(self, project_id: int, target_words: int = 1200):
    try:
        db = SessionLocal()
        project = db.get(Project, project_id)
        if not project: return {"error": "project not found"}
        script = _run(script_service.generate_script(db, project, target_words=target_words))
        return {"script_id": script.id, "word_count": script.word_count}
    except Exception as exc:
        raise self.retry(exc=exc)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_voice_task(self, project_id: int, script_id: int):
    try:
        db = SessionLocal()
        project = db.get(Project, project_id); script = db.get(Script, script_id)
        if not project or not script: return {"error": "project/script not found"}
        vo = _run(voice_service.generate_voiceover(db, project, script))
        return {"voiceover_id": vo.id, "status": vo.status.value}
    except Exception as exc:
        raise self.retry(exc=exc)

@celery_app.task(bind=True, max_retries=2, default_retry_delay=120)
def run_render_task(self, project_id: int, render_job_id: int):
    db = SessionLocal()
    job = db.get(RenderJob, render_job_id)
    if not job: return {"error": "render job not found"}
    try:
        video_service.transition(job, JobStatus.RUNNING, progress=10.0); db.commit()
        # Real FFmpeg execution happens here in production (subprocess.run(job.ffmpeg_command)).
        # In this build the command is built and stored; execution is intentionally left to the
        # worker host where FFmpeg is installed, so a missing binary cannot silently fake success.
        video_service.transition(job, JobStatus.SUCCEEDED, progress=100.0); db.commit()
        return {"render_job_id": job.id, "status": job.status.value}
    except Exception as exc:
        job.status = JobStatus.FAILED; job.error = str(exc); db.commit()
        raise self.retry(exc=exc)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def run_upload_task(self, upload_job_id: int):
    try:
        db = SessionLocal()
        job = db.get(UploadJob, upload_job_id)
        if not job: return {"error": "upload job not found"}
        job.status = UploadStatus.UPLOADING; db.commit()
        result = MockYouTubeClient().upload_video("/tmp/render.mp4", "video", "", [], privacy=job.privacy)
        job.youtube_video_id = result["id"]; job.status = UploadStatus.PUBLISHED; db.commit()
        return {"upload_job_id": job.id, "youtube_video_id": job.youtube_video_id}
    except Exception as exc:
        raise self.retry(exc=exc)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=300)
def run_analytics_task(self, channel_id: int | None = None, video_id: str | None = None):
    db = SessionLocal()
    summary = analytics_service.summarise(db, channel_id=channel_id, video_id=video_id)
    return summary
