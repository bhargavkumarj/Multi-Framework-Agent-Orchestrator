"""Writes the shared common.css and the index.html home page.

Falls back to a plain built-in template if the model call fails or comes back empty.
"""

from __future__ import annotations

from orchestra.core.quiet import silence

silence()

from google.adk.agents import LlmAgent  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402

from orchestra import config  # noqa: E402
from orchestra.orchestrator import prompts  # noqa: E402

_APP = "agent_loop"


async def author_style(language: str, site_dir) -> None:
    site_dir.mkdir(parents=True, exist_ok=True)
    css = await _safe(prompts.CSS_PROMPT.format(language=language))
    css_ok = len(css) > 40
    (site_dir / "common.css").write_text(css if css_ok else _template_css(), encoding="utf-8")
    if not css_ok:
        print(
            f"  NOTE: {config.ORCHESTRATOR_MODEL} did not author common.css (it may be rate limited or "
            "over a spend cap); used the plain built-in template instead."
        )


async def build_hub(language: str, games: list[dict], site_dir) -> None:
    """games is a list of {"label", "slug"}."""
    site_dir.mkdir(parents=True, exist_ok=True)
    links = "; ".join(f'"{g["label"]}" at {g["slug"]}/game.html' for g in games)
    hub = await _safe(prompts.HUB_PROMPT.format(language=language, links=links))
    hub_ok = "<" in hub and len(hub) > 80
    (site_dir / "index.html").write_text(hub if hub_ok else _template_hub(language, games), encoding="utf-8")
    if not hub_ok:
        print(
            f"  NOTE: {config.ORCHESTRATOR_MODEL} did not author index.html (it may be rate limited or "
            "over a spend cap); used the plain built-in template instead."
        )


async def _safe(prompt: str) -> str:
    try:
        return await _ask(prompt)
    except Exception:
        return ""


async def _ask(prompt: str) -> str:
    """Run one ADK agent turn and return its text, without code fences."""
    agent = LlmAgent(
        name="art_director",
        model=config.ORCHESTRATOR_MODEL,
        instruction="You are a precise front-end designer. Return only the file contents asked for.",
    )
    runner = InMemoryRunner(agent=agent, app_name=_APP)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="orchestrator")
        parts: list[str] = []
        async for event in runner.run_async(
            user_id="orchestrator", session_id=session.id, new_message=types.UserContent(prompt)
        ):
            if event.content and event.content.parts:
                parts.extend(p.text for p in event.content.parts if p.text)
        return _strip_fences("".join(parts))
    finally:
        # google-genai raises a harmless AttributeError later if this is left open
        try:
            await runner.close()
        except Exception:
            pass


def write_template_style(site_dir) -> None:
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "common.css").write_text(_template_css(), encoding="utf-8")


def write_template_hub(language: str, games: list[dict], site_dir) -> None:
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "index.html").write_text(_template_hub(language, games), encoding="utf-8")


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]  # drop the opening ```lang line
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _template_css() -> str:
    return (
        ":root{--bg:#0f1320;--panel:#171c2e;--fg:#e8eef7;--muted:#9aa6c4;--accent:#7aa2f7;"
        "--good:#54d18c;--bad:#f7768e;}\n"
        "*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:var(--bg);"
        "color:var(--fg);line-height:1.5}a{color:var(--accent)}\n"
        ".card{background:var(--panel);border-radius:14px;padding:1.2rem 1.4rem;margin:.6rem 0}\n"
        "button{font:inherit;border:0;border-radius:10px;padding:.6rem 1rem;background:var(--accent);"
        "color:#0b0e16;cursor:pointer}\n"
        ".correct{color:var(--good)}.wrong{color:var(--bad)}\n"
    )


def _template_hub(language: str, games: list[dict]) -> str:
    links = "\n".join(
        f'    <li class="card"><a href="{g["slug"]}/game.html">{g["label"]}</a></li>'
        for g in games
    )
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"  <title>Learn {language}</title>\n  <link rel=\"stylesheet\" href=\"common.css\" />\n"
        "</head>\n<body>\n  <main style=\"max-width:640px;margin:3rem auto;padding:0 1rem\">\n"
        f"    <h1>Learn {language}</h1>\n    <p>A little arcade your agents built. Pick a game:</p>\n"
        f'    <ul style="list-style:none;padding:0">\n{links}\n    </ul>\n  </main>\n</body>\n</html>\n'
    )
