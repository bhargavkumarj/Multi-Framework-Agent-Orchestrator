"""Live view of the shared board, with each worker's items in its own colour.

Done items are struck through and the one in progress is bold.
"""

from __future__ import annotations

from rich.console import Console, Group
from rich.text import Text

from orchestra.core import board

console = Console()


def _line(todo: dict, colour: str, label: str, indent: str = "") -> Text:
    text = Text(indent)
    if todo["status"] == "done":
        text.append(label, style=f"{colour} dim strike")
        if todo["result"]:
            text.append(f"   {todo['result']}", style="dim")
    elif todo["status"] == "in_progress":
        text.append(label, style=f"bold {colour}")
    else:
        text.append(label, style=colour)
    return text


def render(registry: dict[int, dict]) -> Group:
    todos = board.list_todos()
    children: dict[int | None, list[dict]] = {}
    for todo in todos:
        children.setdefault(todo["parent_id"], []).append(todo)

    lines: list[Text] = []
    for goal in children.get(None, []):
        worker = registry.get(goal["id"])
        colour = worker["colour"] if worker else "white"
        if worker:
            objective = worker.get("objective")
            label = f"{worker['name']}: {objective}" if objective else worker["name"]
        else:
            label = goal["task"][:48]
        lines.append(_line(goal, colour, label))
        for step in children.get(goal["id"], []):
            lines.append(_line(step, colour, step["task"], indent="    "))

    legend = Text("\n")
    seen = set()
    for worker in registry.values():
        if worker["name"] in seen:  # a fixed worker is registered twice; show it once
            continue
        seen.add(worker["name"])
        legend.append(f"{worker['name']}  ", style=worker["colour"])
    lines.append(legend)
    return Group(*lines)
