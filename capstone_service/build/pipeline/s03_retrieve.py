"""S3 Retrieve: a question in, the best chunks out (vector, keyword or hybrid; metadata filter; rerank)."""
# YOUR FILE. Contract and spec: capstone_service/build/stages/03_retrieve/README.md and the roadmap, section 6.3.
# Check it: python -m capstone_service.build.checks.check_s03
from capstone_service.given import StageError, rerank_scores

from .s02_index import bm25_scores, index_text, vector_search

MODES = ("vector", "keyword", "hybrid")


def machine_filter(chunk, machine) -> bool:
    """True when the chunk can apply to this machine (model, variant, controller, serial range)."""
    raise NotImplementedError("S3 machine_filter")


def rrf(rank_lists, k=60) -> list[tuple[int, float]]:
    """Reciprocal rank fusion of several ranked lists of positions."""
    raise NotImplementedError("S3 rrf")


def search(index, query, k=6, mode="vector", machine=None, use_filter=False, rerank=False, candidates=30) -> list:
    """The k best chunks for the query, each a copy of the chunk dict plus position, score and rank."""
    raise NotImplementedError("S3 search")
