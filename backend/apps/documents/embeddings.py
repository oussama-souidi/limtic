"""Local text embeddings (§26.3). Nothing leaves the server: the model runs in-process.

`settings.EMBEDDING_MODEL` is a sentence-transformers model name (default multilingual e5), or
"hash" — a deterministic bag-of-words vector used by tests, so they never download a model.
Vectors are L2-normalised, so cosine similarity = dot product = 1 - pgvector's `<=>`.
"""

import hashlib
import math
import re
from functools import cache

from django.conf import settings

HASH_DIM = 256


def enabled() -> bool:
    return bool(getattr(settings, "EMBEDDINGS_ENABLED", False))


@cache
def _model(name: str):
    # shortcut: one model copy per process (api workers + worker, ~500 MB each for e5-small);
    # move to a shared embedding service if RAM gets tight.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name, device="cpu")


def _hash_vector(text: str) -> list[float]:
    vec = [0.0] * HASH_DIM
    for word in re.findall(r"\w{3,}", text.lower()):
        vec[int(hashlib.md5(word.encode()).hexdigest(), 16) % HASH_DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed(texts: list[str], kind: str = "passage") -> list[list[float]]:
    """`kind` is "query" or "passage" (e5 needs the prefix it was trained with)."""
    name = settings.EMBEDDING_MODEL
    if name == "hash":
        return [_hash_vector(t) for t in texts]
    prefixed = [f"{kind}: {t}" for t in texts]
    return _model(name).encode(prefixed, batch_size=16, normalize_embeddings=True,
                                show_progress_bar=False).tolist()


def to_sql(vec: list[float]) -> str:
    """pgvector text literal, sent as a bound parameter and cast with ::vector."""
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"
