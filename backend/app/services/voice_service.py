"""Voiceover: synthesise script audio via the configured TTS provider."""
import os
from sqlalchemy.orm import Session
from ..models.content import Project, Script
from ..models.production import Voiceover, JobStatus
from ..providers.tts import BaseTTSProvider, MockTTSProvider
from .storage_service import StorageService

VOICES = {"en": "en-US-AriaNeural", "es": "es-ES-ElviraNeural", "fr": "fr-FR-DeniseNeural", "de": "de-DE-KatjaNeural"}

def pick_voice(language: str) -> str:
    return VOICES.get(language, "en-US-AriaNeural")

async def generate_voiceover(db: Session, project: Project, script: Script,
                             tts: BaseTTSProvider | None = None, storage: StorageService | None = None) -> Voiceover:
    tts = tts or MockTTSProvider()
    storage = storage or StorageService()
    voice = pick_voice(script.language)
    vo = Voiceover(project_id=project.id, script_id=script.id, provider=tts.name,
                   voice=voice, language=script.language, status=JobStatus.RUNNING)
    db.add(vo); db.commit(); db.refresh(vo)
    try:
        tmp = f"/tmp/voiceover_{vo.id}.mp3"
        path = await tts.synthesize(script.body, voice=voice, language=script.language, out_path=tmp)
        key = storage.save_file(path, f"projects/{project.id}/voiceover_{vo.id}.mp3")
        vo.storage_key = key
        vo.duration_seconds = max(1.0, script.word_count / 150 * 60)
        vo.status = JobStatus.SUCCEEDED
    except Exception as exc:
        vo.status = JobStatus.FAILED
        raise RuntimeError(str(exc)) from exc
    finally:
        db.commit(); db.refresh(vo)
    return vo
