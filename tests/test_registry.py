from pathlib import Path

import pytest

from qcypher.registry import QueryRegistry


def write_query(root: Path, relative_path: str, text: str) -> Path:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_discovers_nested_queries_as_dotted_names(tmp_path):
    write_query(tmp_path, "node/get_node.cypher", "RETURN $id")
    write_query(tmp_path, "admin/schema/init.cypher", "RETURN 1")
    (tmp_path / "notes.txt").write_text("not a query", encoding="utf-8")

    registry = QueryRegistry(tmp_path)

    assert set(registry.query_map) == {"node.get_node", "admin.schema.init"}
    assert registry.load_query("node.get_node") == "RETURN $id"


def test_substitutes_identifiers_and_preserves_parameters(tmp_path):
    write_query(
        tmp_path,
        "node/get_node.cypher",
        "MATCH (n:{label} {id: $id})\nRETURN n",
    )
    registry = QueryRegistry(tmp_path)

    query = registry.load_query("node.get_node", {"label": "Document"})

    assert query == "MATCH (n:Document {id: $id})\nRETURN n"


def test_repeated_identifier_is_substituted_everywhere(tmp_path):
    write_query(tmp_path, "same.cypher", "MATCH (n:{label}) CREATE (m:{label})")
    registry = QueryRegistry(tmp_path)

    assert registry.load_query("same", {"label": "Document"}) == (
        "MATCH (n:Document) CREATE (m:Document)"
    )


def test_missing_identifiers_are_reported_deterministically(tmp_path):
    write_query(tmp_path, "query.cypher", "MATCH (n:{label}) RETURN n.{property}")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match=r"Missing identifiers: \['label', 'property'\]"):
        registry.load_query("query")


def test_unused_identifiers_are_rejected(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN $id")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match=r"Unused identifiers: \['label'\]"):
        registry.load_query("query", {"label": "Document"})


def test_rejects_invalid_identifier_values(tmp_path):
    write_query(tmp_path, "query.cypher", "MATCH (n:{label}) RETURN n")
    registry = QueryRegistry(tmp_path)

    for value in ("Document` MATCH (x) DETACH DELETE x //", "bad-label", "", 42, None):
        with pytest.raises(ValueError, match="Invalid identifier"):
            registry.load_query("query", {"label": value})


def test_identifiers_must_be_a_mapping(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN 1")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(TypeError, match="identifiers must be a mapping"):
        registry.load_query("query", [("label", "Document")])


def test_identifier_names_must_be_valid_strings(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN 1")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match="Invalid identifier name"):
        registry.load_query("query", {1: "Document"})

    with pytest.raises(ValueError, match="Invalid identifier name"):
        registry.load_query("query", {"bad-name": "Document"})


def test_query_name_must_be_a_string(tmp_path):
    registry = QueryRegistry(tmp_path)

    with pytest.raises(TypeError, match="query_name must be a string"):
        registry.load_query(None)


def test_missing_query_raises_file_not_found(tmp_path):
    registry = QueryRegistry(tmp_path)

    with pytest.raises(FileNotFoundError, match="Query 'missing' not found"):
        registry.load_query("missing")


def test_folder_path_is_required_and_must_be_a_directory(tmp_path):
    with pytest.raises(ValueError, match="folder_path must be provided"):
        QueryRegistry()

    with pytest.raises(NotADirectoryError):
        QueryRegistry(tmp_path / "does-not-exist")

    file_path = tmp_path / "file.txt"
    file_path.write_text("", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        QueryRegistry(file_path)


def test_refresh_discovers_queries_added_after_initialization(tmp_path):
    registry = QueryRegistry(tmp_path)
    write_query(tmp_path, "new/query.cypher", "RETURN 1")

    registry.refresh()

    assert registry.load_query("new.query") == "RETURN 1"
