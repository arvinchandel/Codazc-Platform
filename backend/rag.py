import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge_base"
SUPPORTED_EXTENSIONS = {".txt", ".md"}
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for",
    "from", "how", "i", "in", "is", "it", "me", "of", "on", "or", "that",
    "the", "this", "to", "what", "when", "where", "which", "who", "why",
    "with", "you", "your", "explain", "example", "summarize", "quiz",
}


def _tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenization excluding common stop words."""
    tokens = re.findall(r"[a-z0-9_+#]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]


def _load_chunks() -> list[dict[str, str]]:
    """Read all .txt and .md files in knowledge_base/ and split into section chunks."""
    if not KNOWLEDGE_DIR.exists():
        return []

    chunks: list[dict[str, str]] = []
    for path in sorted(KNOWLEDGE_DIR.iterdir()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        raw = path.read_text(encoding="utf-8", errors="ignore").strip()
        if not raw:
            continue

        # Split by markdown section headings (## ) or blank-line paragraphs
        sections = re.split(r"\n(?=##\s+)", raw)
        for section in sections:
            cleaned = section.strip()
            if not cleaned:
                continue
            if len(cleaned) <= 750:
                chunks.append({"source": path.name, "text": cleaned})
            else:
                paragraphs = [p.strip() for p in cleaned.split("\n\n") if p.strip()]
                heading = paragraphs[0] if paragraphs and paragraphs[0].startswith("#") else ""
                for para in paragraphs:
                    if para == heading:
                        continue
                    chunk_text = f"{heading}\n{para}".strip() if heading else para
                    chunks.append({"source": path.name, "text": chunk_text})
    return chunks


def retrieve_relevant_chunks(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Return top_k knowledge_base chunks ranked by TF-IDF cosine similarity + keyword boost."""
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    chunks = _load_chunks()
    if not chunks:
        return []

    doc_tokens_list = [_tokenize(c["text"]) for c in chunks]
    num_docs = len(chunks)

    # Document frequency across chunks
    df: Counter[str] = Counter()
    for tokens in doc_tokens_list:
        df.update(set(tokens))

    def tfidf_vector(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = max(len(tokens), 1)
        vec: dict[str, float] = {}
        for term, count in tf.items():
            if term not in df and term not in query_tokens:
                continue
            idf = math.log((1 + num_docs) / (1 + df.get(term, 0))) + 1.0
            vec[term] = (count / total) * idf
        return vec

    q_vec = tfidf_vector(query_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
    q_set = set(query_tokens)

    scored: list[dict[str, Any]] = []
    for chunk, tokens in zip(chunks, doc_tokens_list):
        if not tokens:
            continue
        d_vec = tfidf_vector(tokens)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0

        dot = sum(q_vec.get(term, 0.0) * weight for term, weight in d_vec.items())
        cosine = dot / (q_norm * d_norm)

        overlap = len(q_set & set(tokens)) / max(len(q_set), 1)
        score = cosine + 0.15 * overlap

        if cosine > 0.0:
            scored.append(
                {
                    "source": chunk["source"],
                    "text": chunk["text"],
                    "score": round(score, 4),
                }
            )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
