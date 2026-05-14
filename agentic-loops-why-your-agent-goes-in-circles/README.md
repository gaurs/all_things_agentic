# triage, the loop companion

Code companion for the All Things Agentic post ["Why Your Agent Goes In Circles"](https://allthingsagentic.org/agentic-loops-why-your-agent-goes-in-circles/).

The post walks three loop shapes (ReAct, Plan-and-Execute, Orchestrator/Subagent)
and what `Runner.run` is actually doing for you. The code here lets you watch the
first two run against a real (small) task.

## What's here

- `sample_repo/`: a small project with three deliberately-failing pytests. The agent investigates it.
- `raw_react.py`: a hand-rolled ReAct loop on the plain `openai` package. No agents framework.
- `triage.py`: the same task using the OpenAI Agents SDK, with `--mode react` and `--mode plan` so you can compare loop topologies.

## Setup

Clone the repo and `cd` into this folder:

```bash
git clone https://github.com/gaurs/all_things_agentic.git
cd all_things_agentic/agentic-loops-why-your-agent-goes-in-circles
uv sync
export OPENAI_API_KEY=sk-...
```

## Run

```bash
# raw loop: prints iter 0, iter 1, ... so you can see it iterate
uv run python raw_react.py

# SDK ReAct: same task, Runner.run does the loop for you
uv run python triage.py --mode react

# Plan-and-Execute: planner emits steps, executor walks them
uv run python triage.py --mode plan
```

All three should reach a final summary that names the three failing tests and clusters them by root cause.

## Tools

Both scripts expose two tools to the model:

- `run_pytest()` runs `pytest --tb=short -q` against `sample_repo/`.
- `read_file(path)` reads a file under `sample_repo/`. Paths that escape the directory return a refusal string.

See the post for what `Runner.run` is actually doing for you and how the raw loop maps to it.
