"""Script generation: long-form + Shorts, hooks, CTA, multi-language, versioning."""
import math
from sqlalchemy.orm import Session
from ..models.content import Project, Script, ScriptVersion
from ..providers.llm import BaseLLMProvider, MockLLMProvider

HOOKS = [
    "Stop scrolling — this changes how you think about {topic}.",
    "Most people get {topic} wrong. Here is the fix.",
    "In the next {minutes} minutes you will learn {topic} properly.",
]
CTA = "\n\nIf this helped, subscribe and turn on notifications — the next video goes deeper."

def estimate_duration_seconds(word_count: int, wpm: int = 150) -> int:
    return math.ceil(word_count / wpm * 60)

def build_script_text(topic: str, brief: str, target_words: int, fmt: str, language: str) -> str:
    if fmt == "short":
        return (f"HOOK: {HOOKS[0].format(topic=topic)}\n\n"
                f"{brief[:600]}\n\nCTA: Follow for part 2.")
    sections = [
        f"INTRO — {HOOKS[1].format(topic=topic)}",
        f"PART 1 — The core idea. {brief[:400]}",
        "PART 2 — Step by step: first do the simple version, then refine it, then check the result.",
        "PART 3 — Mistakes to avoid and a real example.",
        "OUTRO — Recap and next step." + CTA,
    ]
    body = "\n\n".join(sections)
    # Pad/truncate deterministically toward target length for the mock path.
    words = body.split()
    if len(words) < target_words:
        filler = ("This matters because the details compound: small choices early "
                  "change the outcome later. Keep the process simple, repeatable, and honest. ")
        while len(words) < target_words:
            words += filler.split()
    return " ".join(words[:max(target_words, len(words))]) if fmt == "long_form" else body

async def generate_script(db: Session, project: Project, llm: BaseLLMProvider | None = None,
                          fmt: str = "long_form", language: str = "en", brief: str = "",
                          target_words: int = 1200, title: str = "") -> Script:
    llm = llm or MockLLMProvider()
    topic = title or project.title
    prompt = f"Write a {fmt} YouTube script in {language} about: {topic}. Brief: {brief[:1000]}. Target {target_words} words, with hook and CTA."
    try:
        result = await llm.complete(prompt, system="You are a YouTube scriptwriter.")
        body = result.text if len(result.text.split()) > 100 else build_script_text(topic, brief, target_words, fmt, language)
    except Exception:
        body = build_script_text(topic, brief, target_words, fmt, language)
    script = Script(project_id=project.id, title=topic, body=body, format=fmt,
                    language=language, word_count=len(body.split()), version=1)
    db.add(script); db.commit(); db.refresh(script)
    db.add(ScriptVersion(script_id=script.id, version=1, body=body, change_note="Initial version"))
    db.commit()
    return script

def create_version(db: Session, script: Script, body: str, note: str = "") -> ScriptVersion:
    script.version += 1
    script.body = body; script.word_count = len(body.split())
    version = ScriptVersion(script_id=script.id, version=script.version, body=body, change_note=note)
    db.add(version); db.commit(); db.refresh(script)
    return version
