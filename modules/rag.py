"""
Module 6 (Retrieval Layer): Dynamic MongoDB Document Indexing & Vector Search (RAG)
Retrieves verified historical documents, object dossiers, and citations live from MongoDB.
Uses pure-Python TF-IDF (unigram + bigram) vector space cosine similarity, and optionally
OpenAI dense embeddings when OPENAI_API_KEY is configured — with zero native DLL issues.
"""

from collections import Counter
import math
import re
from config import Config


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
    "will", "with", "this", "these", "those", "about", "into", "what", "which",
    "who", "why", "how", "does", "do", "did", "can", "could", "tell", "me",
}


def _tokenize(text: str) -> list:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    filtered = [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]
    # Include unigrams + bigrams for stronger semantic phrase matching
    bigrams = [f"{filtered[i]}_{filtered[i + 1]}" for i in range(len(filtered) - 1)]
    return filtered + bigrams


def _cosine_dense(vec_a: list, vec_b: list) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _tfidf_cosine_scores(documents: list, query: str) -> list:
    """Pure-Python TF-IDF vectorization & cosine similarity across corpus documents."""
    doc_tokens = [_tokenize(doc) for doc in documents]
    q_tokens = _tokenize(query)
    if not q_tokens:
        return [0.0] * len(documents)

    n_docs = len(documents)
    df = Counter()
    for toks in doc_tokens:
        for term in set(toks):
            df[term] += 1

    def build_vec(toks: list) -> dict:
        tf = Counter(toks)
        total = max(len(toks), 1)
        vec = {}
        for term, count in tf.items():
            idf = math.log((1.0 + n_docs) / (1.0 + df.get(term, 0))) + 1.0
            vec[term] = (count / total) * idf
        return vec

    q_vec = build_vec(q_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    if q_norm == 0.0:
        return [0.0] * n_docs

    scores = []
    for toks in doc_tokens:
        d_vec = build_vec(toks)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values()))
        if d_norm == 0.0:
            scores.append(0.0)
            continue
        dot = sum(q_val * d_vec.get(term, 0.0) for term, q_val in q_vec.items())
        scores.append(dot / (q_norm * d_norm))
    return scores


