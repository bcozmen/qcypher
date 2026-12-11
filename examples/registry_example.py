from pathlib import Path

from qcypher import QueryRegistry


QUERY_DIRECTORY = Path(__file__).resolve().parent / "queries"
registry = QueryRegistry(QUERY_DIRECTORY)

query = registry.load_query("node.get_node", identifiers={"label": "Document"})
print(query)
