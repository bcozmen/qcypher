import os
from pathlib import Path
from uuid import uuid4

from qcypher import Neo4jBackend


QUERY_DIRECTORY = Path(__file__).resolve().parent / "queries"
backend = Neo4jBackend(
    uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
    username=os.environ.get("NEO4J_USERNAME", "neo4j"),
    password=os.environ["NEO4J_PASSWORD"],
    database=os.environ.get("NEO4J_DATABASE", "neo4j"),
    query_registry_path=QUERY_DIRECTORY,
)

example_id = f"qcypher-example-{uuid4().hex}"
identifiers = {"label": "QCypherExample"}

try:
    created = backend.execute(
        "node.create_node",
        identifiers=identifiers,
        properties={"id": example_id, "name": "qcypher example"},
    )
    print("Created:", created)

    found = backend.execute(
        "node.get_node",
        identifiers=identifiers,
        id=example_id,
    )
    print("Found:", found)
finally:
    try:
        deleted = backend.execute(
            "node.detach_delete_node",
            identifiers=identifiers,
            id=example_id,
        )
        print("Cleanup:", deleted)
    finally:
        backend.close()