class HeritageRAGRetriever:
    """Builds vector representations over MongoDB museum documents for grounded retrieval."""

    def __init__(self, db):
        self.db = db

    def _collect_corpus(self, object_id: str = None) -> list:
        """Assemble live retrieval chunks from MongoDB objects, documents, sources, and timeline."""
        chunks = []

        obj_query = {"archived": {"$ne": True}}
        if object_id:
            obj_query["object_id"] = object_id

        objects = list(self.db.historical_objects.find(obj_query))
        obj_map = {o["object_id"]: o for o in objects}

        for obj in objects:
            oid = obj["object_id"]
            refs = obj.get("references", [])
            ref_labels = [
                f"{r.get('title', 'Untitled')} ({r.get('author', 'Unknown')}, {r.get('year', 'n.d.')}) [{r.get('source_type', 'Secondary')}]"
                for r in refs
            ]
            chunks.append(
                {
                    "chunk_id": f"OBJ::{oid}",
                    "source_kind": "historical_object",
                    "object_id": oid,
                    "title": obj.get("name", oid),
                    "period": obj.get("period", "Unknown"),
                    "evidence_level": obj.get("evidence_classification", "Uncertain"),
                    "is_demonstration": bool(obj.get("is_demonstration", False)),
                    "references": ref_labels,
                    "structured": obj,
                    "text": (
                        f"{obj.get('name', '')} {oid} {obj.get('category', '')} "
                        f"Period: {obj.get('period', '')} Date: {obj.get('estimated_date', '')} "
                        f"Origin: {obj.get('origin', '')} Discovery: {obj.get('discovery_location', '')} "
                        f"Creator: {obj.get('creator', '')} Materials: {' '.join(obj.get('materials', []))} "
                        f"Importance: {obj.get('historical_importance', '')} "
                        f"Cultural significance: {obj.get('cultural_significance', '')} "
                        f"Verified facts: {' '.join(obj.get('verified_facts', []))} "
                        f"Archaeological evidence: {obj.get('archaeological_evidence', '')} "
                        f"Researcher observations: {obj.get('researcher_observations', '')} "
                        f"Conflicting interpretations: {obj.get('conflicting_interpretations', '')} "
                        f"Unknown missing information: {obj.get('unknown_information', '')} "
                        f"Preservation: {obj.get('preservation_condition', '')} {obj.get('exhibition_status', '')}"
                    ),
                }
            )

        # Include standalone archival documents if present
        doc_query = {"object_id": object_id} if object_id else {}
        for doc in self.db.historical_documents.find(doc_query):
            if doc.get("document_type") == "Curatorial Record" and doc.get("object_id") in obj_map:
                continue
            chunks.append(
                {
                    "chunk_id": f"DOC::{str(doc.get('_id'))}",
                    "source_kind": "historical_document",
                    "object_id": doc.get("object_id", ""),
                    "title": doc.get("title", "Archival Document"),
                    "period": "",
                    "evidence_level": doc.get("evidence_level", "Probable"),
                    "is_demonstration": bool(doc.get("is_demonstration", False)),
                    "references": [doc.get("title", "Museum Archival Document")],
                    "structured": doc,
                    "text": f"{doc.get('title', '')} {doc.get('content', '')}",
                }
            )

        # Include timeline periods & explicit gaps when searching collection-wide
        if not object_id:
            for tl in self.db.historical_timeline.find({}):
                chunks.append(
                    {
                        "chunk_id": f"TL::{tl.get('timeline_id', '')}",
                        "source_kind": "historical_timeline",
                        "object_id": ",".join(tl.get("linked_object_ids", [])),
                        "title": f"Timeline: {tl.get('period_name', '')}",
                        "period": tl.get("date_range", ""),
                        "evidence_level": tl.get("evidence_classification", "Uncertain"),
                        "is_demonstration": bool(tl.get("is_demonstration", False)),
                        "references": tl.get("references", []),
                        "structured": tl,
                        "text": (
                            f"{tl.get('period_name', '')} {tl.get('date_range', '')} "
                            f"Status: {tl.get('status', '')} {tl.get('summary', '')} "
                            f"Available evidence: {tl.get('available_evidence', '')} "
                            f"Missing information gap: {tl.get('missing_information', '')} "
                            f"Conflicting interpretations: {tl.get('conflicting_interpretations', '')}"
                        ),
                    }
                )

        return chunks

    def _openai_embed(self, texts: list):
        if not Config.OPENAI_API_KEY:
            return None
        try:
            from openai import OpenAI

            client = OpenAI(api_key=Config.OPENAI_API_KEY)
            resp = client.embeddings.create(model=Config.OPENAI_EMBEDDING_MODEL, input=texts)
            return [d.embedding for d in resp.data]
        except Exception:
            return None

    def retrieve(self, query: str, object_id: str = None, top_k: int = 4) -> list:
        corpus = self._collect_corpus(object_id=object_id)
        if not corpus:
            return []

        if object_id and len(corpus) == 1:
            corpus[0]["score"] = 1.0
            return corpus

        texts = [c["text"] for c in corpus]
        clean_query = (query or "").strip()
        if not clean_query:
            for c in corpus[:top_k]:
                c["score"] = 0.5
            return corpus[:top_k]

        embeddings = self._openai_embed(texts + [clean_query])
        if embeddings is not None and len(embeddings) == len(texts) + 1:
            doc_vecs = embeddings[:-1]
            q_vec = embeddings[-1]
            sims = [_cosine_dense(q_vec, dv) for dv in doc_vecs]
        else:
            sims = _tfidf_cosine_scores(texts, clean_query)

        scored = []
        q_lower = clean_query.lower()
        for idx, chunk in enumerate(corpus):
            score = float(sims[idx])
            if chunk.get("object_id") and chunk["object_id"].lower() in q_lower:
                score += 0.45
            if chunk.get("title") and any(w in q_lower for w in chunk["title"].lower().split() if len(w) > 4):
                score += 0.12
            if math.isnan(score):
                score = 0.0
            chunk["score"] = round(min(score, 1.0), 4)
            scored.append(chunk)

        scored.sort(key=lambda c: c["score"], reverse=True)
        if object_id:
            return scored[:top_k]
        return [c for c in scored if c["score"] >= 0.04][:top_k]
