"""Everything that talks to Neo4j."""
import os

from neo4j import GraphDatabase

_driver = None


def run(query: str, **params) -> list[dict]:
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            auth=("neo4j", os.getenv("NEO4J_PASSWORD", "password123")),
        )
    records, _, _ = _driver.execute_query(query, parameters_=params)
    return [r.data() for r in records]


def load(functions: list[dict], calls: list[tuple[str, str]]) -> None:
    run("MATCH (n) DETACH DELETE n")  # one repo at a time keeps this simple
    run("CREATE CONSTRAINT fn_id IF NOT EXISTS FOR (f:Function) REQUIRE f.id IS UNIQUE")
    run(
        """UNWIND $rows AS row
           MERGE (file:File {path: row.file})
           MERGE (f:Function {id: row.id})
           SET f.name = row.name, f.file = row.file, f.line = row.line, f.source = row.source
           MERGE (file)-[:DEFINES]->(f)""",
        rows=functions,
    )
    run(
        """UNWIND $rows AS row
           MATCH (a:Function {id: row[0]}), (b:Function {id: row[1]})
           MERGE (a)-[:CALLS]->(b)""",
        rows=[list(c) for c in calls],
    )


def search(text: str) -> list[dict]:
    return run(
        """MATCH (f:Function) WHERE toLower(f.id) CONTAINS toLower($text)
           RETURN f.id AS id, f.file AS file, f.line AS line ORDER BY id LIMIT 20""",
        text=text,
    )


def source(function_id: str) -> list[dict]:
    return run(
        "MATCH (f:Function {id: $id}) RETURN f.file AS file, f.line AS line, f.source AS source",
        id=function_id,
    )


def impact(function_id: str) -> list[dict]:
    """Every function that calls this one, directly or through others (up to 5 hops)."""
    return run(
        """MATCH p = (c:Function)-[:CALLS*1..5]->(t:Function {id: $id})
           WHERE c <> t
           RETURN c.id AS id, c.file AS file, min(length(p)) AS hops
           ORDER BY hops, id LIMIT 50""",
        id=function_id,
    )
