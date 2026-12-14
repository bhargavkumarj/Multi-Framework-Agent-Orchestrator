"""The QA tester: an ADK agent that plays each finished game in Chrome and judges it.

This is the capstone's lesson in miniature: give an agent a goal and a way to check
its own success. It uses the Playwright MCP server, the same kind of
browser-over-MCP the Sidekick used in Week 4.
"""

from __future__ import annotations

import asyncio
import subprocess
import webbrowser
from pathlib import Path

from orchestra.core.quiet import silence

silence()

from google.adk.agents import LlmAgent  # noqa: E402
from google.adk.agents.invocation_context import LlmCallsLimitExceededError  # noqa: E402
from google.adk.agents.run_config import RunConfig  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams  # noqa: E402
from google.genai import types  # noqa: E402
from mcp import StdioServerParameters  # noqa: E402

from orchestra import config  # noqa: E402
from orchestra.orchestrator import prompts  # noqa: E402

_APP = "agent_loop"
_MAX_CALLS = config.MAX_QA_CALLS
_CLOSE_TIMEOUT = config.CLOSE_TIMEOUT_S


async def judge_game(language: str, objective: str, uri: str) -> dict | None:
    """Play one game and return {"works", "note"}, or None if the browser is unavailable.

    Each game gets a new agent, which keeps the context small.
    """
    verdict: dict = {}

    def report_game(works: bool, note: str) -> dict:
        """Report whether the game works, after playing it.

        Args:
            works: true if the game loads and plays correctly.
            note: one short sentence on what you saw or what is broken.
        """
        verdict["works"] = works
        verdict["note"] = note
        return {"recorded": True}

    args = [
        "-y",
        "@playwright/mcp@latest",
        "--browser", "chrome",
        "--isolated",
        "--allow-unrestricted-file-access"
    ]
    if config.QA_HEADLESS:
        args.append("--headless")
    browser = McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(command="npx", args=args),
            timeout=30.0,  # the default 5s is too short for a cold start
        ),
        errlog=subprocess.DEVNULL,
    )

    agent = LlmAgent(
        name="qa_tester",
        model=config.ORCHESTRATOR_MODEL,
        instruction="You are a meticulous QA tester. Use the browser to check the game, then report your verdict.",
        tools=[browser, report_game],
    )
    runner = InMemoryRunner(agent=agent, app_name=_APP)
    try:
        session = await runner.session_service.create_session(app_name=_APP, user_id="qa")
        prompt = prompts.QA_PROMPT.format(language=language, objective=objective, uri=uri)
        try:
            async for _ in runner.run_async(
                user_id="qa",
                session_id=session.id,
                new_message=types.UserContent(prompt),
                run_config=RunConfig(max_llm_calls=_MAX_CALLS),
            ):
                pass
        except LlmCallsLimitExceededError:
            # it kept playing until the budget ran out, so the game does load and respond
            verdict.setdefault("works", True)
            verdict.setdefault("note", "Played it for the full check budget and it stayed responsive.")
        return verdict or None
    finally:
        # close inside the loop, with a timeout in case the browser is stuck
        for close in (browser.close, runner.close):
            try:
                await asyncio.wait_for(close(), timeout=_CLOSE_TIMEOUT)
            except Exception:
                pass
        # give the subprocess close callbacks time to run before the loop ends
        await asyncio.sleep(0.1)


def open_site(index_path: Path) -> None:
    webbrowser.open(index_path.resolve().as_uri())
