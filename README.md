# qcypher

[![PyPI version](https://img.shields.io/pypi/v/qcypher.svg?color=orange)](https://pypi.org/project/qcypher/)
![Tests](https://github.com/bcozmen/qcypher/actions/workflows/tests.yml/badge.svg)
![License](https://img.shields.io/github/license/bcozmen/qcypher)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://bcozmen.github.io/qcypher/)
[![Downloads](https://img.shields.io/github/downloads/bcozmen/qcypher/total?style=for-the-badge&color=blue)](https://github.com/bcozmen/qcypher/releases)
[![Downloads](https://img.shields.io/github/downloads/bcozmen/qcypher/total?style=for-the-badge&color=blue)](https://github.com/bcozmen/qcypher/releases)



**Organize Cypher queries and LLM prompts as files.**

qcypher discovers `.cypher`, `.prompt`, and `.chat` files recursively and loads them by dotted name. Neo4j and LangChain integrations are optional.

> Experimental: the API may change.

## TL;DR

Store queries in `.cypher` files, text prompts in `.prompt` files, and role-based prompts in `.chat` files. Load them by dotted name with `QueryRegistry` or use the optional `Neo4jBackend` and `LangChainBackend` integrations.

## Install

```bash
python -m pip install qcypher

# Optional integrations
python -m pip install "qcypher[neo4j]"
python -m pip install "qcypher[langchain]"
```

Requires Python 3.10 or later.

## Cypher queries

Given `queries/node/get_node.cypher`:

```cypher
MATCH (n:{label} {id: $id})
RETURN n
```

Load the query and substitute its structural identifier:

```python
from qcypher import QueryRegistry

registry = QueryRegistry("queries")
query = registry.load("node.get_node", identifiers={"label": "Document"})
```

Use `{identifier}` placeholders only for query structure, such as labels or property names. qcypher validates these substitutions. Use Cypher `$parameters` for data values.

### Neo4j

```python
from qcypher import Neo4jBackend

backend = Neo4jBackend(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your-password",
    database="neo4j",
    query_registry_path="queries",
)
records = backend.execute(
    "node.get_node",
    identifiers={"label": "Document"},
    id="document-123",
)
```

Replace the connection values with your Neo4j settings. Call `backend.close()` when finished in application code. `identifiers` substitutes validated query structure; other keyword arguments are passed as Cypher parameters. `execute()` returns a list of dictionaries.

## LangChain prompts

Use `.prompt` for a `PromptTemplate` and `.chat` for a `ChatPromptTemplate`. The extension determines the template type.

```text
prompts/
├── plain/answer.prompt
└── chat/answer.chat
```

Load a template and provide its variables with LangChain's `invoke()`:

```python
from qcypher import LangChainBackend

backend = LangChainBackend("prompts")
plain = backend.execute("plain.answer")
chat = backend.execute("chat.answer")

plain_value = plain.invoke({"question": "What is qcypher?"})
chat_value = chat.invoke({
    "question": "What is qcypher?",
    "audience": "a developer",
})
print(chat_value.to_string())
```

You can also compose a template with a model: `chain = chat | llm`, then call `chain.invoke({...})`.

Chat role markers must be the only content on their line; the message body starts on the next line:

```text
\system
You are a helpful assistant.

\human
{question}
```

Supported markers include `\system`, `\human`, `\user`, `\ai`, `\assistant`, `\tool`, and `\developer`. `\user` maps to LangChain's `human` role; `\assistant` maps to `ai`. Role-like text inside a line is ordinary text. `.prompt` files do not interpret role markers.

With no `identifiers`, `LangChainBackend.execute()` returns a LangChain template. Single-braced fields such as `{question}` are template variables; use doubled braces (`{{` and `}}`) for literal braces.

Pass `identifiers` to return substituted text instead:

```python
text = backend.execute(
    "chat.answer",
    identifiers={"question": "What is qcypher?"},
)
```

This returns a plain string, replaces only the supplied tokens, and leaves unspecified tokens untouched. It does not create a LangChain prompt value. Use `invoke()` when you want LangChain to format the template.

## QueryRegistry for prompts

`QueryRegistry` loads `.prompt` and `.chat` files without LangChain. Either prompt extension selects the same unified prompt index:

```python
registry = QueryRegistry("prompts", file_extension="prompt")
text = registry.load_prompt(
    "chat.answer",
    identifiers={"question": "What is qcypher?"},
)
```

The result is raw text. If `.prompt` and `.chat` files have the same dotted name, the registry reports an ambiguity.

## Development

```bash
python -m pip install -e ".[dev,release]"
python -m pytest
python -m build
python -m twine check dist/*
```

## Documentation

Full documentation, including installation guides, usage examples, and API reference:

**[Read QCypher Documentation](https://bcozmen.github.io/qcypher/)**


Neo4j integration tests require a live, non-production database and the `neo4j` extra. Set `NEO4J_PASSWORD` (and optionally `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_DATABASE`), then run `python -m pytest --neo4j`.

## License

MIT. See [LICENSE](LICENSE).
