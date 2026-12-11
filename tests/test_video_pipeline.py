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
