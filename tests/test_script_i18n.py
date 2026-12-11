"""Script i18n (Step 7a, v1.1): Pashto/Dari script-generation prompts.

Pure prompt tests need no DB; the generate_script test uses an in-memory
SQLite DB with a minimal org/user/project, plus a recording LLM that
captures the exact prompt handed to the provider.
"""
import pytest

from backend.app.providers.llm import LLMResult
from backend.app.services.script_service import (
    build_script_prompt, build_script_text, normalize_language)


def test_pashto_prompt_instructs_pashto_script():
    prompt = build_script_prompt("saving money", "a budgeting brief", 300, "long_form", "ps")
    assert "Pashto" in prompt
    assert "entire script in Pashto" in prompt
    assert "saving money" in prompt


def test_dari_prompt_instructs_dari_script():
    prompt = build_script_prompt("saving money", "a budgeting brief", 300, "long_form", "fa")
    assert "Dari" in prompt
    assert "entire script in Dari" in prompt
    assert "saving money" in prompt


def test_english_prompt_unchanged_in_spirit():
    prompt = build_script_prompt("saving money", "a budgeting brief", 300, "long_form", "en")
    assert "English" in prompt
    assert "entire script in English" in prompt


def test_language_aliases_normalize():
    assert normalize_language("pashto") == "ps"
    assert normalize_language("fa-IR") == "fa"
    assert normalize_language("dari") == "fa"
    assert normalize_language("xx-unknown") == "en"
    assert normalize_language("") == "en"
    assert normalize_language(None) == "en"
    assert build_script_prompt("t", "b", 100, "short", "Pashto").startswith(
        "Write a short YouTube script in Pashto")


def test_offline_fallback_uses_localized_section_labels():
    ps_body = build_script_text("saving money", "brief", 300, "long_form", "ps")
    assert "پیژندنه" in ps_body  # Pashto "INTRO"
    fa_body = build_script_text("saving money", "brief", 300, "long_form", "fa")
    assert "مقدمه" in fa_body  # Dari "INTRO"
    en_body = build_script_text("saving money", "brief", 300, "long_form", "en")
    assert "INTRO" in en_body


class RecordingLLM:
    """Captures the prompt; returns a long enough body to skip the fallback."""

    def __init__(self):
        self.prompts: list[str] = []

    async def complete(self, prompt, system="", max_tokens=2000):
        self.prompts.append(prompt)
        return LLMResult(text=" ".join(["کلمه"] * 150), model="recording")


@pytest.fixture()
def db_session():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.base import Base
    import backend.app.models  # noqa: F401  (registers all tables)
    from backend.app.models.user import Organization, User
    from backend.app.models.content import Project

    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    org = Organization(name="Test Org", slug="test-org")
    session.add(org)
    session.flush()
    user = User(email="owner@example.com", hashed_password="x",
                organization_id=org.id)
    session.add(user)
    session.flush()
    project = Project(organization_id=org.id, owner_id=user.id,
                      title="Saving money", language="ps")
    session.add(project)
    session.commit()
    yield session, project
    session.close()


async def test_generate_script_sends_pashto_prompt_to_llm(db_session):
    from backend.app.services.script_service import generate_script

    db, project = db_session
    llm = RecordingLLM()
    script = await generate_script(db, project, llm=llm, language="ps",
                                   brief="a budgeting brief", target_words=120)
    assert script.language == "ps"
    assert len(llm.prompts) == 1
    assert "Pashto" in llm.prompts[0]
    assert "entire script in Pashto" in llm.prompts[0]
