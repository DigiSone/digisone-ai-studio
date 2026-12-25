from app.engines.catalog import ENGINES, ENGINE_IDS

def plan_task(goal: str, requested_engine: str | None = None):
    if requested_engine:
        if requested_engine not in ENGINE_IDS: raise ValueError(f"Unknown engine: {requested_engine}")
        selected = requested_engine
    else:
        text = goal.lower()
        rules = {
          "video-studio": ("video","reel","clip","film"), "audio-studio": ("audio","podcast","music","sound"),
          "image-factory": ("image","picture","illustration","logo"), "app-forge": ("app","application","software","code"),
          "seo-engine": ("seo","keyword","search ranking"), "deck-architect": ("presentation","slides","pitch deck"),
          "market-intel": ("market research","competitor","market intelligence"), "growth-swarm": ("growth","campaign","marketing"),
          "3d-foundry": ("3d","model render","three dimensional"), "voice-agents": ("voice agent","speech","voice assistant")}
        selected = next((k for k,v in rules.items() if any(term in text for term in v)), "app-forge")
    name = next(e["name"] for e in ENGINES if e["id"] == selected)
    return selected, [f"Validate request for {name}", "Prepare specialist execution context", "Record task plan"]
