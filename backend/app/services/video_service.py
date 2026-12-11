"""Video rendering: FFmpeg command builder + render job state machine.

Real execution: :func:`execute_render_job` runs the stored FFmpeg command
via :mod:`subprocess` (binary resolved through ``settings.ffmpeg_path``),
captures stdout/stderr, drives the RenderJob state machine
(queued -> running -> done/failed), counts attempts and verifies the
output file actually exists before reporting success. A missing FFmpeg
binary fails the job with a clear error -- success is never faked.

Shorts: 9:16 preset, Shorts render jobs, and an auto-clip helper that
trims a long video into <=60s vertical clips.
"""
import enum
import os
import shlex
import shutil
import subprocess

from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.content import Project
from ..models.production import RenderJob, JobStatus

ASPECT_RATIOS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}

#: Maximum automatic execution attempts per render job (manual API retry
#: resets the counter and grants a fresh budget).
MAX_RENDER_ATTEMPTS = 3
#: Base delay (seconds) before the first automatic retry; doubles per attempt.
RENDER_RETRY_BASE_DELAY_SECONDS = 60
#: Hard cap on a single FFmpeg invocation (1 hour by default).
RENDER_TIMEOUT_SECONDS = 3600

#: YouTube Shorts hard limit: a Short is at most 60 seconds.
SHORTS_MAX_SECONDS = 60
#: 9:16 vertical preset used for every Shorts render / clip.
SHORTS_PRESET = {"aspect_ratio": "9:16", "resolution": "1080x1920",
                 "fps": 30, "max_duration_seconds": SHORTS_MAX_SECONDS}


class RenderState(str, enum.Enum):
    QUEUED = "queued"
    RENDERING = "rendering"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RenderExecutionError(RuntimeError):
    """A render (or clip) failed to execute; the job is already FAILED."""


class FFmpegNotFoundError(FileNotFoundError):
    """The ffmpeg binary configured in ``settings.ffmpeg_path`` is missing."""


def resolution_for(aspect_ratio: str) -> str:
    w, h = ASPECT_RATIOS.get(aspect_ratio, (1920, 1080))
    return f"{w}x{h}"


def shorts_render_preset() -> dict:
    """The 9:16 render preset used for YouTube Shorts."""
    return dict(SHORTS_PRESET)


def resolve_ffmpeg_path() -> str:
    """Return the ffmpeg binary to invoke, or raise FFmpegNotFoundError.

    Resolves ``settings.ffmpeg_path`` (an absolute path or a name on
    ``PATH``) and falls back to plain ``ffmpeg`` on ``PATH``.
    """
    for candidate in (settings.ffmpeg_path, "ffmpeg"):
        if not candidate:
            continue
        found = shutil.which(candidate)
        if found:
            return found
    raise FFmpegNotFoundError(
        "ffmpeg binary not found: looked for "
        f"{settings.ffmpeg_path!r} and 'ffmpeg' on PATH. Install FFmpeg "
        "(https://ffmpeg.org/download.html) or set FFMPEG_PATH to the "
        "binary, then retry the render."
    )


def run_ffmpeg_command(cmd: list[str], timeout: int = RENDER_TIMEOUT_SECONDS,
                       runner=None) -> subprocess.CompletedProcess:
    """Run an FFmpeg command, capturing stdout/stderr.

    ``runner`` is an injectable ``subprocess.run`` replacement used by
    tests so no real binary is needed there. Raises
    :class:`FFmpegNotFoundError` when the binary is missing and
    :class:`TimeoutError` when the command exceeds ``timeout`` seconds.
    A non-zero exit code is returned (not raised) so the caller can
    record the stderr in the job error.
    """
    binary = resolve_ffmpeg_path()
    if cmd and cmd[0] in ("ffmpeg", settings.ffmpeg_path):
        cmd = [binary, *cmd[1:]]
    run = runner or subprocess.run
    try:
        return run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(
            f"FFmpeg render timed out after {timeout} seconds "
            f"(command: {shlex.join(cmd)})"
        ) from exc


