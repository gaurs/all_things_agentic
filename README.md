# all_things_agentic

Code examples and artifacts for the [All Things Agentic](https://allthingsagentic.org) blog.

Posts that ship runnable code get a folder here. The folder name matches the
post slug, and each folder has its own README that links back to the post it
belongs to and explains how to run the code.

## Contents

| Folder | Post |
|---|---|
| [`agentic-loops-why-your-agent-goes-in-circles`](./agentic-loops-why-your-agent-goes-in-circles) | [Why Your Agent Goes In Circles](https://allthingsagentic.org/agentic-loops-why-your-agent-goes-in-circles/) |
| [`your-first-real-agent`](./your-first-real-agent) | [Your First Real Agent](https://allthingsagentic.org/your-first-real-agent/) |

## Running the examples

Each folder is self-contained. The Python companions use
[uv](https://docs.astral.sh/uv/):

```bash
cd <folder>
uv sync
export OPENAI_API_KEY=sk-...
uv run python <script>.py
```

See the folder's own README for what each script does and how to run it.
