"""Video rendering: FFmpeg command builder + render job state machine."""
import enum, shlex
from sqlalchemy.orm import Session
from ..models.content import Project
from ..models.production import RenderJob, JobStatus

ASPECT_RATIOS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
class RenderState(str, enum.Enum):
    QUEUED="queued"; RENDERING="rendering"; SUCCEEDED="succeeded"; FAILED="failed"

def resolution_for(aspect_ratio: str) -> str:
    w, h = ASPECT_RATIOS.get(aspect_ratio, (1920, 1080))
    return f"{w}x{h}"

def build_ffmpeg_command(image_paths: list[str], audio_path: str, output_path: str,
                        aspect_ratio: str = "16:9", fps: int = 30) -> list[str]:
    """Build (not run) an FFmpeg slideshow command: one image per segment, audio mixed in."""
    w, h = ASPECT_RATIOS.get(aspect_ratio, (1920, 1080))
    if not image_paths:
        raise ValueError("At least one image is required to render")
    inputs: list[str] = []
    filter_parts: list[str] = []
    for i, img in enumerate(image_paths):
        inputs += ["-loop", "1", "-t", "5", "-i", img]
        filter_parts.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[v{i}]")
    concat = "".join(f"[v{i}]" for i in range(len(image_paths)))
    filter_complex = ";".join(filter_parts) + f";{concat}concat=n={len(image_paths)}:v=1:a=0,format=yuv420p[v]"
    cmd = ["ffmpeg", "-y", *inputs, "-i", audio_path,
           "-filter_complex", filter_complex, "-map", "[v]", "-map", f"{len(image_paths)}:a",
           "-c:v", "libx264", "-r", str(fps), "-c:a", "aac", "-shortest", output_path]
    return cmd

def create_render_job(db: Session, project: Project, aspect_ratio: str = "16:9",
                      image_paths: list[str] | None = None, audio_path: str = "") -> RenderJob:
    job = RenderJob(project_id=project.id, aspect_ratio=aspect_ratio,
                    resolution=resolution_for(aspect_ratio), status=JobStatus.QUEUED)
    db.add(job); db.commit(); db.refresh(job)
    output = f"/tmp/render_{job.id}.mp4"
    cmd = build_ffmpeg_command(image_paths or ["/tmp/scene.png"], audio_path or "/tmp/voiceover.mp3", output, aspect_ratio)
    job.ffmpeg_command = shlex.join(cmd); job.output_key = output
    db.commit(); db.refresh(job)
    return job

def transition(job: RenderJob, new_status: JobStatus, progress: float | None = None) -> RenderJob:
    allowed = {JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
               JobStatus.RUNNING: {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED},
               JobStatus.SUCCEEDED: set(), JobStatus.FAILED: {JobStatus.QUEUED}, JobStatus.CANCELLED: {JobStatus.QUEUED}}
    if new_status not in allowed.get(job.status, set()):
        raise ValueError(f"Invalid render transition {job.status} -> {new_status}")
    job.status = new_status
    if progress is not None:
        job.progress = max(0.0, min(100.0, progress))
    return job
