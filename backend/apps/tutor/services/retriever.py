"""Hybrid BM25 + optional vector cosine RAG retriever over verified curriculum chunks."""
from dataclasses import dataclass
import math
import re

from apps.curriculum.models import ContentChunk

# Bilingual Kinyarwanda -> English S4 Mathematics keyword bridge so Kinyarwanda
# queries match the English REB Student's Book reliably.
KINYARWANDA_MATH_BRIDGE: dict[str, list[str]] = {
    "imfuruka": ["angle", "angles", "degree", "radian"],
    "mpandeshatu": ["triangle", "triangles", "trigonometry"],
    "radian": ["radian", "radians", "degree", "circle"],
    "uburinganire": ["equation", "equations", "linear", "quadratic"],
    "urutonde": ["sequence", "set", "interval"],
    "imibare": ["numbers", "real", "math"],
    "nyakuri": ["real", "numbers"],
    "igiteranyo": ["sum", "addition"],
    "igabanya": ["division", "quotient", "rational"],
    "umugabane": ["ratio", "fraction", "proportion"],
    "inkomoko": ["root", "roots", "radical", "surd"],
    "umuzenguruko": ["circle", "trigonometric", "circumference"],
    "imitekerereze": ["logic", "proposition", "truth", "predicate"],
    "ukuri": ["truth", "true", "table", "valid"],
    "urusobe": ["matrix", "matrices", "determinant"],
    "determinant": ["determinant", "matrix", "inverse"],
    "amahirwe": ["probability", "event", "sample", "space"],
    "imipaka": ["limit", "limits", "continuity", "infinity"],
    "kugereranya": ["inequality", "inequalities"],
    "igipimo": ["measure", "dispersion", "variance", "standard", "deviation"],
    "ikigereranyo": ["mean", "variance", "deviation"],
    "imikorere": ["function", "functions", "polynomial", "domain"],
}

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "what", "how", "why",
    "when", "where", "which", "who", "whom", "into", "onto", "upon", "about",
    "are", "was", "were", "been", "being", "have", "has", "had", "does", "did",
    "can", "could", "would", "should", "will", "shall", "may", "might", "must",
    "in", "on", "at", "by", "to", "of", "or", "an", "as", "is", "be", "it",
    "you", "your", "we", "our", "they", "their", "my", "me", "explain", "help",
    "please", "find", "solve", "calculate", "determine", "show", "give", "hint",
    "step", "steps", "using", "write", "translate", "tell",
    "iki", "kandi", "muri", "kuri", "uko", "nka", "cyangwa", "mbwira", "sobanura",
    "fasha", "nyamuneka", "shaka", "ubona", "bisobanura", "ari", "cyo", "ni",
    "mu", "na", "ya", "wa", "za", "ba", "ku", "bw", "cya", "ngo", "gute",
}


@dataclass
class RetrievedChunk:
    chunk_id: int
    score: float
    content: str
    metadata: dict


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    max_score: float
    sufficient_evidence: bool
    max_matched_terms: int = 0


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) >= 2 and t not in STOPWORDS]


def expand_bilingual_query(query: str) -> list[str]:
    """Expand query tokens with Kinyarwanda-to-English mathematics equivalents."""
    raw_tokens = _tokenize(query)
    expanded = list(raw_tokens)
    for token in raw_tokens:
        if token in KINYARWANDA_MATH_BRIDGE:
            expanded.extend(KINYARWANDA_MATH_BRIDGE[token])
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for tok in expanded:
        if tok not in seen:
            seen.add(tok)
            unique.append(tok)
    return unique


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve_curriculum_chunks(
    query: str,
    chapter_id: int | None = None,
    topic_id: int | None = None,
    query_embedding: list[float] | None = None,
    top_k: int = 5,
    min_bm25_score: float = 0.85,
) -> RetrievalResult:
    """Retrieve the top-k grounded curriculum chunks using BM25 + optional cosine similarity."""
    query_terms = expand_bilingual_query(query)
    if not query_terms:
        return RetrievalResult(chunks=[], max_score=0.0, sufficient_evidence=False)

    qs = ContentChunk.objects.all()
    if chapter_id:
        chapter_qs = qs.filter(chapter_id=chapter_id)
        # Keep chapter-scoped if chapter has chunks
        if chapter_qs.exists():
            qs = chapter_qs

    candidates = list(qs.only("id", "content", "metadata", "embedding", "topic_id", "chapter_id"))
    if not candidates:
        return RetrievalResult(chunks=[], max_score=0.0, sufficient_evidence=False)

    # Compute corpus document frequencies for BM25
    doc_tokens_list: list[list[str]] = []
    doc_freq: dict[str, int] = {}
    total_len = 0
    for chunk in candidates:
        tokens = _tokenize(chunk.content)
        doc_tokens_list.append(tokens)
        total_len += len(tokens)
        for tok in set(tokens):
            doc_freq[tok] = doc_freq.get(tok, 0) + 1

    num_docs = len(candidates)
    avg_dl = (total_len / num_docs) if num_docs else 1.0
    k1 = 1.5
    b = 0.75

    scored: list[tuple[RetrievedChunk, int]] = []
    for chunk, tokens in zip(candidates, doc_tokens_list):
        if not tokens:
            continue
        tf_map: dict[str, int] = {}
        for tok in tokens:
            tf_map[tok] = tf_map.get(tok, 0) + 1

        bm25 = 0.0
        matched_terms = 0
        dl = len(tokens)
        for q_term in query_terms:
            tf = tf_map.get(q_term, 0)
            if tf == 0:
                continue
            matched_terms += 1
            df = doc_freq.get(q_term, 1)
            idf = max(0.75, math.log(1.0 + (num_docs - df + 0.5) / (df + 0.5)))
            denom = tf + k1 * (1.0 - b + b * (dl / max(avg_dl, 1.0)))
            bm25 += idf * ((tf * (k1 + 1.0)) / denom)

        if matched_terms == 0 and not (query_embedding and chunk.embedding):
            continue

        score = bm25
        # Small boost for exact topic match when learner picked a topic
        if topic_id and chunk.topic_id == topic_id and matched_terms > 0:
            score += 0.45

        if query_embedding and isinstance(chunk.embedding, list) and chunk.embedding:
            vec_sim = _cosine_similarity(query_embedding, chunk.embedding)
            if vec_sim > 0.3:
                score += vec_sim * 3.0

        if score > 0:
            scored.append(
                (
                    RetrievedChunk(
                        chunk_id=chunk.id,
                        score=round(score, 4),
                        content=chunk.content,
                        metadata=chunk.metadata or {},
                    ),
                    matched_terms,
                )
            )

    scored.sort(key=lambda item: item[0].score, reverse=True)
    top_pairs = scored[:top_k]
    top_chunks = [pair[0] for pair in top_pairs]
    max_score = top_chunks[0].score if top_chunks else 0.0
    max_matched = max((pair[1] for pair in top_pairs), default=0)

    raw_informative_count = len(_tokenize(query))
    required_terms = 2 if raw_informative_count >= 3 else 1
    sufficient = bool(
        top_chunks and max_score >= min_bm25_score and max_matched >= required_terms
    )
    return RetrievalResult(
        chunks=top_chunks,
        max_score=max_score,
        sufficient_evidence=sufficient,
        max_matched_terms=max_matched,
    )
