from pathlib import Path
import re
from collections.abc import Mapping

class QueryRegistry:
    """
    Discover and load Cypher query files from a directory tree.

    Relative file paths become dotted query names (for example,
    ``node/get_node.cypher`` becomes ``node.get_node``). ``{name}`` tokens
    are reserved for validated Cypher identifiers; values such as node
    properties should use Neo4j's ``$parameter`` syntax instead.
    """
    def __init__(self, folder_path=None):
        if folder_path is None:
            raise ValueError("folder_path must be provided.")

        self._folder_path = Path(folder_path)
        if not self._folder_path.is_dir():
            raise NotADirectoryError(f"Query directory not found: {self._folder_path}")

        self._identifier_pattern = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
        self._valid_identifier = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
        self.query_map = {}
        self.refresh()

    def __call__(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        return self.load_query(query_name, identifiers=identifiers)

    def refresh(self) -> None:
        """Rescan the query directory and update the dotted-name index."""
        self.query_map = {
            path.relative_to(self._folder_path).with_suffix("").as_posix().replace("/", "."): path
            for path in sorted(self._folder_path.rglob("*.cypher"))
            if path.is_file()
        }

    def load_query(self, query_name: str, identifiers: Mapping[str, str] | None = None) -> str:
        """Load a query and substitute its validated identifier tokens."""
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