def _tail(text: str, limit: int = 2000) -> str:
    return text[-limit:] if len(text) > limit else text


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
                      image_paths: list[str] | None = None, audio_path: str = "",
                      is_shorts: bool = False) -> RenderJob:
    job = RenderJob(project_id=project.id, aspect_ratio=aspect_ratio,
                    resolution=resolution_for(aspect_ratio), status=JobStatus.QUEUED,
                    is_shorts=is_shorts)
    db.add(job); db.commit(); db.refresh(job)
    output = f"/tmp/render_{job.id}.mp4"
    cmd = build_ffmpeg_command(image_paths or ["/tmp/scene.png"], audio_path or "/tmp/voiceover.mp3", output, aspect_ratio)
    job.ffmpeg_command = shlex.join(cmd); job.output_key = output
    db.commit(); db.refresh(job)
    return job


def create_shorts_render_job(db: Session, project: Project,
                             image_paths: list[str] | None = None,
                             audio_path: str = "") -> RenderJob:
    """Create a render job for a YouTube Short: 9:16, 1080x1920, flagged."""
    return create_render_job(db, project, aspect_ratio=SHORTS_PRESET["aspect_ratio"],
                             image_paths=image_paths, audio_path=audio_path,
                             is_shorts=True)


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


def _fail(db: Session, job: RenderJob, message: str) -> RenderExecutionError:
    """Mark the job FAILED with ``message`` (committed) and build the error."""
    job.error = message
    transition(job, JobStatus.FAILED)
    db.commit()
    return RenderExecutionError(message)


def execute_render_job(db: Session, job: RenderJob,
                       timeout: int = RENDER_TIMEOUT_SECONDS,
                       runner=None) -> RenderJob:
    """Actually execute a render job's stored FFmpeg command.

    Starts from QUEUED (or FAILED, which is re-queued first, e.g. after a
    manual API retry). Increments ``job.attempts``, transitions to RUNNING,
    runs FFmpeg with ``timeout``, and on a zero exit code verifies the
    output file exists before marking SUCCEEDED with progress 100 and
    keeping ``output_key`` as the stored output path.

    On any failure the job is marked FAILED with the concrete reason in
    ``job.error`` (missing binary, non-zero exit + stderr tail, timeout,
    or a zero exit with no output file) and a
    :class:`RenderExecutionError` is raised so the Celery worker can
    decide whether to retry. Success is never reported without a real
    FFmpeg run and a real output file.
    """
    if job.status == JobStatus.FAILED:
        transition(job, JobStatus.QUEUED)
    elif job.status not in (JobStatus.QUEUED,):
        raise ValueError(f"Cannot execute render job in status {job.status.value}")
    job.attempts = (job.attempts or 0) + 1
    transition(job, JobStatus.RUNNING, progress=10.0)
    db.commit()
    if not job.ffmpeg_command:
        raise _fail(db, job, "Render job has no FFmpeg command stored; it cannot be executed.")
    cmd = shlex.split(job.ffmpeg_command)
    try:
        completed = run_ffmpeg_command(cmd, timeout=timeout, runner=runner)
    except FFmpegNotFoundError as exc:
        raise _fail(db, job, str(exc)) from exc
    except TimeoutError as exc:
        raise _fail(db, job, str(exc)) from exc
    if completed.returncode != 0:
        detail = _tail(completed.stderr.strip() or completed.stdout.strip()
                       or "FFmpeg produced no output")
        raise _fail(db, job, f"FFmpeg exited with code {completed.returncode}: {detail}")
    if not job.output_key or not os.path.exists(job.output_key):
        raise _fail(db, job,
                    "FFmpeg exited 0 but the output file "
                    f"{job.output_key!r} was not created; treating the render as failed.")
    transition(job, JobStatus.SUCCEEDED, progress=100.0)
    db.commit()
    return job


