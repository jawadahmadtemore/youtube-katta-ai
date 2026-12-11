"""Video pipeline (real backend/app/services/video_service.py).

- ASPECT_RATIOS: {"16:9": (1920, 1080), "9:16": (1080, 1920),
  "1:1": (1080, 1080)}; resolution_for() formats them.
- build_ffmpeg_command() builds (never runs) an FFmpeg slideshow
  command; empty image list raises ValueError.
- RenderState: queued/rendering/succeeded/failed; transition() enforces
  the JobStatus machine (QUEUED->RUNNING->SUCCEEDED/FAILED, etc.).
"""
import pytest

from backend.app.models.production import JobStatus, RenderJob
from backend.app.services.video_service import (
    ASPECT_RATIOS, RenderState, build_ffmpeg_command, resolution_for,
    transition)


def test_aspect_ratios_and_resolutions():
    assert ASPECT_RATIOS == {"16:9": (1920, 1080), "9:16": (1080, 1920),
                             "1:1": (1080, 1080)}
    assert resolution_for("16:9") == "1920x1080"
    assert resolution_for("9:16") == "1080x1920"
    assert resolution_for("1:1") == "1080x1080"


def test_ffmpeg_command_builds_slideshow():
    cmd = build_ffmpeg_command(["/tmp/a.png", "/tmp/b.png"], "/tmp/v.mp3",
                               "/tmp/out.mp4", aspect_ratio="9:16")
    assert cmd[0] == "ffmpeg"
    assert "1080:1920" in " ".join(cmd) or "1080" in cmd
    assert cmd[-1] == "/tmp/out.mp4"


def test_ffmpeg_command_requires_images():
    with pytest.raises(ValueError):
        build_ffmpeg_command([], "/tmp/v.mp3", "/tmp/out.mp4")


def test_render_states():
    assert {s.value for s in RenderState} == {
        "queued", "rendering", "succeeded", "failed"}


def test_transition_enforces_state_machine():
    job = RenderJob(status=JobStatus.QUEUED)
    transition(job, JobStatus.RUNNING)
    assert job.status == JobStatus.RUNNING
    transition(job, JobStatus.SUCCEEDED)
    assert job.status == JobStatus.SUCCEEDED
    with pytest.raises(ValueError):
        transition(job, JobStatus.RUNNING)  # terminal state
    failed = RenderJob(status=JobStatus.FAILED)
    transition(failed, JobStatus.QUEUED)  # retry is allowed
    assert failed.status == JobStatus.QUEUED


# ---------------------------------------------------------------------------
# Step 2 (v1.1): real render execution -- mocked subprocess, no real binary
# ---------------------------------------------------------------------------
import shlex
import subprocess
from pathlib import Path

from backend.app.services import video_service
from backend.app.services.video_service import (
    FFmpegNotFoundError, MAX_RENDER_ATTEMPTS, RenderExecutionError,
    create_render_job, execute_render_job, resolve_ffmpeg_path,
    run_ffmpeg_command)


@pytest.fixture()
def db_session():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.base import Base
    import backend.app.models  # noqa: F401  (registers all tables)

    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture()
def fake_ffmpeg(monkeypatch):
    """Pretend the binary exists at a fake path so no real ffmpeg is needed."""
    monkeypatch.setattr(video_service, "resolve_ffmpeg_path",
                        lambda: "/fake/bin/ffmpeg")


class FakeRunner:
    """Stand-in for subprocess.run: records commands, optionally writes
    the output file (last argv element) like a real ffmpeg would."""

    def __init__(self, returncode=0, stderr="", stdout="",
                 write_output=True, exc=None):
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout
        self.write_output = write_output
        self.exc = exc
        self.calls: list[list[str]] = []

    def __call__(self, cmd, **kwargs):
        self.calls.append(list(cmd))
        if self.exc is not None:
            raise self.exc
        # Only "write" the output when the last arg is an output file, not
        # a flag (e.g. the ["ffmpeg", "-version"] probe must not create a
        # file literally named "-version" in the working directory).
        if self.write_output and not cmd[-1].startswith("-"):
            Path(cmd[-1]).write_bytes(b"fake-video-bytes")
        return subprocess.CompletedProcess(cmd, self.returncode,
                                           stdout=self.stdout, stderr=self.stderr)


