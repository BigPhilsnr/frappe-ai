#!/usr/bin/env python3
"""Read-only acceptance check for the documented Boror vector inventory."""
from pathlib import Path
import chromadb

ROOT = Path("/home/frappe/frappe-bench")
client = chromadb.PersistentClient(path=str(ROOT / "apps/copilot/chroma_db"))
collections = client.list_collections()
assert [c.name for c in collections] == ["memories"]
collection = client.get_collection("memories")
data = collection.get(include=["embeddings", "metadatas", "documents"])
ids = data["ids"]
assert len(ids) == 1203
assert len(set(ids)) == len(ids)
assert set(map(len, data["embeddings"])) == {384}
assert all(doc is not None for doc in data["documents"])
assert all(meta.get("namespace") for meta in data["metadatas"])
active = (ROOT / "apps/copilot/copilot/api/chat_strands.py").read_text()
assert "from copilot.api.tools.chroma_memory import chroma_memory" in active
storefront = Path("/home/boror-fe")
needles = ("chromadb", "pgvector", "vector_index", "sentence-transformers", "langchain_pg")
hits = []
for path in storefront.rglob("*"):
    if (not path.is_file() or "node_modules" in path.parts
            or ".lyon-artifacts" in path.parts or path.name.startswith(".env")):
        continue
    try:
        text = path.read_text(errors="ignore").lower()
    except OSError:
        continue
    if any(needle in text for needle in needles):
        hits.append(str(path))
assert not hits, f"storefront vector dependency references: {hits}"
print("RESULT: PASS (Boror Chroma inventory and storefront independence verified read-only)")
