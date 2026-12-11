"""Storyboard: split a script into timed scenes and build a timeline."""
import re
from sqlalchemy.orm import Session
from ..models.content import Project, Script, Storyboard, Scene

def split_into_scenes(script_body: str, target_seconds: int = 600) -> list[dict]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", script_body) if p.strip()]
    if not paragraphs:
        paragraphs = [script_body] if script_body else ["Intro"]
    per_scene = max(5.0, target_seconds / len(paragraphs))
    scenes = []
    for i, para in enumerate(paragraphs):
        scenes.append({
            "index": i,
            "narration": para[:1000],
            "visual_prompt": f"Cinematic b-roll illustrating: {para[:120]}",
            "duration_seconds": round(per_scene, 1),
        })
    return scenes

def build_storyboard(db: Session, project: Project, script: Script) -> Storyboard:
    scenes = split_into_scenes(script.body, project.target_duration_seconds)
    total = int(sum(s["duration_seconds"] for s in scenes))
    board = Storyboard(project_id=project.id, script_id=script.id, timeline=scenes, total_duration_seconds=total)
    db.add(board); db.commit(); db.refresh(board)
    for s in scenes:
        db.add(Scene(storyboard_id=board.id, index=s["index"], narration=s["narration"],
                     visual_prompt=s["visual_prompt"], duration_seconds=s["duration_seconds"]))
    db.commit(); db.refresh(board)
    return board
