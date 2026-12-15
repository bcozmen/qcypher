from abc import ABC, abstractmethod
from collections.abc import Mapping

from ..registry import QueryRegistry


class QueryBackend(ABC):
    """Abstract base class for backends that load named query files.

    Each backend owns a :class:`~qcypher.registry.QueryRegistry` configured
    for its file type and exposes a common callable interface.

    Args:
        query_registry_path: Directory containing the backend's query or
            prompt files.
        file_extension: Registry mode, normally ``"cypher"`` or
            ``"prompt"``. Prompt mode also indexes ``.chat`` files.
    """

    def __init__(self, query_registry_path, file_extension="cypher"):
        """Initialize the query registry used by this backend."""
        self.query_registry = QueryRegistry(
            query_registry_path,
            file_extension=file_extension,
        )

    def __call__(self, query_name: str,
                 identifiers: Mapping[str, str] | None = None, **values):
        """Delegate a call to :meth:`execute`.

        Args:
            query_name: Dotted name of the query or prompt to handle.
            identifiers: Optional values for textual placeholder
                substitution, where supported by the backend.
            **values: Backend-specific query parameters or options.

        Returns:
            The result returned by the concrete backend's ``execute`` method.
        """
        return self.execute(query_name, identifiers=identifiers, **values)

    def refresh(self) -> None:
        """Refresh the query registry, reloading all files from disk."""
        self.query_registry.refresh()

    @abstractmethod
    def execute(self, query_name: str,
                identifiers: Mapping[str, str] | None = None, **values):
        """Execute or prepare a named query or prompt.

        Concrete backends define the result type, the meaning of ``values``,
        and whether the operation executes a query or prepares a template.

        Args:
            query_name: Dotted name of the query or prompt to handle.
            identifiers: Optional placeholder substitutions.
            **values: Backend-specific parameters or options.

        Returns:
            A backend-specific result.

        Raises:
            NotImplementedError: This abstract method must be implemented by
                subclasses.
        """
        raise NotImplementedError
