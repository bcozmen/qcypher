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
    assert registry.load("node.get_node") == "RETURN $id"


def test_substitutes_identifiers_and_preserves_parameters(tmp_path):
    write_query(
        tmp_path,
        "node/get_node.cypher",
        "MATCH (n:{label} {id: $id})\nRETURN n",
    )
    registry = QueryRegistry(tmp_path)

    query = registry.load("node.get_node", {"label": "Document"})

    assert query == "MATCH (n:Document {id: $id})\nRETURN n"


def test_repeated_identifier_is_substituted_everywhere(tmp_path):
    write_query(tmp_path, "same.cypher", "MATCH (n:{label}) CREATE (m:{label})")
    registry = QueryRegistry(tmp_path)

    assert registry.load("same", {"label": "Document"}) == (
        "MATCH (n:Document) CREATE (m:Document)"
    )


def test_missing_identifiers_are_reported_deterministically(tmp_path):
    write_query(tmp_path, "query.cypher", "MATCH (n:{label}) RETURN n.{property}")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match=r"Missing identifiers: \['label', 'property'\]"):
        registry.load("query")


def test_unused_identifiers_are_rejected(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN $id")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match=r"Unused identifiers: \['label'\]"):
        registry.load("query", {"label": "Document"})


def test_rejects_invalid_identifier_values(tmp_path):
    write_query(tmp_path, "query.cypher", "MATCH (n:{label}) RETURN n")
    registry = QueryRegistry(tmp_path)

    for value in ("Document` MATCH (x) DETACH DELETE x //", "bad-label", "", 42, None):
        with pytest.raises(ValueError, match="Invalid identifier"):
            registry.load("query", {"label": value})


def test_identifiers_must_be_a_mapping(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN 1")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(TypeError, match="identifiers must be a mapping"):
        registry.load("query", [("label", "Document")])


def test_identifier_names_must_be_valid_strings(tmp_path):
    write_query(tmp_path, "query.cypher", "RETURN 1")
    registry = QueryRegistry(tmp_path)

    with pytest.raises(ValueError, match="Invalid identifier name"):
        registry.load("query", {1: "Document"})

    with pytest.raises(ValueError, match="Invalid identifier name"):
        registry.load("query", {"bad-name": "Document"})


def test_query_name_must_be_a_string(tmp_path):
    registry = QueryRegistry(tmp_path)

    with pytest.raises(TypeError, match="query_name must be a string"):
        registry.load(None)


def test_missing_query_raises_file_not_found(tmp_path):
    registry = QueryRegistry(tmp_path)

    with pytest.raises(FileNotFoundError, match="Query 'missing' not found"):
        registry.load("missing")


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

    assert registry.load("new.query") == "RETURN 1"


def test_prompt_registry_discovers_both_prompt_file_types(tmp_path):
    write_query(tmp_path, "chat/answer.prompt", "Answer {question} for {audience}.")
    write_query(tmp_path, "chat/conversation.chat", "\\human\n{question}")
    write_query(tmp_path, "chat/ignored.cypher", "RETURN 1")
    registry = QueryRegistry(tmp_path, file_extension="prompt")

    assert set(registry.query_map) == {"chat.answer", "chat.conversation"}
    assert registry.load("chat.answer") == "Answer {question} for {audience}."
    assert registry("chat.answer") == "Answer {question} for {audience}."
    assert registry.load("chat.conversation") == "\\human\n{question}"


def test_chat_extension_also_uses_the_unified_prompt_index(tmp_path):
    write_query(tmp_path, "plain/answer.prompt", "Answer {question}.")
    write_query(tmp_path, "chat/answer.chat", "\\human\n{question}")
    registry = QueryRegistry(tmp_path, file_extension=".chat")

    assert set(registry.query_map) == {"plain.answer", "chat.answer"}
    assert registry.load("plain.answer") == "Answer {question}."
    assert registry.load("chat.answer") == "\\human\n{question}"


def test_prompt_and_chat_files_with_the_same_name_are_rejected(tmp_path):
    write_query(tmp_path, "answer.prompt", "Plain")
    write_query(tmp_path, "answer.chat", "\\human\nChat")

    with pytest.raises(ValueError, match="Ambiguous query name 'answer'"):
        QueryRegistry(tmp_path, file_extension="prompt")


def test_prompt_substitution_is_partial_and_accepts_arbitrary_text(tmp_path):
    write_query(tmp_path, "answer.prompt", "Answer {question} for {audience}.")
    registry = QueryRegistry(tmp_path, file_extension="prompt")

    assert registry.load("answer", {"question": "Why? {because}", "audience": "all"}) == (
        "Answer Why? {because} for all."
    )
    assert registry.load("answer", {"question": "Why?"}) == "Answer Why? for {audience}."


def test_prompt_identifiers_require_valid_names_and_string_values(tmp_path):
    write_query(tmp_path, "answer.prompt", "Answer {question}.")
    registry = QueryRegistry(tmp_path, file_extension="prompt")

    with pytest.raises(ValueError, match="Invalid identifier name"):
        registry.load("answer", {"bad-name": "value"})
    with pytest.raises(ValueError, match="expected a string"):
        registry.load("answer", {"question": 42})
    with pytest.raises(TypeError, match="identifiers must be a mapping"):
        registry.load("answer", [("question", "value")])


def test_file_extension_accepts_a_leading_dot_and_rejects_unknown_types(tmp_path):
    write_query(tmp_path, "answer.prompt", "Hello")

    assert QueryRegistry(tmp_path, file_extension=".prompt").load("answer") == "Hello"
    with pytest.raises(ValueError, match="file_extension must be"):
        QueryRegistry(tmp_path, file_extension="txt")


def test_type_specific_loaders_reject_the_wrong_registry_type(tmp_path):
    write_query(tmp_path, "answer.prompt", "Hello")
    registry = QueryRegistry(tmp_path, file_extension="prompt")

    with pytest.raises(ValueError, match="load_cypher requires"):
        registry.load_cypher("answer")
    with pytest.raises(ValueError, match="load_prompt requires"):
        QueryRegistry(tmp_path).load_prompt("answer")
