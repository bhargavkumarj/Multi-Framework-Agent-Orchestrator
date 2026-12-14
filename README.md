# Multi-Framework Agent Orchestrator

One AI agent that manages a team of five other agents, each written in a different framework. You give it a language, for example Spanish, and the team builds a small website with games to learn that language.

## How it works

1. The orchestrator, a Google ADK agent, gives each worker a topic to teach.
2. The five workers run at the same time. Each one plans its steps, builds one game and updates a shared SQLite task board.
3. A QA agent opens each game in Chrome using Playwright MCP, plays it and reports if it works.
4. If a game is broken, its worker gets one chance to fix it.
5. The orchestrator creates a home page that links all the games.

| Worker | Language |
|---|---|
| AWS Strands | Python |
| Pydantic AI | Python |
| Microsoft Agent Framework | Python |
| Agno | Python |
| Mastra | TypeScript |

Workers and browser checks have timeouts, so one stuck agent cannot block the full run. If the orchestrator stops early, a simple template is used for the missing pages.

## How to run

You need Python 3.12+, Node.js 22.13+, Google Chrome, `uv`, an OpenAI API key and a Google API key.

```bash
cp .env.example .env                      # add both API keys
uv sync
cd workers_ts && npm install && cd ..     # only needed for the Mastra worker
uv run orchestra doctor                   # checks that the setup is fine
uv run orchestra                          # builds the Spanish games
```

The finished site is saved in `site/index.html`.

Other options:

```bash
uv run orchestra --language French        # use another language
uv run orchestra --skip agno mastra       # leave out some workers
uv run orchestra --dry-run                # only show the team, no API calls
```

A full run makes many API calls. To spend less, use the cheaper models listed in `.env.example`.

## Tests

```bash
uv run --extra dev pytest
```

17 tests cover the shared task board, including five workers writing at the same time, and how workers are found and started. They don't need an API key.

More details on the design are in [ARCHITECTURE.md](ARCHITECTURE.md).
