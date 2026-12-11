from .base import QueryBackend


class Neo4jConnection:
    def __init__(self, uri, username, password):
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
        return self.driver.session(database=database)

    def close(self):
        self.driver.close()


class Neo4jBackend(QueryBackend):
    def __init__(self, uri, username, password, database, query_registry_path):
        super().__init__(query_registry_path, file_extension="cypher")
        self.connection = Neo4jConnection(uri, username, password)
        self.database = database

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def execute(self, query_name: str,
                identifiers: dict[str, str] | None = None, **values,) -> list[dict]:
        query = self.query_registry.load(query_name, identifiers=identifiers)
        records, _, _ = self.connection.driver.execute_query(
            query,
            parameters_=values,
            database_=self.database,
        )
        return [record.data() for record in records]

    def close(self) -> None:
        """Close the Neo4j driver and release its resources."""
        self.connection.close()