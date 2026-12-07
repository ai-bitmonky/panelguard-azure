"""S2 Index: embeddings in a local Qdrant collection (no server) and a keyword (BM25) index."""
# YOUR FILE. Contract and spec: capstone_service/build/stages/02_index/README.md and the roadmap, section 6.2.
# Check it: python -m capstone_service.build.checks.check_s02
import json
import math
import shutil
from pathlib import Path

import numpy as np

from capstone_service.given import StageError, get_embedder, keyword_terms, load_embedder

COLLECTION = "chunks"
K1, B = 1.2, 0.75


class Index:
    """Everything a search needs. Given: you do not need to change this class."""

    def __init__(self, folder, chunks, embedder, client, bm25):
        self.folder, self.chunks, self.embedder, self.client, self.bm25 = folder, chunks, embedder, client, bm25

    def close(self):
        try:
            self.client.close()
        except Exception:
            pass


def index_text(chunk) -> str:
    """The text that is indexed for a chunk: its document title, a new line, its text."""
    raise NotImplementedError("S2 index_text")


def build_index(chunks, index_dir) -> dict:
    """Write the index folder: chunks.jsonl, embedder.npz, vectors.npy, bm25.json, meta.json. Returns meta."""
    raise NotImplementedError("S2 build_index")


def make_collection(chunks, vecs):
    """A local Qdrant collection in memory: one point per chunk, id = position, payload with the metadata."""
    raise NotImplementedError("S2 make_collection")


def load_index(index_dir) -> Index:
    """Read the index folder back into an Index (chunks, fitted embedder, Qdrant collection, BM25 statistics)."""
    raise NotImplementedError("S2 load_index")


def bm25_scores(index, query) -> np.ndarray:
    """One BM25 score per chunk (in index order) for the query."""
    raise NotImplementedError("S2 bm25_scores")


def vector_search(index, query, limit, positions=None) -> list[tuple[int, float]]:
    """(position, cosine score) of the `limit` closest chunks; only chunks in `positions` when it is given."""
    raise NotImplementedError("S2 vector_search")