# ---------------------------------------------------------------------------
# Shorts auto-clip
# ---------------------------------------------------------------------------

def build_clip_command(input_path: str, output_path: str, start_seconds: float,
                       duration_seconds: float, aspect_ratio: str = "9:16") -> list[str]:
    """Build an FFmpeg command trimming ``input_path`` to one vertical clip.

    ``duration_seconds`` must be > 0 and at most :data:`SHORTS_MAX_SECONDS`
    (60s -- the YouTube Shorts limit). The clip is scaled/cropped to the
    target aspect (default 9:16, 1080x1920) and re-encoded H.264/AAC.
    """
    if start_seconds < 0:
        raise ValueError("start_seconds must be >= 0")
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be > 0")
    if duration_seconds > SHORTS_MAX_SECONDS:
        raise ValueError(
            f"duration_seconds {duration_seconds} exceeds the YouTube Shorts "
            f"limit of {SHORTS_MAX_SECONDS} seconds")
    w, h = ASPECT_RATIOS.get(aspect_ratio, (1080, 1920))
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
          f"crop={w}:{h}")
    return ["ffmpeg", "-y", "-ss", str(start_seconds), "-t", str(duration_seconds),
            "-i", input_path, "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", output_path]


def plan_short_clips(total_duration_seconds: float,
                     clip_seconds: float = SHORTS_MAX_SECONDS) -> list[tuple[float, float]]:
    """Split a long video into ``(start, duration)`` segments of at most 60s.

    E.g. 150s -> [(0, 60), (60, 60), (120, 30)]. Raises ValueError for a
    non-positive total duration or a clip length outside (0, 60].
    """
    if total_duration_seconds <= 0:
        raise ValueError("total_duration_seconds must be > 0")
    if clip_seconds <= 0 or clip_seconds > SHORTS_MAX_SECONDS:
        raise ValueError(f"clip_seconds must be in (0, {SHORTS_MAX_SECONDS}]")
    segments: list[tuple[float, float]] = []
    start = 0.0
    while start < total_duration_seconds:
        duration = min(clip_seconds, total_duration_seconds - start)
        segments.append((start, duration))
        start += duration
    return segments


def build_auto_clip_commands(input_path: str, output_prefix: str,
                             total_duration_seconds: float,
                             clip_seconds: float = SHORTS_MAX_SECONDS) -> list[list[str]]:
    """Build one 9:16 clip command per <=60s segment of a long video.

    Outputs are ``{output_prefix}_part1.mp4``, ``{output_prefix}_part2.mp4``, ...
    """
    commands = []
    for i, (start, duration) in enumerate(
            plan_short_clips(total_duration_seconds, clip_seconds), start=1):
        commands.append(build_clip_command(
            input_path, f"{output_prefix}_part{i}.mp4", start, duration))
    return commands


def create_short_clip(input_path: str, output_path: str, start_seconds: float,
                      duration_seconds: float,
                      timeout: int = RENDER_TIMEOUT_SECONDS,
                      runner=None) -> str:
    """Trim one <=60s vertical clip with FFmpeg and return its output path.

    Raises :class:`FFmpegNotFoundError` when the binary is missing and
    :class:`RenderExecutionError` on a non-zero exit, a timeout, or a
    missing output file. Never reports success without a real output file.
    """
    cmd = build_clip_command(input_path, output_path, start_seconds, duration_seconds)
    try:
        completed = run_ffmpeg_command(cmd, timeout=timeout, runner=runner)
    except TimeoutError as exc:
        raise RenderExecutionError(str(exc)) from exc
    if completed.returncode != 0:
        detail = _tail(completed.stderr.strip() or completed.stdout.strip()
                       or "FFmpeg produced no output")
        raise RenderExecutionError(
            f"FFmpeg clip exited with code {completed.returncode}: {detail}")
    if not os.path.exists(output_path):
        raise RenderExecutionError(
            f"FFmpeg exited 0 but the clip file {output_path!r} was not created.")
    return output_path
