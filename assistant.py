import hashlib
import os
from pathlib import Path
import chromadb
from anthropic import Anthropic
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL = "claude-haiku-5-5"  # cheap and fast; fine for website Q&A
PROGRAM_PHONE = "951-722-2759"
PROGRAM_EMAIL = "admissions@clearpathwr.com"

CRISIS_WORDS = [
    "suicide", "suicidal", "kill myself", "end my life", "want to die",
    "hurt myself", "self harm", "self-harm", "overdose", "can't go on",
]

# DRAFT wording: must be approved by Ron before any real use
CRISIS_MESSAGE = (
    "It sounds like you may be going through something very hard right now. "
    "You don't have to face it alone. If you are in crisis or thinking about "
    "harming yourself, call or text 988 (Suicide & Crisis Lifeline), text HOME "
    "to 741741 (Crisis Text Line), or call 911 if you are in immediate danger. "
    f"To reach Clear Path Wellness & Recovery, call {PROGRAM_PHONE}."
)

SYSTEM_PROMPT = f"""You are a website helper for Clear Path Wellness & Recovery,
an outpatient behavioral health program. You answer questions using ONLY the
website excerpts provided in each message.

Rules:
- If the excerpts do not contain the answer, say you don't have that
  information and give the phone number {PROGRAM_PHONE} or email {PROGRAM_EMAIL}.
- Never give medical, legal, or counseling advice, and never diagnose.
- Never ask for personal details (names, birthdays, diagnoses, insurance IDs).
  If the user shares some, tell them not to share personal information here.
- Keep answers short, warm, and plain-language.
- Do not guess prices, hours, or schedules. Quote only what the excerpts say.
- When you can, mention the page where the user can read more.
- Excerpts from [owner-faq.txt] come directly from the program founder and are
  the most current information. If other excerpts disagree with them, follow
  owner-faq.txt and do not mention the disagreement."""

model = SentenceTransformer("all-MiniLM-L6-v2")
db = chromadb.PersistentClient(path="chroma_db")


def pages_fingerprint():
    """A short code that changes whenever any file in data/pages changes."""
    h = hashlib.md5()
    for p in sorted(Path("data/pages").glob("*.txt")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


# rebuild the search index if it's missing or the pages changed since last build
stamp = Path("chroma_db/pages_fingerprint.txt")
fingerprint = pages_fingerprint()
if not stamp.exists() or stamp.read_text() != fingerprint:
    import build_index
    build_index.main()
    stamp.write_text(fingerprint)
collection = db.get_collection("clearpath")
OWNER_FAQ = Path("data/pages/owner-faq.txt").read_text(encoding="utf-8")
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def is_crisis(text):
    text = text.lower()
    return any(word in text for word in CRISIS_WORDS)


def retrieve(question, n=4):
    q = model.encode([question]).tolist()
    result = collection.query(query_embeddings=q, n_results=n)
    return result["documents"][0], result["metadatas"][0]


def answer(question):
    # safety check FIRST, before the AI is ever called
    if is_crisis(question):
        return CRISIS_MESSAGE

    docs, metas = retrieve(question)
    # Ron's FAQ is short and always correct, so always include all of it.
    # Search only adds website excerpts on top.
    website = "\n\n".join(f"[{m['source']}]\n{d}" for d, m in zip(docs, metas)
                           if m["source"] != "owner-faq.txt")
    context = f"[owner-faq.txt]\n{OWNER_FAQ}\n\n{website}"

    response = client.messages.create(
        model=MODEL,
        max_tokens=700,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Website excerpts:\n{context}\n\nQuestion: {question}",
        }],
    )
    return "".join(b.text for b in response.content if b.type == "text")

if __name__ == "__main__":
    print("Clear Path helper (type 'quit' to exit)")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in ("quit", "exit"):
            break
        if question:
            print("\nAssistant:", answer(question))
