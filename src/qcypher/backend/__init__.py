__all__ = ["Neo4jBackend", "LangChainBackend"]


def __getattr__(name: str):
	if name == "Neo4jBackend":
		from .neo4j_backend import Neo4jBackend

		return Neo4jBackend
	if name == "LangChainBackend":
		from .langchain_backend import LangChainBackend

		return LangChainBackend
	raise AttributeError(f"module {__name__!r} has no attribute {name!r}")