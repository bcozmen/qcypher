from pathlib import Path
import re
from collections.abc import Mapping

class QueryRegistry:
    """
    Discover and load Cypher queries and prompt files from a directory tree.

    Relative file paths become dotted query names (for example,
    ``node/get_node.cypher`` becomes ``node.get_node``). Cypher identifiers
    are validated; ``.prompt`` and ``.chat`` files share one prompt index.
    Prompt variables can be replaced as text when explicitly requested.
    """
    def __init__(self, folder_path=None, file_extension="cypher"):
        if folder_path is None:
            raise ValueError("folder_path must be provided.")

        if not isinstance(file_extension, str):
            raise TypeError("file_extension must be a string.")
        file_extension = file_extension.removeprefix(".")
        if file_extension not in {"cypher", "prompt", "chat"}:
            raise ValueError("file_extension must be 'cypher', 'prompt', or 'chat'.")

        self._folder_path = Path(folder_path)
        self.file_extension = file_extension
        if not self._folder_path.is_dir():
            raise NotADirectoryError(f"Query directory not found: {self._folder_path}")

        self._identifier_pattern = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
        self._valid_identifier = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
        self.query_map = {}
        self.refresh()

    def __call__(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        return self.load(query_name, identifiers=identifiers)

    def refresh(self) -> None:
        """Rescan the directory and index queries or both prompt file types."""
        extensions = ("cypher",) if self.file_extension == "cypher" else ("prompt", "chat")
        paths = sorted(
            path
            for extension in extensions
            for path in self._folder_path.rglob(f"*.{extension}")
            if path.is_file()
        )
        query_map = {}
        for path in paths:
            name = path.relative_to(self._folder_path).with_suffix("").as_posix().replace("/", ".")
            if name in query_map:
                raise ValueError(
                    f"Ambiguous query name '{name}': both '{query_map[name]}' and '{path}' exist."
                )
            query_map[name] = path
        self.query_map = query_map

    def load(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        """Load a file of the configured type, applying its identifiers."""
        if self.file_extension == "cypher":
            return self.load_cypher(query_name, identifiers=identifiers)
        return self.load_prompt(query_name, identifiers=identifiers)

    def load_cypher(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        """Load a Cypher query and substitute its validated identifier tokens."""
        if self.file_extension != "cypher":
            raise ValueError("load_cypher requires a registry configured for 'cypher'.")
        if not isinstance(query_name, str):
            raise TypeError("query_name must be a string.")

        query_path = self.query_map.get(query_name)
        if query_path is None:
            raise FileNotFoundError(f"Query '{query_name}' not found.")

        query = query_path.read_text(encoding="utf-8")
        if identifiers is None:
            identifiers = {}
        elif not isinstance(identifiers, Mapping):
            raise TypeError("identifiers must be a mapping of names to strings.")

        for key in identifiers:
            if not isinstance(key, str) or not self._valid_identifier.fullmatch(key):
                raise ValueError(f"Invalid identifier name: {key}")

        required = set(self._identifier_pattern.findall(query))
        provided = set(identifiers)

        if missing := required - provided:
            raise ValueError(f"Missing identifiers: {sorted(missing)}")

        if unused := provided - required:
            raise ValueError(f"Unused identifiers: {sorted(unused)}")

        for key, value in identifiers.items():
            if not isinstance(value, str) or not self._valid_identifier.fullmatch(value):
                raise ValueError(f"Invalid identifier: {value}")

        return self._identifier_pattern.sub(
            lambda match: identifiers[match.group(1)],
            query
        )

    def load_prompt(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        """Load a prompt, optionally replacing supplied ``{variable}`` tokens.

        Unspecified variables are preserved, allowing the result to be passed
        to LangChain or another templating system for later formatting.
        """
        if self.file_extension not in {"prompt", "chat"}:
            raise ValueError("load_prompt requires a registry configured for 'prompt' or 'chat'.")
        if not isinstance(query_name, str):
            raise TypeError("query_name must be a string.")

        prompt_path = self.query_map.get(query_name)
        if prompt_path is None:
            raise FileNotFoundError(f"Prompt '{query_name}' not found.")

        prompt = prompt_path.read_text(encoding="utf-8")
        if identifiers is None:
            return prompt
        if not isinstance(identifiers, Mapping):
            raise TypeError("identifiers must be a mapping of names to strings.")

        for key, value in identifiers.items():
            if not isinstance(key, str) or not self._valid_identifier.fullmatch(key):
                raise ValueError(f"Invalid identifier name: {key}")
            if not isinstance(value, str):
                raise ValueError(f"Invalid prompt value for identifier '{key}': expected a string.")
            prompt = re.sub(
                rf"\{{{re.escape(key)}\}}",
                lambda _match, replacement=value: replacement,
                prompt,
            )
        return prompt
