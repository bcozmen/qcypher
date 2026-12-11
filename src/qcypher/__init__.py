from .registry import QueryRegistry

__all__ = ["QueryRegistry", "Neo4jBackend", "LangChainBackend"]


def __getattr__(name: str):
	if name not in {"Neo4jBackend", "LangChainBackend"}:
		raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

	if name == "Neo4jBackend":
		try:
			from .backend.neo4j_backend.neo4j_backend import Neo4jBackend
		except ModuleNotFoundError as error:
			if error.name == "neo4j":
				raise ImportError(
					"Neo4jBackend requires the optional Neo4j driver. "
					'Install it with `pip install "qcypher[neo4j]"`. '
					"For a source checkout, use `pip install -e '.[neo4j]'`."
				) from error
			raise
	else:
		try:
			from .backend.langchain_backend import LangChainBackend
		except ModuleNotFoundError as error:
			if error.name == "langchain_core" or (error.name or "").startswith("langchain_core."):
				raise ImportError(
					"LangChainBackend requires langchain-core. "
					'Install it with `pip install "qcypher[langchain]"`. '
					"For a source checkout, use `pip install -e '.[langchain]'`."
				) from error
			raise

	globals()[name] = Neo4jBackend if name == "Neo4jBackend" else LangChainBackend
	return globals()[name]