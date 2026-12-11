from .registry import QueryRegistry

__all__ = ["QueryRegistry", "Neo4jBackend"]


def __getattr__(name: str):
	if name != "Neo4jBackend":
		raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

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

	globals()[name] = Neo4jBackend
	return Neo4jBackend