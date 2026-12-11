from .connection import Neo4jConnection
from ...registry import QueryRegistry

class Neo4jBackend:
    def __init__(self, uri, username, password, database, query_registry_path):
        self.query_registry = QueryRegistry(query_registry_path)
        self.connection = Neo4jConnection(uri, username, password)
        self.database = database

    def __call__(self, query_name: str,
                identifiers: dict[str, str] | None = None, **values):
        return self.execute(query_name, identifiers=identifiers, **values)

    def execute(self, query_name: str,
                identifiers: dict[str, str] | None = None, **values,) -> list[dict]:
        
        query = self.query_registry.load_query(query_name, identifiers=identifiers)
        records, _, _ = self.connection.driver.execute_query(
            query,
            parameters_=values,
            database_=self.database,
        )
        return [record.data() for record in records]

    def close(self) -> None:
        """Close the Neo4j driver and release its resources."""
        self.connection.close()
