from .base import QueryBackend


class Neo4jConnection:
    """Manage a Neo4j driver connection.

    Args:
        uri: Neo4j connection URI, such as a Bolt endpoint.
        username: Database username.
        password: Database password.

    Raises:
        ImportError: If the optional Neo4j driver is not installed.
        neo4j.exceptions.Neo4jError: If connectivity verification fails.
    """

    def __init__(self, uri, username, password):
        """Create the driver and verify that the server is reachable."""
        try:
            from neo4j import GraphDatabase
        except ModuleNotFoundError as error:
            if error.name == "neo4j" or (error.name or "").startswith("neo4j."):
                raise ImportError(
                    'Neo4j support requires the neo4j driver; install with `pip install "qcypher[neo4j]"`.'
                ) from error
            raise

        self.driver = GraphDatabase.driver(uri, auth=(username, password))
        self.driver.verify_connectivity()

    def get_session(self, database):
        """Open a driver session for ``database``.

        Args:
            database: Name of the Neo4j database to use.

        Returns:
            A Neo4j driver session. The caller is responsible for closing it.
        """
        return self.driver.session(database=database)

    def close(self):
        """Close the underlying Neo4j driver."""
        self.driver.close()


class Neo4jBackend(QueryBackend):
    """Execute registered Cypher queries against a Neo4j database.

    Query files are loaded from ``query_registry_path``. Identifier
    placeholders are substituted by the registry before execution, while
    ``values`` are passed to Neo4j as query parameters.

    Args:
        uri: Neo4j connection URI.
        username: Database username.
        password: Database password.
        database: Database name used for all query executions.
        query_registry_path: Directory containing ``.cypher`` files.

    Raises:
        ImportError: If the optional Neo4j driver is not installed.
        NotADirectoryError: If the query registry path is not a directory.
        neo4j.exceptions.Neo4jError: If connecting or verifying connectivity
            fails.
    """

    def __init__(self, uri, username, password, database, query_registry_path):
        """Initialize the query registry and connect to Neo4j."""
        super().__init__(query_registry_path, file_extension="cypher")
        self.connection = Neo4jConnection(uri, username, password)
        self.database = database
        self.read_only = self._is_read_only(database)

    def __enter__(self):
        """Return this backend for use as a context manager."""
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Close the driver when leaving a context manager.

        Exceptions from the context body are not suppressed.
        """
        self.close()
        return False

    def execute_safe(self, query: str) -> list[dict]:
        """Execute a raw Cypher query string and return its records.

        Args:
            query: Cypher query string.
        """
        if not self.read_only:
            raise RuntimeError(
                f"Database '{self.database}' is not read-only; use execute() instead."
            )
        records, _, _ = self.connection.driver.execute_query(
            query,
            database_=self.database,
        )
        return [record.data() for record in records]

    def execute(self, query_name: str,
                identifiers: dict[str, str] | None = None, **values,) -> list[dict]:
        """Execute a registered Cypher query and return its records.

        Args:
            query_name: Dotted name of the registered ``.cypher`` file.
            identifiers: Values for validated Cypher identifier placeholders.
            **values: Parameters bound to the query by the Neo4j driver.

        Returns:
            A list of result records, each represented as a dictionary.

        Raises:
            FileNotFoundError: If ``query_name`` is not registered.
            TypeError: If identifiers have an invalid type.
            ValueError: If identifier placeholders are missing, unused, or
                invalid.
            neo4j.exceptions.Neo4jError: If query execution fails.
        """
        query = self.query_registry.load(query_name, identifiers=identifiers)
        records, _, _ = self.connection.driver.execute_query(
            query,
            parameters_=values,
            database_=self.database,
        )
        return [record.data() for record in records]

    def close(self) -> None:
        """Close the Neo4j driver and release its resources.

        Calling this method more than once is delegated to the Neo4j driver.
        """
        self.connection.close()

    def _is_read_only(self, database: str) -> bool:
        records, _, _ = self.connection.driver.execute_query(
            "SHOW DATABASES YIELD name, access "
            "WHERE name = $database "
            "RETURN access",
            parameters_={"database": database},
            database_="system",
        )

        if not records:
            raise ValueError(f"Database '{database}' not found")

        return records[0]["access"] == "read-only"

