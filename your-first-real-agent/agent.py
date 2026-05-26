"""Your first real agent: tools + memory + the loop, wired together.

Companion to the All Things Agentic post 'Your First Real Agent'. The
agent researches the awesome lists (github.com/sindresorhus/awesome):
given a topic, it finds the right awesome list, reads the relevant
part, returns a cited summary, and remembers what it found so future
runs can recall it.

Run:
    uv sync
    export OPENAI_API_KEY=sk-...
    uv run python agent.py 'Go libraries for building CLIs'
    uv run python agent.py 'CLI frameworks in Rust'   # watch recall work

Memory persists in ./.research-memory/. Delete that directory to reset.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import chromadb
import httpx
from agents import Agent, Runner, SQLiteSession, function_tool
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from dotenv import load_dotenv

load_dotenv()  # searches upward for a .env file; picks up the repo root's

MODEL = "gpt-5"
MAX_TURNS = 12
MEMORY_DIR = Path(".research-memory")
USER_ID = os.environ.get("RESEARCH_USER", "default")
AWESOME_INDEX_URL = (
    "https://raw.githubusercontent.com/sindresorhus/awesome/main/readme.md"
)
HTTP_TIMEOUT = 20


# --- pure helpers -----------------------------------------------------------

def normalize_repo_url(url: str) -> list[str]:
    """Turn a github.com/owner/repo URL into candidate raw-README URLs.

    Awesome index entries look like
    'https://github.com/sindresorhus/awesome-go#readme'. The raw README
    could be readme.md or README.md, on main or master. Return the
    candidates in the order worth trying.
    """
    cleaned = url.split("#")[0].rstrip("/")
    parts = cleaned.removeprefix("https://github.com/").split("/")
    if len(parts) < 2:
        return []
    owner, repo = parts[0], parts[1]
    base = f"https://raw.githubusercontent.com/{owner}/{repo}"
    return [
        f"{base}/main/readme.md",
        f"{base}/main/README.md",
        f"{base}/master/readme.md",
        f"{base}/master/README.md",
    ]


def filter_lines(text: str, query: str, limit: int) -> str:
    """Return up to `limit` lines of `text` that mention `query`.

    The awesome lists are far too large to hand to the model whole, so
    the tools that fetch them return only the lines that match the
    query. Case-insensitive substring match.
    """
    needle = query.lower()
    hits = [line for line in text.splitlines() if needle in line.lower()]
    if not hits:
        return f"(no lines matching '{query}')"
    return "\n".join(hits[:limit])


# --- http -------------------------------------------------------------------

def _get(url: str) -> str | None:
    """Fetch a URL, return its text, or None on any failure."""
    try:
        response = httpx.get(url, timeout=HTTP_TIMEOUT, follow_redirects=True)
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    return response.text


# --- research tools ---------------------------------------------------------

@function_tool
def search_index(topic: str) -> str:
    """Search the awesome index for lists related to a topic.

    Fetches github.com/sindresorhus/awesome and returns the index
    entries that mention the topic, each with its list's repo URL.
    """
    print(f"  search_index(topic={topic!r})")
    text = _get(AWESOME_INDEX_URL)
    if text is None:
        return "error: could not fetch the awesome index"
    return filter_lines(text, topic, limit=40)


@function_tool
def fetch_list(url: str, query: str) -> str:
    """Fetch one awesome list and return entries matching a query.

    `url` is a github.com/owner/repo URL from search_index. The list is
    too large to return whole, so only lines mentioning `query` come
    back.
    """
    print(f"  fetch_list(url={url!r}, query={query!r})")
    candidates = normalize_repo_url(url)
    if not candidates:
        return f"error: '{url}' is not a github.com/owner/repo URL"
    for candidate in candidates:
        text = _get(candidate)
        if text is not None:
            return filter_lines(text, query, limit=60)
    return f"error: could not fetch a README for {url}"


# --- memory layer (lifted from post pair.py from post https://allthingsagentic.org/memory-why-your-agent-forgets-you/) ----------------------------

class Memory:
    """Tiny vector-store memory over a local Chroma collection.

    remember(text)      store a finding, embedded by text-embedding-3-small.
    recall(query, k=3)  retrieve the k most-relevant prior findings.

    Per-user namespacing via metadata at write time and a where filter
    at read time.
    """

    def __init__(self, persist_dir: Path, user_id: str):
        self.user_id = user_id
        client = chromadb.PersistentClient(path=str(persist_dir))
        embedder = OpenAIEmbeddingFunction(
            api_key=os.environ["OPENAI_API_KEY"],
            model_name="text-embedding-3-small",
        )
        self.collection = client.get_or_create_collection(
            name="research_memory",
            embedding_function=embedder,
        )

    def remember(self, text: str) -> None:
        self.collection.add(
            ids=[str(uuid.uuid4())],
            documents=[text],
            metadatas=[{"user_id": self.user_id}],
        )

    def recall(self, query: str, k: int = 3) -> list[str]:
        result = self.collection.query(
            query_texts=[query],
            n_results=k,
            where={"user_id": self.user_id},
        )
        return result.get("documents", [[]])[0]


# Module-global so the @function_tool callbacks below can see it. main()
# assigns it once OPENAI_API_KEY is confirmed present.
_memory: Memory | None = None


@function_tool
def recall(query: str) -> str:
    """Recall prior research findings relevant to a query."""
    print(f"  recall(query={query!r})")
    assert _memory is not None
    hits = _memory.recall(query, k=3)
    if not hits:
        return "(no matching memory)"
    return "\n".join(f"- {h}" for h in hits)


@function_tool
def save_finding(finding: str) -> str:
    """Save a research finding so future runs can recall it."""
    print("  save_finding(...)")
    assert _memory is not None
    _memory.remember(finding)
    return "stored"

# --- agent ------------------------------------------------------------------

SYSTEM_PROMPT = """You are a research agent for the awesome lists
(github.com/sindresorhus/awesome).

Given a topic, do this:
1. Call recall first to see if you have relevant prior findings. If
   recall returns anything related, mention it in your final summary
   as prior related work and how it connects to this topic.
2. Call search_index to find the awesome list that fits the topic.
3. Call fetch_list ONCE on the most promising list's URL, with a single
   broad query (such as the section name) that narrows it to the topic.
   The result already contains many entries, so do not call fetch_list
   again per project name. Only fetch a second list if the first was
   the wrong list entirely.
4. Write a short cited summary: the top 3-5 projects, each as
   'name - repo URL - one line on why it fits'.
5. Call save_finding with a one-paragraph summary of what you found.

When you have written the summary and saved the finding, stop. Do not
call more tools after that.
"""


def build_agent() -> Agent:
    return Agent(
        name="researcher",
        instructions=SYSTEM_PROMPT,
        tools=[recall, search_index, fetch_list, save_finding],
        model=MODEL,
    )


def main(argv: list[str]) -> int:
    if len(argv) < 2 or not argv[1].strip():
        print("usage: uv run python agent.py '<topic>'", file=sys.stderr)
        return 1
    if not os.environ.get("OPENAI_API_KEY"):
        print("OPENAI_API_KEY is not set", file=sys.stderr)
        return 1

    global _memory
    MEMORY_DIR.mkdir(exist_ok=True)
    _memory = Memory(MEMORY_DIR, user_id=USER_ID)

    topic = argv[1].strip()
    agent = build_agent()
    session = SQLiteSession(":memory:")

    print(f"researching: {topic}\n")
    result = Runner.run_sync(agent, topic, session=session, max_turns=MAX_TURNS)
    print(f"\n{result.final_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