def _make_job(db_session, tmp_path, **kwargs):
    job = RenderJob(project_id=1, status=JobStatus.QUEUED, **kwargs)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)
    out = str(tmp_path / f"render_{job.id}.mp4")
    job.ffmpeg_command = shlex.join(
        build_ffmpeg_command(["/tmp/a.png"], "/tmp/v.mp3", out))
    job.output_key = out
    db_session.commit()
    return job


def test_execute_render_success(fake_ffmpeg, db_session, tmp_path):
    job = _make_job(db_session, tmp_path)
    runner = FakeRunner(returncode=0)
    result = execute_render_job(db_session, job, runner=runner)
    assert result.status == JobStatus.SUCCEEDED
    assert result.progress == 100.0
    assert result.attempts == 1
    assert result.output_key.endswith(".mp4")
    assert Path(result.output_key).exists()
    assert runner.calls and runner.calls[0][0] == "/fake/bin/ffmpeg"


def test_execute_render_missing_ffmpeg_fails_clearly(db_session, tmp_path, monkeypatch):
    job = _make_job(db_session, tmp_path)
    monkeypatch.setattr(video_service, "resolve_ffmpeg_path",
                        lambda: (_ for _ in ()).throw(
                            FFmpegNotFoundError("ffmpeg binary not found: install FFmpeg")))
    runner = FakeRunner()
    with pytest.raises(RenderExecutionError, match="ffmpeg"):
        execute_render_job(db_session, job, runner=runner)
    db_session.refresh(job)
    assert job.status == JobStatus.FAILED
    assert "ffmpeg" in job.error.lower()
    assert runner.calls == []  # never invoked: no fake success possible
    assert job.progress == 10.0  # stuck at "started", never 100


def test_resolve_ffmpeg_path_missing(monkeypatch):
    monkeypatch.setattr(video_service.shutil, "which", lambda *a, **k: None)
    with pytest.raises(FFmpegNotFoundError, match="ffmpeg binary not found"):
        resolve_ffmpeg_path()


def test_execute_render_nonzero_exit_fails_with_stderr(fake_ffmpeg, db_session, tmp_path):
    job = _make_job(db_session, tmp_path)
    runner = FakeRunner(returncode=1, stderr="x264 encoder crashed: boom")
    with pytest.raises(RenderExecutionError, match="code 1"):
        execute_render_job(db_session, job, runner=runner)
    db_session.refresh(job)
    assert job.status == JobStatus.FAILED
    assert "boom" in job.error
    assert job.attempts == 1


def test_execute_render_timeout_fails(fake_ffmpeg, db_session, tmp_path):
    job = _make_job(db_session, tmp_path)
    runner = FakeRunner(exc=subprocess.TimeoutExpired(["ffmpeg"], 5))
    with pytest.raises(RenderExecutionError, match="timed out"):
        execute_render_job(db_session, job, timeout=5, runner=runner)
    db_session.refresh(job)
    assert job.status == JobStatus.FAILED
    assert "timed out" in job.error


def test_execute_render_zero_exit_without_output_file_is_failure(fake_ffmpeg, db_session, tmp_path):
    job = _make_job(db_session, tmp_path)
    runner = FakeRunner(returncode=0, write_output=False)
    with pytest.raises(RenderExecutionError, match="not created"):
        execute_render_job(db_session, job, runner=runner)
    db_session.refresh(job)
    assert job.status == JobStatus.FAILED  # never fake success on rc 0 alone


def test_execute_render_rejects_terminal_job(fake_ffmpeg, db_session, tmp_path):
    job = _make_job(db_session, tmp_path)
    job.status = JobStatus.SUCCEEDED
    db_session.commit()
    with pytest.raises(ValueError, match="Cannot execute"):
        execute_render_job(db_session, job, runner=FakeRunner())


