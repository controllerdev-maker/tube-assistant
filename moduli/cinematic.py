"""Validated cinematic screenplay and storyboard generation."""
import json
from datetime import datetime, timezone
from moduli.ai_client import chat_ollama

class ScreenplayError(ValueError):
    pass

def validate_screenplay(data):
    title, logline, synopsis = (str(data.get(k, "")).strip() for k in ("title", "logline", "synopsis"))
    scenes, characters = data.get("scenes"), data.get("characters", [])
    if not title or not logline or not synopsis:
        raise ScreenplayError("title, logline and synopsis are required")
    if not isinstance(scenes, list) or not 4 <= len(scenes) <= 12:
        raise ScreenplayError("screenplay must contain 4–12 scenes")
    if not isinstance(characters, list) or len(characters) > 12:
        raise ScreenplayError("characters must be a list with at most 12 entries")
    clean_characters = []
    for c in characters:
        if not isinstance(c, dict) or not str(c.get("name", "")).strip():
            raise ScreenplayError("each character needs a name")
        clean_characters.append({k: str(c.get(k, "")).strip() for k in ("name", "role", "visual_identity", "voice")})
    clean_scenes = []
    for n, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise ScreenplayError(f"scene {n} must be an object")
        required = ("heading", "visual_prompt", "action", "camera", "narration")
        if any(not str(scene.get(k, "")).strip() for k in required):
            raise ScreenplayError(f"scene {n} is missing a required field")
        try:
            duration = int(scene.get("duration_seconds", 0))
        except (TypeError, ValueError):
            duration = 0
        if not 3 <= duration <= 30:
            raise ScreenplayError(f"scene {n} duration must be 3–30 seconds")
        dialogue = scene.get("dialogue", [])
        if not isinstance(dialogue, list):
            raise ScreenplayError(f"scene {n} dialogue must be a list")
        clean_dialogue = []
        for line in dialogue:
            if not isinstance(line, dict) or not str(line.get("speaker", "")).strip() or not str(line.get("text", "")).strip():
                raise ScreenplayError(f"scene {n} contains invalid dialogue")
            clean_dialogue.append({k: str(line.get(k, "natural" if k == "delivery" else "")).strip() for k in ("speaker", "text", "delivery")})
        clean_scenes.append({
            "number": n, "heading": str(scene["heading"]).strip(),
            "duration_seconds": duration, "visual_prompt": str(scene["visual_prompt"]).strip(),
            "action": str(scene["action"]).strip(), "camera": str(scene["camera"]).strip(),
            "narration": str(scene["narration"]).strip(), "dialogue": clean_dialogue,
            "sound_design": str(scene.get("sound_design", "")).strip(),
            "transition": str(scene.get("transition", "cut")).strip(),
        })
    return {
        "schema_version": 1, "title": title, "logline": logline, "synopsis": synopsis,
        "style": str(data.get("style", "cinematic 3D animation")).strip(),
        "characters": clean_characters, "scenes": clean_scenes,
        "estimated_duration_seconds": sum(s["duration_seconds"] for s in clean_scenes),
        "created_at": datetime.now(timezone.utc).isoformat(), "status": "draft",
    }

def generate_screenplay(topic, style="cinematic 3D animation"):
    topic = " ".join((topic or "").split())
    if not topic:
        raise ScreenplayError("a topic is required")
    prompt = f"""You are a senior animation film director and screenplay writer.
Create an original production-ready YouTube screenplay about: {topic}
Visual style: {style}. Maintain consistent recurring character designs.
Return ONLY valid JSON with keys title, logline, synopsis, style, characters, scenes.
characters: array of objects with name, role, visual_identity, voice.
scenes: 4–12 objects with heading, duration_seconds (3–30), visual_prompt,
action, camera, narration, dialogue (array of speaker/text/delivery objects),
sound_design, transition.
Every visual_prompt must be a self-contained generative video prompt with character
continuity, environment, lighting, composition and 16:9 framing; no text or logos.
Open with a strong visual hook, build a clear cause-and-effect story, end with payoff.
Dialogue must be natural and attributed to named characters. No stock-footage directions.
For hypothetical topics, do not present invented events as facts."""
    raw = (chat_ollama(prompt, max_tokens=8192) or "").strip()
    fence = chr(96) * 3
    if raw.startswith(fence):
        raw = raw.split("\n", 1)[-1].rsplit(fence, 1)[0].strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ScreenplayError(f"model returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ScreenplayError("model response must be a JSON object")
    return validate_screenplay(data)

def format_screenplay(data):
    lines = [
        data["title"],
        data["logline"],
        "",
        "SYNOPSIS",
        data["synopsis"],
        "",
        f"STYLE: {data['style']}",
        f"ESTIMATED RUNTIME: {data['estimated_duration_seconds']} seconds",
    ]
    if data["characters"]:
        lines.append("")
        lines.append("CHARACTERS")
        for c in data["characters"]:
            lines.append(f"- {c['name']} | Role: {c['role']} | Visual: {c['visual_identity']} | Voice: {c['voice']}")
    lines.append("")
    lines.append("STORYBOARD")
    for scene in data["scenes"]:
        lines.extend([
            "",
            f"SCENE {scene['number']}: {scene['heading']} ({scene['duration_seconds']}s)",
            f"ACTION: {scene['action']}",
            f"CAMERA: {scene['camera']}",
            f"VISUAL GENERATION PROMPT: {scene['visual_prompt']}",
            f"NARRATION: {scene['narration'] or 'None'}",
        ])
        for line in scene["dialogue"]:
            lines.append(f"DIALOGUE — {line['speaker']} ({line['delivery']}): {line['text']}")
        lines.append(f"SOUND DESIGN: {scene['sound_design']}")
        lines.append(f"TRANSITION: {scene['transition']}")
    return "\n".join(lines)
