"""Script engine (real backend/app/services/script_service.py).

Pure functions tested directly (no DB needed):
- build_script_text(topic, brief, target_words, fmt, language):
  long-form returns INTRO/PART sections + CTA; "short" returns HOOK + CTA.
- estimate_duration_seconds(word_count, wpm=150).
- HOOKS / CTA constants are non-empty.
"""
from backend.app.services.script_service import (
    CTA, HOOKS, build_script_text, estimate_duration_seconds)


def test_long_form_script_has_sections_and_cta():
    body = build_script_text("saving money", "a simple budgeting brief",
                             target_words=300, fmt="long_form", language="en")
    assert "INTRO" in body
    assert "PART 1" in body
    assert "subscribe" in body.lower()
    assert len(body.split()) >= 300


def test_short_script_has_hook_and_cta():
    body = build_script_text("saving money", "brief", target_words=50,
                             fmt="short", language="en")
    assert body.startswith("HOOK:")
    assert "CTA:" in body


def test_estimate_duration_seconds():
    assert estimate_duration_seconds(150) == 60
    assert estimate_duration_seconds(300) == 120
    assert estimate_duration_seconds(75, wpm=150) == 30


def test_hooks_and_cta_present():
    assert len(HOOKS) >= 1
    assert all("{topic}" in h for h in HOOKS)
    assert "subscribe" in CTA.lower()
