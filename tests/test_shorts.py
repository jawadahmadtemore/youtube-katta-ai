"""YouTube Shorts (Step 5, v1.1): Shorts script variant, 9:16 preset,
auto-clip helper + API endpoint, and the is_shorts flag on
projects / render jobs. All FFmpeg execution is mocked -- no real
binary is needed for these tests."""
import subprocess
from pathlib import Path

import pytest

from backend.app.models.content import Project
from backend.app.models.production import JobStatus
from backend.app.services import video_service
from backend.app.services.script_service import (
    SHORTS_FORMAT, SHORTS_MAX_SECONDS, SHORTS_MAX_WORDS,
    build_script_text, estimate_duration_seconds, generate_shorts_script)
from backend.app.services.video_service import (
    FFmpegNotFoundError, RenderExecutionError, build_auto_clip_commands,
    build_clip_command, create_short_clip, create_shorts_render_job,
    plan_short_clips, shorts_render_preset)


class FakeRunner:
    """Stand-in for subprocess.run: writes the output file (last argv)."""

    def __init__(self, returncode=0, stderr=""):
        self.returncode = returncode
        self.stderr = stderr
        self.calls: list[list[str]] = []

    def __call__(self, cmd, **kwargs):
        self.calls.append(list(cmd))
        Path(cmd[-1]).write_bytes(b"fake-clip-bytes")
        return subprocess.CompletedProcess(cmd, self.returncode, stderr=self.stderr)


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
def project(db_session):
    p = Project(organization_id=1, owner_id=1, title="Shorts test project")
    db_session.add(p)
    db_session.commit()
    db_session.refresh(p)
    return p


@pytest.fixture()
def fake_ffmpeg(monkeypatch):
    monkeypatch.setattr(video_service, "resolve_ffmpeg_path",
                        lambda: "/fake/bin/ffmpeg")


# --- Shorts script variant -------------------------------------------------

def test_shorts_script_text_is_hook_beat_cta_under_60s():
    body = build_script_text("saving money", "a simple budgeting brief",
                             target_words=150, fmt=SHORTS_FORMAT, language="en")
    assert body.startswith("HOOK:")
    assert "CTA:" in body
    assert len(body.split()) <= SHORTS_MAX_WORDS
    assert estimate_duration_seconds(len(body.split())) <= SHORTS_MAX_SECONDS


def test_shorts_script_caps_long_brief():
    long_brief = "word " * 500
    body = build_script_text("topic", long_brief, target_words=150,
                             fmt=SHORTS_FORMAT, language="en")
    assert len(body.split()) <= SHORTS_MAX_WORDS


async def test_generate_shorts_script_is_shorts_and_under_60s(db_session, project):
    script = await generate_shorts_script(db_session, project, brief="save money fast")
    assert script.format == SHORTS_FORMAT
    assert script.word_count <= SHORTS_MAX_WORDS
    assert estimate_duration_seconds(script.word_count) <= SHORTS_MAX_SECONDS


async def test_generate_shorts_script_clamps_big_target_words(db_session, project):
    script = await generate_shorts_script(db_session, project, target_words=5000)
    assert script.format == SHORTS_FORMAT
    assert script.word_count <= SHORTS_MAX_WORDS


# --- 9:16 preset + Shorts render job ---------------------------------------

def test_shorts_render_preset_is_9_16():
    preset = shorts_render_preset()
    assert preset == {"aspect_ratio": "9:16", "resolution": "1080x1920",
                      "fps": 30, "max_duration_seconds": 60}


def test_create_shorts_render_job(db_session, project):
    job = create_shorts_render_job(db_session, project)
    assert job.is_shorts is True
    assert job.aspect_ratio == "9:16"
    assert job.resolution == "1080x1920"
    assert job.status == JobStatus.QUEUED
    assert "1080:1920" in job.ffmpeg_command or "1080x1920" in job.ffmpeg_command


# --- auto-clip helper ------------------------------------------------------

def test_build_clip_command_is_vertical_trim():
    cmd = build_clip_command("/tmp/long.mp4", "/tmp/clip.mp4", 30, 45)
    assert cmd[0] == "ffmpeg"
    assert "-ss" in cmd and "30" in cmd
    assert "-t" in cmd and "45" in cmd
    assert cmd[-1] == "/tmp/clip.mp4"
    joined = " ".join(cmd)
    assert "scale=1080:1920" in joined and "crop=1080:1920" in joined
    assert "libx264" in cmd


def test_build_clip_command_rejects_over_60s():
    with pytest.raises(ValueError, match="60 seconds"):
        build_clip_command("/tmp/long.mp4", "/tmp/clip.mp4", 0, 61)
    with pytest.raises(ValueError):
        build_clip_command("/tmp/long.mp4", "/tmp/clip.mp4", 0, 0)
    with pytest.raises(ValueError):
        build_clip_command("/tmp/long.mp4", "/tmp/clip.mp4", -5, 30)


def test_plan_short_clips_splits_long_video():
    assert plan_short_clips(150) == [(0, 60), (60, 60), (120, 30)]
    assert plan_short_clips(45) == [(0, 45)]
    assert plan_short_clips(60) == [(0, 60)]
    assert plan_short_clips(61) == [(0, 60), (60, 1)]
    with pytest.raises(ValueError):
        plan_short_clips(0)
    with pytest.raises(ValueError):
        plan_short_clips(120, clip_seconds=90)


