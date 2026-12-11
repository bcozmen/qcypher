QCypher Documentation
=====================

Organize Cypher queries and LLM prompts as files.

QCypher discovers ``.cypher``, ``.prompt``, and ``.chat`` files recursively
and loads them by dotted name. Neo4j and LangChain integrations are optional.

.. note::

   QCypher is experimental. Its API may change.

Features
--------

* Query management using ``.cypher`` files.
* Prompt management using ``.prompt`` and ``.chat`` files.
* Recursive file discovery.
* Dotted-name access to queries and prompts.
* Optional Neo4j integration.
* Optional LangChain integration.

Installation
------------

Install QCypher:

.. code-block:: bash

   pip install qcypher

Optional integrations:

.. code-block:: bash

   pip install "qcypher[neo4j]"
   pip install "qcypher[langchain]"

Requires Python 3.10 or later.

Quick Example
-------------

.. code-block:: python

   from qcypher import QueryRegistry

   registry = QueryRegistry("queries")

   query = registry.load(
       "node.get_node",
       identifiers={"label": "Document"},
   )

Documentation
-------------

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   autoapi/index

Project Links
-------------

* `GitHub Repository <https://github.com/bcozmen/qcypher>`_
* `PyPI Package <https://pypi.org/project/qcypher/>`_
