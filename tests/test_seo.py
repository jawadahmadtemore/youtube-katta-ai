"""SEO (real backend/app/services/seo_service.py).

Pure functions tested directly (no DB needed):
- seo_score(title, description, tags) -> float 0..100.
- build_chapters(total_seconds, scenes) -> [{"start": "MM:SS", "title": ...}].
"""
from backend.app.services.seo_service import build_chapters, seo_score


def test_seo_score_rewards_good_package():
    good = seo_score("How to Save Money in 2026: 7 Simple Steps That Work",
                     "A practical guide to saving money. " * 12 + "#money",
                     ["money", "saving", "budget", "finance", "tips"])
    poor = seo_score("x", "", [])
    assert 0 <= poor <= 100
    assert 0 <= good <= 100
    assert good > poor


def test_seo_score_empty_is_zero():
    assert seo_score("", "", []) == 0.0


def test_build_chapters_timestamps():
    chapters = build_chapters(600, ["Intro", "Budgeting", "Investing"])
    assert len(chapters) == 3
    assert chapters[0]["start"] == "00:00"
    assert chapters[1]["title"] == "Budgeting"
    assert all(":" in c["start"] for c in chapters)


def test_build_chapters_empty_scenes():
    assert build_chapters(600, []) == []
