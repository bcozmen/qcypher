from collections.abc import Mapping
import re

from .base import QueryBackend


class LangChainBackend(QueryBackend):
    """Load file-based prompts as LangChain templates or formatted strings.

    Prompts containing role markers such as ``\\system`` or ``\\human``
    become a ``ChatPromptTemplate``. Plain prompts become a ``PromptTemplate``.
    Supplying identifiers returns interpolated text instead.
    """

    _role_marker = re.compile(
        r"(?m)^\\(system|human|user|ai|assistant|tool|developer|developper)(?:[ \t]+(.*))?$"
    )

    def __init__(self, query_registry_path):
        super().__init__(query_registry_path, file_extension="prompt")

    def execute(self, query_name: str,
                identifiers: Mapping[str, str] | None = None):
        prompt_text = self.query_registry.load(query_name)
        if identifiers is not None:
            if not isinstance(identifiers, Mapping):
                self.query_registry.load(query_name, identifiers=identifiers)
            if identifiers:
                return self.query_registry.load(query_name, identifiers=identifiers)

        try:
            from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
            from langchain_core.prompts.chat import ChatMessagePromptTemplate
        except ModuleNotFoundError as error:
            if error.name == "langchain_core" or (error.name or "").startswith("langchain_core."):
                raise ImportError(
                    "LangChainBackend requires langchain-core. "
                    'Install it with `pip install "qcypher[langchain]"`. '
                    "For a source checkout, use `pip install -e '.[langchain]'`."
                ) from error
            raise

        markers = list(self._role_marker.finditer(prompt_text))
        if not markers:
            return PromptTemplate.from_template(prompt_text)
        if prompt_text[:markers[0].start()].strip():
            raise ValueError("Chat prompt content must begin with a role marker.")

        messages = []
        for index, marker in enumerate(markers):
            next_start = markers[index + 1].start() if index + 1 < len(markers) else len(prompt_text)
            inline_content = marker.group(2) or ""
            body = inline_content + prompt_text[marker.end():next_start]
            role = marker.group(1)
            if role == "developper":
                role = "developer"
            body = body.strip("\r\n")
            if role in {"system", "human", "user", "ai", "assistant"}:
                messages.append((role, body))
            else:
                messages.append(
                    ChatMessagePromptTemplate(
                        role=role,
                        prompt=PromptTemplate.from_template(body),
                    )
                )
        return ChatPromptTemplate.from_messages(messages)
