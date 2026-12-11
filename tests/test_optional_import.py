import os
import subprocess
import sys
from pathlib import Path


def test_registry_imports_without_the_neo4j_driver():
    source_directory = Path(__file__).resolve().parents[1] / "src"
    script = """
import importlib.abc
import sys

class BlockNeo4j(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "neo4j" or fullname.startswith("neo4j."):
            raise ModuleNotFoundError("blocked optional dependency", name=fullname)

sys.meta_path.insert(0, BlockNeo4j())
from qcypher import QueryRegistry
assert QueryRegistry is not None
assert not any(name == "neo4j" or name.startswith("neo4j.") for name in sys.modules)

try:
    from qcypher import Neo4jBackend
except ImportError as error:
    assert 'qcypher[neo4j]' in str(error)
else:
    raise AssertionError("Neo4jBackend import should require the optional extra")
"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(source_directory)

    result = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )

    assert result.returncode == 0, result.stdout + result.stderr
