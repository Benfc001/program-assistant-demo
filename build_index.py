import re
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

PAGES_DIR = Path("data/pages")
DB_DIR = "chroma_db"
CHUNK_WORDS = 150   # size of each piece of text
OVERLAP = 30        # words shared between neighboring pieces

# menu/footer lines that repeat on every page
SKIP = {
    "skip to main content", "home", "about", "court approved classes",
    "programs & services", "telehealth", "referral partners", "contact",
    "class schedule", "socialize", "connect",
}


def load_page(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    match = re.search(r"https?://\S+", lines[0]) if lines else None
    source = match.group(0) if match else path.name
    body = []
    for line in lines[1:]:
        line = line.strip()
        if not line or line.lower() in SKIP:
            continue
        if (line.lower().endswith((".png", ".jpg", ".jpeg"))
                or "logo" in line.lower()
                or "all rights reserved" in line.lower()):
            continue
        body.append(line)
    return source, " ".join(body)


def chunk(text):
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    return [" ".join(words[i:i + CHUNK_WORDS])
            for i in range(0, max(len(words), 1), step)]


def main():
    model = SentenceTransformer("all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=DB_DIR)
    try:
        client.delete_collection("clearpath")   # rebuild from scratch
    except Exception:
        pass
    collection = client.create_collection("clearpath")

    ids, docs, metas = [], [], []
    for path in sorted(PAGES_DIR.glob("*.txt")):
        source, text = load_page(path)
        pieces = chunk(text)
        for i, piece in enumerate(pieces):
            ids.append(f"{path.stem}-{i}")
            docs.append(piece)
            metas.append({"source": source})
        print(f"{path.name}: {len(pieces)} chunks")

    embeddings = model.encode(docs).tolist()
    collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
    print(f"Stored {len(docs)} chunks.")

    # quick test: what does the search find?
    for question in ["How much are the court approved classes?",
                     "Where are you located?"]:
        q = model.encode([question]).tolist()
        result = collection.query(query_embeddings=q, n_results=2)
        print(f"\nQ: {question}")
        for doc, meta in zip(result["documents"][0], result["metadatas"][0]):
            print(f"  [{meta['source']}] {doc[:200]}...")


if __name__ == "__main__":
    main()