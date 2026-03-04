import sqlite3
import json
from pathlib import Path

DB_PATH = "repos/innovation-graphrag/innovation_graphrag.db"
OUTPUT_HTML = "repos/innovation-graphrag/artifacts/graph_viz.html"

def generate_viz():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    
    nodes = []
    edges = []
    
    # Fetch Documents
    docs = con.execute("SELECT id, title, type FROM documents").fetchall()
    for d in docs:
        nodes.append({
            "id": d["id"],
            "label": d["title"][:20] + "...",
            "title": d["title"],
            "group": "document",
            "value": 10
        })

    # Fetch Authors
    authors = con.execute("SELECT id, name FROM authors").fetchall()
    for a in authors:
        nodes.append({
            "id": a["id"],
            "label": a["name"],
            "group": "author",
            "value": 5
        })

    # Fetch Concepts (limit to top connected ones to reduce clutter if needed, but 57 is fine)
    concepts = con.execute("SELECT id, name FROM concepts").fetchall()
    for c in concepts:
        nodes.append({
            "id": c["id"],
            "label": c["name"],
            "group": "concept",
            "value": 3
        })

    # Edges: Authorship
    authorships = con.execute("SELECT doc_id, author_id FROM authorships").fetchall()
    for link in authorships:
        edges.append({
            "from": link["author_id"],
            "to": link["doc_id"],
            "label": "authored"
        })

    # Edges: Concepts
    doc_concepts = con.execute("SELECT doc_id, concept_id FROM doc_concepts").fetchall()
    for link in doc_concepts:
        edges.append({
            "from": link["doc_id"],
            "to": link["concept_id"],
            "color": {"color": "#e0e0e0"}
        })

    # HTML Template with vis.js
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Innovation Graph Viz</title>
        <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
        <style type="text/css">
            #mynetwork {{
                width: 100%;
                height: 800px;
                border: 1px solid lightgray;
                background-color: #f9f9f9;
            }}
            body {{ font-family: sans-serif; margin: 0; padding: 20px; }}
            h1 {{ margin-top: 0; }}
        </style>
    </head>
    <body>
        <h1>Innovation Graph: {len(docs)} Docs, {len(authors)} Authors</h1>
        <div id="mynetwork"></div>
        <script type="text/javascript">
            var nodes = new vis.DataSet({json.dumps(nodes)});
            var edges = new vis.DataSet({json.dumps(edges)});

            var container = document.getElementById('mynetwork');
            var data = {{
                nodes: nodes,
                edges: edges
            }};
            var options = {{
                nodes: {{
                    shape: 'dot',
                    scaling: {{
                        min: 10,
                        max: 30
                    }},
                    font: {{
                        size: 12,
                        face: 'Tahoma'
                    }}
                }},
                groups: {{
                    document: {{ color: '#FF9900', shape: 'square' }},
                    author: {{ color: '#2B7CE9', shape: 'dot' }},
                    concept: {{ color: '#97C2FC', shape: 'ellipse' }}
                }},
                edges: {{
                    width: 0.15,
                    color: {{ inherit: 'from' }},
                    smooth: {{
                        type: 'continuous'
                    }}
                }},
                physics: {{
                    stabilization: false,
                    barnesHut: {{
                        gravitationalConstant: -8000,
                        springConstant: 0.04,
                        springLength: 95
                    }}
                }}
            }};
            var network = new vis.Network(container, data, options);
        </script>
    </body>
    </html>
    """
    
    Path(OUTPUT_HTML).parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_HTML, "w") as f:
        f.write(html_content)
    
    print(f"Visualization generated at: {OUTPUT_HTML}")

if __name__ == "__main__":
    generate_viz()
