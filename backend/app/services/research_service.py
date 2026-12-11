"""Research: fetch URLs, extract text, build outline + brief."""
import re
from urllib.parse import urlparse
import httpx
from sqlalchemy.orm import Session
from ..models.content import Project, Research

STOPWORDS = {"the","a","an","and","or","of","to","in","on","for","with","is","are","how","why","what"}

def extract_keywords(text: str, limit: int = 12) -> list[str]:
    words = re.findall(r"[a-z][a-z\-]{2,}", text.lower())
    freq: dict[str, int] = {}
    for word in words:
        if word not in STOPWORDS:
            freq[word] = freq.get(word, 0) + 1
    return [w for w, _ in sorted(freq.items(), key=lambda kv: -kv[1])[:limit]]

def strip_html(html: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()

async def fetch_url(url: str, timeout: float = 15.0) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {parsed.scheme}")
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        resp = await client.get(url, headers={"User-Agent": "YouTube-AI-Autopilot/1.0"})
        resp.raise_for_status()
        return strip_html(resp.text)[:20000]

def build_outline(topic: str, keywords: list[str], source_text: str = "") -> list[dict]:
    sections = [
        {"title": f"Hook: {topic}", "points": ["Open with the core promise", "State who this is for"]},
        {"title": "Context and background", "points": keywords[:3] or ["Key background"]},
        {"title": "Main content", "points": keywords[3:7] or ["Step 1", "Step 2", "Step 3"]},
        {"title": "Examples and proof", "points": ["Concrete example", "Common mistake to avoid"]},
        {"title": "Summary and CTA", "points": ["Recap the takeaway", "Call to action"]},
    ]
    return sections

def build_brief(topic: str, keywords: list[str], sources: list[dict]) -> str:
    lines = [f"Research brief: {topic}", "", f"Keywords: {', '.join(keywords)}", ""]
    for s in sources:
        lines.append(f"- {s.get('url','')}: {s.get('excerpt','')[:200]}")
    return "\n".join(lines)

async def run_research(db: Session, project: Project, topic: str, urls: list[str], keywords: list[str]) -> Research:
    sources: list[dict] = []
    combined = topic + " " + " ".join(keywords)
    for url in urls[:5]:
        try:
            text = await fetch_url(url)
            sources.append({"url": url, "excerpt": text[:500]})
            combined += " " + text[:5000]
        except Exception as exc:
            sources.append({"url": url, "error": str(exc)})
    found = extract_keywords(combined)
    all_kw = list(dict.fromkeys([*keywords, *found]))
    research = Research(project_id=project.id, sources=sources,
        outline=build_outline(topic, all_kw, combined), brief=build_brief(topic, all_kw, sources), keywords=all_kw)
    db.add(research); db.commit(); db.refresh(research)
    return research
