import json
import hashlib


def load_documents(path: str) -> list[dict]:
    """Load and deduplicate documents from a JSON file."""
    with open(path, encoding="utf-8") as f:
        documents = json.load(f)

    seen = set()
    result = []
    for doc in documents:
        url = doc.get("url_sursa", "").strip()
        if url:
            key = url
        else:
            raw = (doc.get("titlu", "") + doc.get("instanta", "") + doc.get("data", ""))
            key = hashlib.sha256(raw.encode("utf-8")).hexdigest()

        if key not in seen:
            seen.add(key)
            result.append(doc)

    return result


def search_documents(documents: list[dict], query: str) -> list[dict]:
    """Search documents by keyword. Case-insensitive substring match."""
    if not query or not query.strip():
        return []

    q = query.strip().lower()
    matches = []
    for doc in documents:
        titlu = doc.get("titlu", "").lower()
        rezumat = doc.get("rezumat", "").lower()
        cuvinte = [kw.lower() for kw in doc.get("cuvinte_cheie", [])]

        if q in titlu or q in rezumat or any(q in kw for kw in cuvinte):
            matches.append(doc)

    matches.sort(key=lambda d: d.get("data", ""), reverse=True)
    return matches
