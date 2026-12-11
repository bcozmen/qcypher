import re
from collections.abc import Mapping

from .base import QueryBackend


class LangChainBackend(QueryBackend):
    """Load ``.prompt`` and ``.chat`` files as LangChain templates.

    The extension determines the template type: ``.prompt`` produces a
    ``PromptTemplate`` and ``.chat`` produces a ``ChatPromptTemplate``.
    Render returned templates with LangChain's ``invoke()`` method. Supplying
    ``identifiers`` instead returns text with those prompt tokens substituted.
    """

    _role_marker = re.compile(
        r"(?m)^\\(system|human|user|ai|assistant|tool|developer|developper)\r?$"
    )

    def __init__(self, query_registry_path):
        """Create a prompt registry for the given directory.

        Args:
            query_registry_path: Directory containing ``.prompt`` and/or
                ``.chat`` files.

        Raises:
            NotADirectoryError: If the path is not a directory.
            ValueError: If prompt files resolve to duplicate dotted names.
        """
        super().__init__(query_registry_path, file_extension="prompt")

    def execute(self, query_name: str,
                identifiers: Mapping[str, str] | None = None, **values):
        """Load a prompt as text or prepare it as a LangChain template.

        ``.prompt`` files produce ``PromptTemplate`` instances; ``.chat``
        files produce ``ChatPromptTemplate`` instances parsed from role
        markers. Call ``invoke()`` on the returned template to render it.
        Alternatively, provide ``identifiers`` to return text with only the
        matching placeholders substituted. Do not pass template variables as
        ``values`` to this method; pass them to the template's ``invoke()``.

        Args:
            query_name: Dotted name of the registered prompt file.
            identifiers: Optional mapping of placeholder names to string
                replacements. An empty mapping requests unmodified prompt
                text.
            **values: Unsupported. Values belong in the returned template's
                ``invoke()`` call.

        Returns:
            Substituted prompt text when ``identifiers`` is provided;
            otherwise a LangChain ``PromptTemplate`` or
            ``ChatPromptTemplate``.

        Raises:
            FileNotFoundError: If ``query_name`` is not registered.
            ImportError: If the optional ``langchain-core`` dependency is not
                installed and template preparation is requested.
            TypeError: If ``identifiers`` has an invalid type or ``values``
                are supplied.
            ValueError: If a replacement is invalid or a chat prompt has no
                valid role markers or does not begin with one.
        """
        if identifiers is not None:
            return self.query_registry.load(query_name, identifiers=identifiers)

        prompt_text = self.query_registry.load(query_name)
        if values:
            raise TypeError(
                "LangChainBackend.execute() prepares a template; render it with "
                "template.invoke({'variable': value}), or pass identifiers={} "
                "to return substituted text."
            )

        try:
            from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
            from langchain_core.prompts.chat import ChatMessagePromptTemplate
        except ModuleNotFoundError as error:
            if (error.name or "").startswith("langchain_core"):
                raise ImportError(
                    'LangChainBackend requires langchain-core; install with `pip install "qcypher[langchain]"`.'
                ) from error
            raise

        prompt_path = self.query_registry.query_map[query_name]
        if prompt_path.suffix == ".prompt":
            return PromptTemplate.from_template(prompt_text)
        markers = list(self._role_marker.finditer(prompt_text))
        if not markers:
            raise ValueError(f"Chat prompt '{query_name}' must contain at least one role marker.")
        if prompt_text[:markers[0].start()].strip():
            raise ValueError("Chat prompt content must begin with a role marker.")

        messages = []
        for index, marker in enumerate(markers):
            next_start = markers[index + 1].start() if index + 1 < len(markers) else len(prompt_text)
            body = prompt_text[marker.end():next_start]
            role = {
                "user": "human",
                "assistant": "ai",
                "developper": "developer",
            }.get(marker.group(1), marker.group(1))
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
