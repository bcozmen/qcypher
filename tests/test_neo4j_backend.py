import pytest
from types import SimpleNamespace

pytest.importorskip(
    "neo4j",
    reason='install qcypher[neo4j] to run Neo4j backend tests',
)

import qcypher.backend.neo4j_backend as backend_module
from qcypher.backend.neo4j_backend import Neo4jBackend


class FakeDriver:
    database_access = "read-write"

    def __init__(self):
        self.call = None
        self.closed = False

    def execute_query(self, query, **kwargs):
        self.call = (query, kwargs)
        if query.startswith("SHOW DATABASES"):
            return [{"access": self.database_access}], None, ["access"]
        return [SimpleNamespace(data=lambda: {"value": 7})], None, ["value"]


class FakeConnection:
    def __init__(self, *_args):
        self.driver = FakeDriver()
        self.closed = False

    def close(self):
        self.closed = True


def test_execute_loads_query_binds_values_and_returns_record_dicts(tmp_path, monkeypatch):
    query_path = tmp_path / "read.cypher"
    query_path.write_text("MATCH (n:{label}) WHERE n.id = $id RETURN n", encoding="utf-8")
    monkeypatch.setattr(backend_module, "Neo4jConnection", FakeConnection)

    backend = Neo4jBackend("bolt://unused", "user", "password", "neo4j", tmp_path)
    result = backend.execute("read", identifiers={"label": "Document"}, id="doc-1")

    assert result == [{"value": 7}]
    assert backend.connection.driver.call == (
        "MATCH (n:Document) WHERE n.id = $id RETURN n",
        {"parameters_": {"id": "doc-1"}, "database_": "neo4j"},
    )


def test_close_closes_the_connection(tmp_path, monkeypatch):
    monkeypatch.setattr(backend_module, "Neo4jConnection", FakeConnection)
    backend = Neo4jBackend("bolt://unused", "user", "password", "neo4j", tmp_path)

    backend.close()

    assert backend.connection.closed


def test_context_manager_closes_connection_even_on_error(tmp_path, monkeypatch):
    monkeypatch.setattr(backend_module, "Neo4jConnection", FakeConnection)
    backend = Neo4jBackend("bolt://unused", "user", "password", "neo4j", tmp_path)

    with pytest.raises(RuntimeError, match="test failure"):
        with backend as active_backend:
            assert active_backend is backend
            raise RuntimeError("test failure")

    assert backend.connection.closed


def test_execute_safe_runs_raw_query_only_for_read_only_database(tmp_path, monkeypatch):
    monkeypatch.setattr(FakeDriver, "database_access", "read-only")
    monkeypatch.setattr(backend_module, "Neo4jConnection", FakeConnection)
    backend = Neo4jBackend("bolt://unused", "user", "password", "neo4j", tmp_path)

    result = backend.execute_safe("RETURN 7 AS value")

    assert result == [{"value": 7}]
    assert backend.connection.driver.call == (
        "RETURN 7 AS value",
        {"database_": "neo4j"},
    )


def test_execute_safe_rejects_read_write_database(tmp_path, monkeypatch):
    monkeypatch.setattr(FakeDriver, "database_access", "read-write")
    monkeypatch.setattr(backend_module, "Neo4jConnection", FakeConnection)
    backend = Neo4jBackend("bolt://unused", "user", "password", "neo4j", tmp_path)

    with pytest.raises(RuntimeError, match="not read-only"):
        backend.execute_safe("RETURN 7 AS value")
