# qcypher

[![PyPI version](https://img.shields.io/pypi/v/qcypher.svg?color=orange)](https://pypi.org/project/qcypher/)


qcypher is a lightweight Python package for organizing Cypher queries and
LLM prompts as files. It discovers files recursively, loads them by dotted
name, validates dynamic Cypher identifiers, and can execute Cypher through
Neo4j or prepare prompt templates for LangChain.

## Project status

qcypher is experimental and pre-release. Its API may change; production
readiness has not yet been established.

## Features

- Organize queries in folders; paths become dotted names, such as
  `node/get_node.cypher` → `node.get_node`.
- Use the same registry for `.prompt` files, including partial prompt
  interpolation without requiring LangChain.
- Substitute structural identifiers such as labels and property names using
  `{identifier}` tokens, with strict identifier validation.
- Keep data values parameterized with Cypher's `$parameter` syntax.
- Use `QueryRegistry` by itself or the optional Neo4j and LangChain backends.

## Requirements and installation

- Python 3.10 or later
- Neo4j Python driver 5.5 or later only for the Neo4j backend
- `langchain-core` 0.3 or later only for the LangChain backend

The registry has no runtime dependencies. Once the package is published,
install the registry alone or include the Neo4j driver extra as needed:

```bash
python -m pip install qcypher
python -m pip install 'qcypher[neo4j]'
python -m pip install 'qcypher[langchain]'
```

From a source checkout, use `python -m pip install -e .` for the registry, or
install an optional backend with `python -m pip install -e '.[neo4j]'` or
`python -m pip install -e '.[langchain]'`. The extras install the official
Neo4j driver and the lightweight `langchain-core` package, respectively.

## Which API should I use?

Use `QueryRegistry` when you only need to discover, load, and validate query
text, or when you want to manage the Neo4j driver yourself. Use
`Neo4jBackend` to create the driver, select a database, and execute queries;
call `backend.close()` when finished. Use `LangChainBackend` to load prompts
as LangChain templates or to render prompt text directly.

## Quick start: load a query

Given this query file at `queries/node/get_node.cypher`:

```cypher
MATCH (n:{label} {id: $id})
RETURN n
```

Load and prepare it as follows:

```python
from qcypher import QueryRegistry

registry = QueryRegistry("queries", file_extension="cypher")
query = registry.load(
	"node.get_node",
	identifiers={"label": "Document"},
)

# MATCH (n:Document {id: $id})\nRETURN n
```

`{label}` is substituted as a validated Cypher identifier. `$id` remains a
parameter to be bound by the driver; pass its value separately when executing
the query. The registry rejects missing or unused identifier mappings.

If `.cypher` files are added after the registry is created, call
`registry.refresh()` to rebuild its query index.

For `.prompt` files, initialize `QueryRegistry("prompts", file_extension="prompt")`.
`registry.load("chat.answer")` returns the original template; supplying an
`identifiers` mapping interpolates only those variables, leaving other
placeholders available for later formatting. The same `load()` API reads the
configured extension; `load_cypher()` and `load_prompt()` are available for
explicit type-specific loading.

## Execute through the Neo4j backend

The backend accepts connection settings directly. Use environment variables
or a secrets manager in real deployments; do not commit credentials.

```python
import os

from qcypher import Neo4jBackend

backend = Neo4jBackend(
	uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
	username=os.environ.get("NEO4J_USERNAME", "neo4j"),
	password=os.environ["NEO4J_PASSWORD"],
	database=os.environ.get("NEO4J_DATABASE", "neo4j"),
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

`execute()` returns a list of dictionaries, one per Neo4j record. Keyword
arguments not named `identifiers` are sent as Cypher parameters. You can also
use `QueryRegistry` directly with your own Neo4j driver/session code.

## LangChain prompts

Given a `prompts/chat/answer.prompt` containing `{question}`, `{audience}`,
and role markers, the LangChain backend infers the template kind from the file:

```python
from qcypher import LangChainBackend

backend = LangChainBackend("prompts")
prompt = backend.execute("chat.answer")  # Role-marked ChatPromptTemplate; compose as prompt | llm
text = backend.execute(
	"chat.answer",
	identifiers={"question": "What is qcypher?", "audience": "a developer"},
)
```

Role markers are line-oriented: `\system`, `\human`, `\ai`, `\tool`, and
`\developer` start messages (`\developper` is accepted as an alias). With no
role markers, `execute()` returns a LangChain `PromptTemplate`. Supplying
identifiers returns interpolated text instead. Prompt values are plain text,
not validated Cypher identifiers. Install the `langchain` extra to create
LangChain templates; `QueryRegistry` prompt loading works without it.

## Query layout and naming

For example:

```text
queries/
├── init/
│   └── create_constraint.cypher
└── node/
	├── create_node.cypher
	└── get_node.cypher
```

These are loaded as `init.create_constraint`, `node.create_node`, and
`node.get_node`. The registry scans recursively when initialized. Query names
are case-sensitive.

## Identifier and parameter safety

Neo4j parameters cannot represent labels, relationship types, or property
names, so qcypher provides `{identifier}` substitution for these structural
parts of a query. Substitution values must match the conservative identifier
form `[A-Za-z_][A-Za-z0-9_]*`. Do not use identifier tokens for user-provided
data. Use `$parameters` for data values to avoid constructing query text from
untrusted input.

Brace tokens containing a valid identifier, such as `{label}`, are treated as
placeholders. Keep literal occurrences of that form out of query text or
restructure the query so they are not ambiguous with this template syntax.

## Tests

Install the development dependencies and run the unit suite from the
repository root:

```bash
python -m pip install -e '.[dev]'
python -m pytest
```

The unit tests do not require live services. Install
`python -m pip install -e '.[dev,neo4j]'` to run tests that exercise the
optional Neo4j driver.

Live integration tests are opt-in. Set `NEO4J_PASSWORD` and, if needed,
`NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_DATABASE`, then run:

```bash
python -m pytest --neo4j
```

The live test creates a node with a unique ID, checks create/read/update/delete
behavior, and removes only that node during cleanup. Do not point it at a
production database.

## Build and publish

Build and validate release artifacts with:

```bash
python -m pip install -e '.[release]'
python -m build
python -m twine check dist/*
```

Upload only after reviewing the artifacts and confirming the package name and
version on PyPI. Never commit or embed PyPI publishing credentials.

## Runnable examples

Run the registry example from the repository root; it loads and prints a query
without connecting to Neo4j:

```bash
python examples/registry_example.py
```

The LangChain prompt example demonstrates both role-marked chat and plain text
template construction, plus direct interpolation, without requiring a
configured model provider:

```bash
python -m pip install -e '.[langchain]'
python examples/langchain_prompt_example.py
```

The backend example connects using `NEO4J_URI`, `NEO4J_USERNAME`,
`NEO4J_PASSWORD`, and `NEO4J_DATABASE`. It creates a uniquely identified
example node, reads it, and deletes it afterward:

```bash
python examples/neo4j_backend_example.py
```

Set those environment variables before running the backend example. The
default URI and database are `bolt://localhost:7687` and `neo4j`.

## License

qcypher is distributed under the [MIT License](LICENSE).
