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
    (tmp_path / "answer.prompt").write_text("Answer {question}.", encoding="utf-8")
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    result = backend.execute("answer")

    assert isinstance(result, FakePromptTemplate)
    assert result.template == "Answer {question}."


def test_role_markers_return_chat_template_and_keep_custom_roles(tmp_path, monkeypatch):
    (tmp_path / "answer.prompt").write_text(
        "\\system\nYou are helpful.\n\n"
        "\\developer\nFollow policy.\n\n"
        "\\human\n{question}\n\n"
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


def test_execute_returns_interpolated_prompt_when_identifiers_are_given(tmp_path):
    (tmp_path / "answer.prompt").write_text("Answer {question} for {audience}.", encoding="utf-8")
    backend = LangChainBackend(tmp_path)

    result = backend.execute("answer", identifiers={"question": "Why?", "audience": "all"})

    assert result == "Answer Why? for all."


def test_chat_prompt_must_start_with_a_role_marker(tmp_path, monkeypatch):
    (tmp_path / "invalid.prompt").write_text("stray text\n\\human\nHello", encoding="utf-8")
    install_fake_langchain(monkeypatch)
    backend = LangChainBackend(tmp_path)

    with pytest.raises(ValueError, match="must begin with a role marker"):
        backend.execute("invalid")
