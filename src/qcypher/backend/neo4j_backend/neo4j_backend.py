from .connection import Neo4jConnection
from ..base import QueryBackend


class Neo4jBackend(QueryBackend):
    def __init__(self, uri, username, password, database, query_registry_path):
        super().__init__(query_registry_path, file_extension="cypher")
        self.connection = Neo4jConnection(uri, username, password)
        self.database = database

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
