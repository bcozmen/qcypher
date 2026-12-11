import os
from uuid import uuid4

import pytest

pytest.importorskip(
    "neo4j",
    reason='install qcypher[neo4j] to run Neo4j integration tests',
)

from qcypher.backend.neo4j_backend import Neo4jBackend


@pytest.fixture
def live_backend(request, tmp_path):
    if not request.config.getoption("--neo4j"):
        pytest.skip("pass --neo4j to run live Neo4j integration tests")

    password = os.environ.get("NEO4J_PASSWORD")
    if not password:
        pytest.fail("--neo4j requires the NEO4J_PASSWORD environment variable")

    query_files = {
        "node/create.cypher": (
            "CREATE (n:{label} {id: $id}) "
            "SET n.name = $name, n.revision = $revision "
            "RETURN n.id AS id, n.name AS name, n.revision AS revision"
        ),
        "node/get.cypher": (
            "MATCH (n:{label} {id: $id}) "
            "RETURN n.id AS id, n.name AS name, n.revision AS revision"
        ),
        "node/update.cypher": (
            "MATCH (n:{label} {id: $id}) "
            "SET n.name = $name, n.revision = $revision "
            "RETURN n.id AS id, n.name AS name, n.revision AS revision"
        ),
        "node/delete.cypher": "MATCH (n:{label} {id: $id}) DETACH DELETE n",
    }
    for relative_path, query in query_files.items():
        query_path = tmp_path / relative_path
        query_path.parent.mkdir(parents=True, exist_ok=True)
        query_path.write_text(query, encoding="utf-8")

    backend = Neo4jBackend(
        uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
        username=os.environ.get("NEO4J_USERNAME", "neo4j"),
        password=password,
        database=os.environ.get("NEO4J_DATABASE", "neo4j"),
        query_registry_path=tmp_path,
    )
    try:
        yield backend
    finally:
        backend.close()


@pytest.mark.neo4j
def test_create_read_update_and_delete_node(live_backend):
    label = "QCypherIntegrationNode"
    node_id = f"qcypher-test-{uuid4().hex}"
    identifiers = {"label": label}

    try:
        created = live_backend.execute(
            "node.create",
            identifiers=identifiers,
            id=node_id,
            name="before update",
            revision=1,
        )
        assert created == [
            {"id": node_id, "name": "before update", "revision": 1}
        ]

        found = live_backend.execute("node.get", identifiers=identifiers, id=node_id)
        assert found == created

        updated = live_backend.execute(
            "node.update",
            identifiers=identifiers,
            id=node_id,
            name="after update",
            revision=2,
        )
        assert updated == [
            {"id": node_id, "name": "after update", "revision": 2}
        ]

        live_backend.execute("node.delete", identifiers=identifiers, id=node_id)
        assert live_backend.execute("node.get", identifiers=identifiers, id=node_id) == []
    finally:
        # Scope cleanup to this test's unique ID; never clear the whole label/database.
        live_backend.execute("node.delete", identifiers=identifiers, id=node_id)