def test_run_ffmpeg_command_uses_configured_binary(monkeypatch):
    runner = FakeRunner()
    monkeypatch.setattr(video_service, "resolve_ffmpeg_path",
                        lambda: "/opt/ffmpeg/bin/ffmpeg")
    completed = run_ffmpeg_command(["ffmpeg", "-version"], runner=runner)
    assert completed.returncode == 0
    assert runner.calls[0][0] == "/opt/ffmpeg/bin/ffmpeg"


def test_create_render_job_shorts_flag(db_session):
    from backend.app.models.content import Project
    project = Project(organization_id=1, owner_id=1, title="Short test")
    db_session.add(project)
    db_session.commit()
    job = create_render_job(db_session, project, aspect_ratio="9:16", is_shorts=True)
    assert job.is_shorts is True
    assert job.aspect_ratio == "9:16"
    assert job.resolution == "1080x1920"
    assert job.attempts == 0


class _RetryRaised(Exception):
    def __init__(self, countdown):
        self.countdown = countdown


def test_render_task_retries_twice_then_gives_up(db_session, tmp_path, monkeypatch, fake_ffmpeg):
    """Celery task: failing renders retry with backoff (60s, 120s) and stop
    after MAX_RENDER_ATTEMPTS (3) executions -- no infinite retry loop."""
    from backend.app.workers import tasks as tasks_mod
    from backend.app.workers.tasks import run_render_task

    job = _make_job(db_session, tmp_path)
    job_id, project_id, output_key = job.id, job.project_id, job.output_key
    # The task owns its session (and closes it): give it a fresh session
    # on the same engine instead of sharing the fixture's session.
    from sqlalchemy.orm import sessionmaker
    TaskSession = sessionmaker(bind=db_session.get_bind())
    monkeypatch.setattr(tasks_mod, "SessionLocal", TaskSession)
    monkeypatch.setattr(video_service, "run_ffmpeg_command",
                        lambda *a, **k: subprocess.CompletedProcess(
                            list(a[0]) if a else [], 1, stderr="boom"))
    monkeypatch.setattr(run_render_task, "retry",
                        lambda exc=None, countdown=None: (_ for _ in ()).throw(
                            _RetryRaised(countdown)))

    def _fresh_job():
        db_session.expire_all()
        return db_session.get(RenderJob, job_id)

    with pytest.raises(_RetryRaised) as exc1:
        run_render_task(project_id, job_id)
    assert exc1.value.countdown == 60
    job = _fresh_job()
    assert job.status == JobStatus.FAILED and job.attempts == 1

    with pytest.raises(_RetryRaised) as exc2:
        run_render_task(project_id, job_id)
    assert exc2.value.countdown == 120
    job = _fresh_job()
    assert job.attempts == 2

    result = run_render_task(project_id, job_id)  # 3rd attempt: no retry
    assert result["status"] == "failed"
    assert result["attempts"] == MAX_RENDER_ATTEMPTS
    job = _fresh_job()
    assert job.status == JobStatus.FAILED and job.attempts == 3


def test_render_task_success_returns_output(db_session, tmp_path, monkeypatch, fake_ffmpeg):
    from backend.app.workers import tasks as tasks_mod
    from backend.app.workers.tasks import run_render_task

    job = _make_job(db_session, tmp_path)
    job_id, project_id, output_key = job.id, job.project_id, job.output_key
    from sqlalchemy.orm import sessionmaker
    TaskSession = sessionmaker(bind=db_session.get_bind())
    monkeypatch.setattr(tasks_mod, "SessionLocal", TaskSession)
    fake = FakeRunner(returncode=0)
    monkeypatch.setattr(video_service, "run_ffmpeg_command",
                        lambda cmd, timeout=None, runner=None: fake(cmd))
    result = run_render_task(project_id, job_id)
    assert result["status"] == "succeeded"
    assert result["attempts"] == 1
    assert result["output_key"] == output_key


def test_render_task_missing_job(db_session, monkeypatch):
    from backend.app.workers import tasks as tasks_mod
    from backend.app.workers.tasks import run_render_task

    from sqlalchemy.orm import sessionmaker
    TaskSession = sessionmaker(bind=db_session.get_bind())
    monkeypatch.setattr(tasks_mod, "SessionLocal", TaskSession)
    assert run_render_task(1, 9999) == {"error": "render job not found"}
