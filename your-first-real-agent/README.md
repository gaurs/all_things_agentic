# your first real agent

Companion to the All Things Agentic post ["Your First Real Agent"](https://allthingsagentic.org/your-first-real-agent/).

This is the synthesis of three earlier posts: [tools](https://allthingsagentic.org/tools-how-agents-perform-actions/), [memory](https://allthingsagentic.org/memory-why-your-agent-forgets-you/), and [the loop](https://allthingsagentic.org/agentic-loops-why-your-agent-goes-in-circles/). One agent uses all three to research the awesome lists.

## What it does

Give it a topic. It finds the matching awesome list under [github.com/sindresorhus/awesome](https://github.com/sindresorhus/awesome), reads the relevant part, returns a cited summary, and remembers what it found so the next run can recall it.

## Setup

```bash
git clone https://github.com/gaurs/all_things_agentic.git
cd all_things_agentic/your-first-real-agent
uv sync
export OPENAI_API_KEY=sk-...
```

## Run

```bash
uv run python agent.py 'Go libraries for building CLIs'
uv run python agent.py 'CLI frameworks in Rust'
```

The agent fetches GitHub live, so your output will differ from the post's transcripts. The second run is where it gets interesting: `recall` surfaces what the first run found.

## Memory

Durable findings live in a local Chroma vector store under `./.research-memory/`. In-run conversation history lives in an `SQLiteSession`. Reset durable memory with:

```bash
rm -rf .research-memory/
```

## Tools

The agent has four tools: `search_index` (search the awesome index), `fetch_list` (fetch one list, filtered to a query), `recall` and `save_finding` (the memory layer). See the post for what `Runner.run` is doing with them.
