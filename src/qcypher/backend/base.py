from abc import ABC, abstractmethod
from collections.abc import Mapping

from ..registry import QueryRegistry


class QueryBackend(ABC):
    """Shared registry and call interface for qcypher backends."""

    def __init__(self, query_registry_path, file_extension="cypher"):
        self.query_registry = QueryRegistry(
            query_registry_path,
            file_extension=file_extension,
        )

    def __call__(self, query_name: str,
                 identifiers: Mapping[str, str] | None = None, **values):
        return self.execute(query_name, identifiers=identifiers, **values)

    @abstractmethod
    def execute(self, query_name: str,
                identifiers: Mapping[str, str] | None = None, **values):
        """Execute or prepare a named query/prompt."""
        raise NotImplementedError
