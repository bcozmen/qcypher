from .registry import QueryRegistry

__all__ = ["QueryRegistry", "Neo4jBackend", "LangChainBackend"]


def __getattr__(name: str):
	if name not in {"Neo4jBackend", "LangChainBackend"}:
		raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

	if name == "Neo4jBackend":
		from .backend.neo4j_backend import Neo4jBackend
	else:
		from .backend.langchain_backend import LangChainBackend

	globals()[name] = Neo4jBackend if name == "Neo4jBackend" else LangChainBackend
	return globals()[name]