import sys
from types import ModuleType

import pytest

from qcypher.backend.langchain_backend import LangChainBackend


class FakeTemplate:
    @classmethod
    def from_template(cls, template):
        return cls(template)

    def __init__(self, template):
        self.template = template


class FakePromptTemplate(FakeTemplate):
    pass


class FakeChatPromptTemplate:
    @classmethod
    def from_messages(cls, messages):
        return cls(messages)

    def __init__(self, messages):
        self.messages = messages


class FakeChatMessagePromptTemplate:
    def __init__(self, role, prompt):
        self.role = role
        self.prompt = prompt


def install_fake_langchain(monkeypatch):
    package = ModuleType("langchain_core")
    package.__path__ = []
    prompts = ModuleType("langchain_core.prompts")
    prompts.ChatPromptTemplate = FakeChatPromptTemplate
    prompts.PromptTemplate = FakePromptTemplate
    chat = ModuleType("langchain_core.prompts.chat")
    chat.ChatMessagePromptTemplate = FakeChatMessagePromptTemplate
    monkeypatch.setitem(sys.modules, "langchain_core", package)
    monkeypatch.setitem(sys.modules, "langchain_core.prompts", prompts)
    monkeypatch.setitem(sys.modules, "langchain_core.prompts.chat", chat)


def test_plain_prompt_returns_prompt_template_without_identifiers(tmp_path, monkeypatch):
    (tmp_path / "answer.prompt").write_text(
        "Answer {question}. The literal role token is \\user.", encoding="utf-8"
    )
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    result = backend.execute("answer")

    assert isinstance(result, FakePromptTemplate)
    assert result.template == "Answer {question}. The literal role token is \\user."


def test_chat_extension_returns_chat_template_and_normalizes_roles(tmp_path, monkeypatch):
    (tmp_path / "answer.chat").write_text(
        "\\system\nYou are helpful.\n\n"
        "\\developer\nFollow policy.\n\n"
        "\\user\n{question}\n"
        "The token \\user here is just text.\n"
        "\\user with trailing text stays in this message.\n\n"
        "\\tool\n{result}\n\n"
        "\\ai\nDone.",
        encoding="utf-8",
    )
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    result = backend.execute("answer")

    assert isinstance(result, FakeChatPromptTemplate)
    assert [
        message[0] if isinstance(message, tuple) else message.role
        for message in result.messages
    ] == ["system", "developer", "human", "tool", "ai"]
    assert result.messages[0][1] == "You are helpful."
    assert result.messages[2][1] == (
        "{question}\nThe token \\user here is just text.\n"
        "\\user with trailing text stays in this message."
    )


def test_prompt_and_chat_extensions_select_template_type_not_contents(tmp_path, monkeypatch):
    (tmp_path / "plain.prompt").write_text("\\user\nAnswer {question}.", encoding="utf-8")
    (tmp_path / "chat.chat").write_text("\\human\n{question}", encoding="utf-8")
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    plain = backend.execute("plain")
    chat = backend.execute("chat")

    assert isinstance(plain, FakePromptTemplate)
    assert plain.template == "\\user\nAnswer {question}."
    assert isinstance(chat, FakeChatPromptTemplate)


def test_identifiers_return_substituted_text_and_values_require_invoke(tmp_path, monkeypatch):
    (tmp_path / "answer.prompt").write_text(
        "Answer {question} for {audience}.", encoding="utf-8"
    )
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    assert backend.execute("answer", identifiers={"question": "Why?"}) == (
        "Answer Why? for {audience}."
    )
    assert backend.execute("answer", identifiers={}) == "Answer {question} for {audience}."
    with pytest.raises(TypeError, match=r"template\.invoke"):
        backend.execute("answer", question="Why?")


def test_chat_prompt_must_start_with_a_role_marker(tmp_path, monkeypatch):
    (tmp_path / "invalid.chat").write_text("stray text\n\\human\nHello", encoding="utf-8")
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    with pytest.raises(ValueError, match="must begin with a role marker"):
        backend.execute("invalid")


def test_chat_markers_must_be_standalone_lines_and_chat_needs_a_marker(tmp_path, monkeypatch):
    (tmp_path / "inline.chat").write_text(
        "\\human\nThe token \\user is documented here.\n\\user says hello",
        encoding="utf-8",
    )
    (tmp_path / "missing.chat").write_text("This is ordinary text.", encoding="utf-8")
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    result = backend.execute("inline")
    assert len(result.messages) == 1
    assert result.messages[0][1] == (
        "The token \\user is documented here.\n\\user says hello"
    )
    with pytest.raises(ValueError, match="must contain at least one role marker"):
        backend.execute("missing")