def test_build_auto_clip_commands_one_per_segment():
    cmds = build_auto_clip_commands("/tmp/long.mp4", "/tmp/clip", 150)
    assert len(cmds) == 3
    assert cmds[0][-1] == "/tmp/clip_part1.mp4"
    assert cmds[2][-1] == "/tmp/clip_part3.mp4"
    assert [float(c[c.index("-t") + 1]) for c in cmds] == [60, 60, 30]
    assert [float(c[c.index("-ss") + 1]) for c in cmds] == [0, 60, 120]
    assert all(c[0] == "ffmpeg" for c in cmds)


def test_create_short_clip_writes_output(fake_ffmpeg, tmp_path):
    out = str(tmp_path / "clip.mp4")
    runner = FakeRunner()
    result = create_short_clip("/tmp/long.mp4", out, 10, 30, runner=runner)
    assert result == out
    assert Path(out).exists()
    assert runner.calls and runner.calls[0][0] == "/fake/bin/ffmpeg"


def test_create_short_clip_nonzero_exit_raises(fake_ffmpeg, tmp_path):
    out = str(tmp_path / "clip.mp4")
    runner = FakeRunner(returncode=1, stderr="invalid input")
    with pytest.raises(RenderExecutionError, match="code 1"):
        create_short_clip("/tmp/long.mp4", out, 0, 30, runner=runner)


# --- is_shorts flag: model + API -------------------------------------------

def test_project_is_shorts_defaults_false_and_persists(db_session, project):
    assert project.is_shorts is False
    project.is_shorts = True
    db_session.commit()
    db_session.refresh(project)
    assert project.is_shorts is True


def _make_project_via_api(authed_client, is_shorts=True):
    client, token, _ = authed_client
    from tests.conftest import auth_headers
    r = client.post("/api/v1/projects", json={"title": "Shorts project",
                                              "is_shorts": is_shorts},
                    headers=auth_headers(token))
    assert r.status_code == 201, r.text
    return client, token, r.json()


def test_api_create_project_with_shorts_flag(authed_client):
    _, _, data = _make_project_via_api(authed_client, is_shorts=True)
    assert data["is_shorts"] is True
    _, _, plain = _make_project_via_api(authed_client, is_shorts=False)
    assert plain["is_shorts"] is False


def test_api_patch_project_shorts_flag(authed_client):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=False)
    r = client.patch(f"/api/v1/projects/{data['id']}", json={"is_shorts": True},
                     headers=auth_headers(token))
    assert r.status_code == 200, r.text
    assert r.json()["is_shorts"] is True


def test_api_shorts_script_endpoint(authed_client):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/scripts",
                    json={"title": "Save money fast", "brief": "three quick tips",
                          "target_words": 500},
                    headers=auth_headers(token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["format"] == SHORTS_FORMAT
    assert body["word_count"] <= SHORTS_MAX_WORDS


def test_api_shorts_render_endpoint(authed_client):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/renders",
                    json={}, headers=auth_headers(token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_shorts"] is True
    assert body["aspect_ratio"] == "9:16"
    assert body["resolution"] == "1080x1920"


def test_api_render_create_with_shorts_flag(authed_client):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=False)
    r = client.post(f"/api/v1/projects/{data['id']}/renders",
                    json={"aspect_ratio": "9:16", "is_shorts": True},
                    headers=auth_headers(token))
    assert r.status_code == 201, r.text
    assert r.json()["is_shorts"] is True
    assert r.json()["attempts"] == 0


def _fake_run_ffmpeg(monkeypatch, returncode=0, stderr=""):
    fake = FakeRunner(returncode=returncode, stderr=stderr)
    monkeypatch.setattr(video_service, "run_ffmpeg_command",
                        lambda cmd, timeout=None, runner=None: fake(cmd))
    return fake


def test_api_clip_endpoint_single_clip(authed_client, monkeypatch):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    fake = _fake_run_ffmpeg(monkeypatch)
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/clips",
                    json={"source_path": "/tmp/long.mp4", "start_seconds": 10,
                          "duration_seconds": 45},
                    headers=auth_headers(token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["duration_seconds"] == 45
    assert body["aspect_ratio"] == "9:16"
    assert Path(body["output_path"]).exists()
    assert fake.calls and fake.calls[0][0] == "ffmpeg"


def test_api_clip_endpoint_split_all(authed_client, monkeypatch):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    _fake_run_ffmpeg(monkeypatch)
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/clips",
                    json={"source_path": "/tmp/long.mp4", "split_all": True,
                          "total_duration_seconds": 150},
                    headers=auth_headers(token))
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["count"] == 3
    assert [c["duration_seconds"] for c in body["clips"]] == [60, 60, 30]
    assert all(Path(c["output_path"]).exists() for c in body["clips"])


def test_api_clip_endpoint_rejects_over_60s(authed_client, monkeypatch):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    _fake_run_ffmpeg(monkeypatch)
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/clips",
                    json={"source_path": "/tmp/long.mp4", "duration_seconds": 90},
                    headers=auth_headers(token))
    assert r.status_code == 422, r.text
    assert "60" in r.json()["detail"]


def test_api_clip_endpoint_missing_ffmpeg_is_503(authed_client, monkeypatch):
    from tests.conftest import auth_headers
    client, token, data = _make_project_via_api(authed_client, is_shorts=True)
    monkeypatch.setattr(
        video_service, "run_ffmpeg_command",
        lambda *a, **k: (_ for _ in ()).throw(
            FFmpegNotFoundError("ffmpeg binary not found: install FFmpeg")))
    r = client.post(f"/api/v1/projects/{data['id']}/shorts/clips",
                    json={"source_path": "/tmp/long.mp4", "duration_seconds": 30},
                    headers=auth_headers(token))
    assert r.status_code == 503, r.text
    assert "ffmpeg" in r.json()["detail"].lower()
