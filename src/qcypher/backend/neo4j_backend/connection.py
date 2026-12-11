from neo4j import GraphDatabase

class Neo4jConnection:
    def __init__(self, uri, username, password):
        self.driver = GraphDatabase.driver(
            uri,
            auth=(username, password)
        )
        self.driver.verify_connectivity()

    def get_session(self, database):
        return self.driver.session(database=database)

    def close(self):
        self.driver.close()

