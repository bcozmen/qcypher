import sys
from pathlib import Path


SOURCE_DIRECTORY = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIRECTORY))


def pytest_addoption(parser):
    parser.addoption(
        "--neo4j",
        action="store_true",
        default=False,
        help="run integration tests against the configured Neo4j server",
    )
