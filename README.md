# qcypher

[![PyPI version](https://img.shields.io/pypi/v/qcypher.svg?color=orange)](https://pypi.org/project/qcypher/)

**Organize Cypher queries and LLM prompts as files.**

qcypher is a lightweight Python package that discovers, loads, and manages `.cypher` queries and `.prompt` templates using dotted names. It supports safe Cypher identifier substitution and optional Neo4j and LangChain integrations.

## Features

- **File-based queries:** Organize queries in folders and load them by dotted name.
- **Prompt templates:** Load and interpolate `.prompt` files without requiring LangChain.
- **Identifier validation:** Safely substitute dynamic Cypher labels and property names.
- **Parameterized queries:** Keep data values separate using Cypher `$parameters`.
- **Optional integrations:** Use the registry independently or with Neo4j and LangChain.

## Status

Experimental and pre-release. The API may change, and production readiness has not yet been established.

## Requirements

- Python 3.10+
- Neo4j Python driver 5.5+ (optional)
- `langchain-core` 0.3+ (optional)

## Installation

```bash
pip install qcypher

# Optional integrations
pip install "qcypher[neo4j]"
pip install "qcypher[langchain]"
```

## Quick start

Organize queries as files:

```text
queries/
└── node/
    └── get_node.cypher
```

`get_node.cypher`:

```cypher
MATCH (n:{label} {id: $id})
RETURN n
```

Load a query:

```python
from qcypher import QueryRegistry

registry = QueryRegistry("queries", file_extension="cypher")

query = registry.load(
    "node.get_node",
    identifiers={"label": "Document"},
)
```

The result contains the substituted label while `$id` remains a parameter for execution.

Call `registry.refresh()` to discover files added after initialization.

## Neo4j integration

Use `Neo4jBackend` to manage the driver and execute queries:

```python
import os
from qcypher import Neo4jBackend

backend = Neo4jBackend(
    uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
    username=os.getenv("NEO4J_USERNAME", "neo4j"),
    password=os.environ["NEO4J_PASSWORD"],
    database=os.getenv("NEO4J_DATABASE", "neo4j"),
    query_registry_path="queries",
)

try:
    records = backend.execute(
        "node.get_node",
        identifiers={"label": "Document"},
        id="document-123",
    )
finally:
    backend.close()
```

`execute()` returns a list of dictionaries. Keyword arguments other than `identifiers` are passed as Cypher parameters.

You can also use `QueryRegistry` directly with your own Neo4j driver and sessions.

## LangChain integration

Store prompts in `.prompt` files:

```text
prompts/
└── chat/
    └── answer.prompt
```

Load and render them:

```python
from qcypher import LangChainBackend

backend = LangChainBackend("prompts")

# Load a LangChain prompt template
prompt = backend.execute("chat.answer")

# Render directly
text = backend.execute(
    "chat.answer",
    identifiers={
        "question": "What is qcypher?",
        "audience": "a developer",
    },
)
```

Role markers are supported:

```text
\system
You are a helpful assistant.

\human
{question}
```

Supported markers: `\system`, `\human`, `\ai`, `\tool`, and `\developer`.

Without role markers, qcypher creates a regular LangChain `PromptTemplate`. Direct interpolation returns plain text.

Prompt loading through `QueryRegistry` does not require LangChain.

## Query naming

Folder paths become dotted names:

```text
queries/
├── init/
│   └── create_constraint.cypher
└── node/
    ├── create_node.cypher
    └── get_node.cypher
```

Available names:

```text
init.create_constraint
node.create_node
node.get_node
```

Discovery is recursive and names are case-sensitive.

## Identifier and parameter safety

Cypher parameters (`$parameter`) cannot represent structural elements such as labels, relationship types, or property names.

qcypher supports `{identifier}` placeholders for these elements and validates substitutions against:

```regex
[A-Za-z_][A-Za-z0-9_]*
```

Use identifiers only for query structure. Always use `$parameters` for data values, especially user input.

## Development

Install development dependencies:

```bash
pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

For optional Neo4j integration tests:

```bash
pip install -e ".[dev,neo4j]"
```

Set `NEO4J_PASSWORD` and optionally `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_DATABASE`, then run:

```bash
pytest --neo4j
```

Integration tests use a live database. Do not run them against production.

## Examples

Runnable examples are available in `examples/`:

| Example | Description |
|---|---|
| `registry_example.py` | Load and inspect queries |
| `langchain_prompt_example.py` | Load and render prompts |
| `neo4j_backend_example.py` | Execute queries against Neo4j |

## License

MIT License. See [LICENSE](LICENSE).
