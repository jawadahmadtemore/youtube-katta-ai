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

#: YouTube Shorts format name (distinct from the legacy "short" format).
SHORTS_FORMAT = "shorts"
#: A Short is at most 60 seconds; at ~150 wpm that is ~150 words.
SHORTS_MAX_SECONDS = 60
SHORTS_MAX_WORDS = 150
SHORTS_CTA = "Follow for part 2."


def _cap_shorts_body(body: str) -> str:
    """Truncate a Shorts script to SHORTS_MAX_WORDS so it stays <= 60s."""
    words = body.split()
    if len(words) > SHORTS_MAX_WORDS:
        words = words[:SHORTS_MAX_WORDS]
    return " ".join(words)

# Canonical language codes accepted by the script engine. Aliases let callers
# pass a full name or a BCP-47 tag ("fa-IR", "ps-AF") and still get the
# right prompt; anything unknown falls back to English.
LANGUAGE_ALIASES = {
    "en": "en", "english": "en", "en-us": "en", "en-gb": "en",
    "ps": "ps", "pashto": "ps", "pushto": "ps", "ps-af": "ps",
    "fa": "fa", "dari": "fa", "farsi": "fa", "fa-ir": "fa", "fa-af": "fa",
}
LANGUAGE_NAMES = {"en": "English", "ps": "Pashto", "fa": "Dari"}

def normalize_language(language: str | None) -> str:
    """Map any accepted language input to a canonical code ('en'/'ps'/'fa')."""
    if not language:
        return "en"
    return LANGUAGE_ALIASES.get(str(language).strip().lower(), "en")

# Per-language LLM prompt templates (Step 7, v1.1). Each one names the
# language explicitly and instructs the model to write the WHOLE script in
# that language, so language='ps'/'fa' can no longer silently produce English.
LANGUAGE_PROMPTS = {
    "en": (
        "Write a {fmt} YouTube script in English about: {topic}. "
        "Brief: {brief}. Target {target_words} words, with a strong hook "
        "and a clear call to action. Write the entire script in English."
    ),
    "ps": (
        "Write a {fmt} YouTube script in Pashto (پښتو) about: {topic}. "
        "Brief: {brief}. Target {target_words} words, with a strong hook "
        "and a clear call to action. Write the entire script in Pashto — "
        "use natural, fluent Pashto in the Pashto script, as spoken in "
        "Afghanistan, suitable for a Pashto-speaking YouTube audience. "
        "Do not write any part of the script in English."
    ),
    "fa": (
        "Write a {fmt} YouTube script in Dari (دری) about: {topic}. "
        "Brief: {brief}. Target {target_words} words, with a strong hook "
        "and a clear call to action. Write the entire script in Dari "
        "(Afghan Persian) — use natural, fluent Dari, as spoken in "
        "Afghanistan, suitable for a Dari-speaking YouTube audience. "
        "Do not write any part of the script in English."
    ),
}

def build_script_prompt(topic: str, brief: str, target_words: int, fmt: str,
                        language: str = "en") -> str:
    """Build the LLM prompt for a script, in the requested language."""
    lang = normalize_language(language)
    template = LANGUAGE_PROMPTS[lang]
    return template.format(fmt=fmt, topic=topic, brief=brief[:1000],
                           target_words=target_words)

# Section headings used by the deterministic mock/offline fallback in
# build_script_text, so even the no-LLM path honours the language.
SECTION_LABELS = {
    "en": {"intro": "INTRO", "part": "PART", "outro": "OUTRO"},
    "ps": {"intro": "پیژندنه", "part": "برخه", "outro": "پای"},
    "fa": {"intro": "مقدمه", "part": "بخش", "outro": "پایان"},
}

def estimate_duration_seconds(word_count: int, wpm: int = 150) -> int:
    return math.ceil(word_count / wpm * 60)

def build_script_text(topic: str, brief: str, target_words: int, fmt: str, language: str) -> str:
    lang = normalize_language(language)
    labels = SECTION_LABELS[lang]
    if fmt == SHORTS_FORMAT:
        # One hook, one tight beat, one CTA -- capped so the read stays <= 60s.
        body = (f"HOOK: {HOOKS[0].format(topic=topic)}\n\n"
                f"{brief[:400]}\n\nCTA: {SHORTS_CTA}")
        return _cap_shorts_body(body)
    if fmt == "short":
        return (f"HOOK: {HOOKS[0].format(topic=topic)}\n\n"
                f"{brief[:600]}\n\nCTA: Follow for part 2.")
    sections = [
        f"{labels['intro']} — {HOOKS[1].format(topic=topic)}",
        f"{labels['part']} 1 — The core idea. {brief[:400]}",
        f"{labels['part']} 2 — Step by step: first do the simple version, then refine it, then check the result.",
        f"{labels['part']} 3 — Mistakes to avoid and a real example.",
        f"{labels['outro']} — Recap and next step." + CTA,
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
    language = normalize_language(language)
    if fmt == SHORTS_FORMAT:
        # A Short is at most 60 seconds: cap the word target and tell the
        # model to keep it punchy and vertical-first.
        target_words = min(target_words, SHORTS_MAX_WORDS)
    prompt = build_script_prompt(topic, brief, target_words, fmt, language)
    if fmt == SHORTS_FORMAT:
        prompt += (" Keep it under 60 seconds when read aloud (about "
                   f"{SHORTS_MAX_WORDS} words maximum), punchy, one idea only, "
                   "with a hook in the first 3 seconds.")
    try:
        result = await llm.complete(prompt, system="You are a YouTube scriptwriter.")
        body = result.text if len(result.text.split()) > 100 else build_script_text(topic, brief, target_words, fmt, language)
    except Exception:
        body = build_script_text(topic, brief, target_words, fmt, language)
    if fmt == SHORTS_FORMAT:
        # Enforce the <= 60s limit even when the LLM returns a longer draft.
        body = _cap_shorts_body(body)
    script = Script(project_id=project.id, title=topic, body=body, format=fmt,
                    language=language, word_count=len(body.split()), version=1)
    db.add(script); db.commit(); db.refresh(script)
    db.add(ScriptVersion(script_id=script.id, version=1, body=body, change_note="Initial version"))
    db.commit()
    return script


async def generate_shorts_script(db: Session, project: Project,
                                 llm: BaseLLMProvider | None = None,
                                 language: str = "en", brief: str = "",
                                 target_words: int = SHORTS_MAX_WORDS,
                                 title: str = "") -> Script:
    """Generate a YouTube Shorts script: format ``"shorts"``, <= 60 seconds.

    Thin wrapper over :func:`generate_script` with the Shorts format and
    the 150-word / 60-second cap; the returned script's estimated
    duration (``estimate_duration_seconds(word_count)``) is <= 60.
    """
    return await generate_script(db, project, llm=llm, fmt=SHORTS_FORMAT,
                                 language=language, brief=brief,
                                 target_words=min(target_words, SHORTS_MAX_WORDS),
                                 title=title)


def create_version(db: Session, script: Script, body: str, note: str = "") -> ScriptVersion:
    script.version += 1
    script.body = body; script.word_count = len(body.split())
    version = ScriptVersion(script_id=script.id, version=script.version, body=body, change_note=note)
    db.add(version); db.commit(); db.refresh(script)
    return version
