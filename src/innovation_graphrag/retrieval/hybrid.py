def retrieve_stub(query: str) -> dict:
    return {
        "query": query,
        "lexical_hits": ["doc:1"],
        "vector_hits": ["doc:2"],
        "graph_paths": [["concept:a", "cites", "concept:b"]],
    }
