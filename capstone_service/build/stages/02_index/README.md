# S2 Index

Effort: medium. Required. Your file: `capstone_service/build/pipeline/s02_index.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.2 (Stage S2 Index). This page is generated from `capstone_service/build/stages.json`.

Make the chunks searchable in two ways: a vector index (each chunk becomes a vector from the embedding model; Qdrant finds the closest vectors) and a keyword index (BM25 counts the query words in each chunk, rare words count more). Qdrant runs in local mode inside Python: no server, nothing to install. The index folder holds everything, so a run builds it once and loads it after that.

## Contract
```python
class Index  # given: folder, chunks, embedder, client, bm25; close()
def index_text(chunk) -> str
def build_index(chunks, index_dir) -> dict
def make_collection(chunks, vecs)  # a qdrant_client.QdrantClient
def load_index(index_dir) -> Index
def bm25_scores(index, query) -> np.ndarray
def vector_search(index, query, limit, positions=None) -> list[tuple[int, float]]
```
Constants: `COLLECTION = "chunks"`, `K1 = 1.2`, `B = 0.75`.

## Toy example
Three chunks with the index texts `oil cooler fins`, `separator element`, `oil filter element`. For the query `oil element`: `oil` is in 2 of 3 chunks, `element` in 2 of 3, so each has `idf = log(1 + (3 - 2 + 0.5) / (2 + 0.5)) = 0.47`. The third chunk contains both words and gets the highest BM25 score. `vector_search(index, "oil element", 2)` returns two `(position, score)` pairs, the closest first, for example `[(2, 0.83), (0, 0.41)]`.

## Spec
- `index_text(chunk)` = `f"{chunk['title']}\n{chunk['text']}"`. Both indexes use this text.
- `build_index(chunks, index_dir)`:
  - `StageError` when there are no chunks, or when the chunk ids are not sorted (the position of a chunk in the list is its id in every index).
  - Remove `index_dir` if it exists, create it, write `chunks.jsonl` (one `json.dumps(c, sort_keys=True)` per line).
  - `emb = get_embedder().fit(texts)` on the index texts of ALL chunks, in order; `emb.save(index_dir / "embedder.npz")`; `vecs = emb.embed(texts)`; `np.save(index_dir / "vectors.npy", vecs)`.
  - BM25 statistics in `bm25.json`: `n` (number of chunks), `doc_len` (number of `keyword_terms` of each index text), `avgdl` (their mean), `df` (for each term, the number of chunks that contain it).
  - `meta.json` = `{"n_chunks": n, "embedder": emb.name, "dim": vecs.shape[1]}`; return it.
- `make_collection(chunks, vecs)`: `QdrantClient(":memory:")`; a collection `chunks` with `VectorParams(size=dim, distance=Distance.COSINE)`; one `PointStruct` per chunk with `id = position`, the vector, and the payload `chunk_id, doc_id, revision, doc_type, status, position`; upsert in batches of 256. Return the client.
- `load_index(index_dir)`: `StageError` when `meta.json` is missing. Read the chunks, `bm25.json` and add `bm25["tf"]` = for each chunk a dict term -> count of its `keyword_terms(index_text(chunk))`; `load_embedder(index_dir / "embedder.npz")`; `np.load(vectors.npy)`; return `Index(index_dir, chunks, embedder, make_collection(chunks, vecs), bm25)`.
- `bm25_scores(index, query)`: one score per chunk (numpy array, index order). For each DISTINCT term of `keyword_terms(query)` with `df > 0`: `idf = log(1 + (n - df + 0.5) / (df + 0.5))`; every chunk with `f = tf[term] > 0` gets `idf * f * (K1 + 1) / (f + K1 * (1 - B + B * doc_len / avgdl))`.
- `vector_search(index, query, limit, positions=None)`: `q = index.embedder.embed([query])[0]`; `client.query_points("chunks", query=q.tolist(), limit=limit, query_filter=...)`; when `positions` is given the filter is `Filter(must=[FieldCondition(key="position", match=MatchAny(any=positions))])`. Return `(payload["position"], score)` pairs sorted by `(-round(score, 6), position)`.

## Check
```bash
python -m capstone_service.build.checks.check_s02
python -m capstone_service.build.status --explain --stage S2
```

## Walkthrough (plain steps, no code)
1. index_text: one line of code.
2. build_index: check the chunks, prepare the folder, write chunks.jsonl.
3. Fit the given embedder on all index texts, save it, embed the texts, save the vectors.
4. Count the BM25 statistics (doc_len, df, avgdl) and write bm25.json and meta.json.
5. make_collection: create the in-memory Qdrant collection and put one point per chunk into it.
6. load_index: read the files back; count the terms per chunk (tf); build the collection; return the Index.
7. bm25_scores: the formula of the spec, term by term.
8. vector_search: embed the query, ask Qdrant, sort the pairs as the spec says. Run the check: the last check builds the index of the real world from your S1 chunks and compares results.

## Hints (one at a time)
1. `from qdrant_client import QdrantClient` and `from qdrant_client.models import Distance, PointStruct, VectorParams, Filter, FieldCondition, MatchAny`.
2. `keyword_terms` (given) gives the words of a text without stop words; count them with a dict or `collections.Counter`.
3. `res = client.query_points(...).points`; each point has `.payload` and `.score`.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'build_index did not write vectors.npy' | vectors only put into Qdrant | also np.save the vectors: load_index needs them |
| 'build_index accepted chunks that are not sorted' | no order check | compare the ids with sorted(ids) and raise StageError |
| 'the first chunk has 'cooler' twice' | tf counted on the chunk text only | count the terms of index_text (title and text) |
| 'For 'E-110 oil cooler' the scores are ...' | a different idf or the length term forgotten | use the exact formula of the spec with K1 = 1.2 and B = 0.75 |
| 'Stop words count' | the query split with .split() instead of keyword_terms | use keyword_terms for the query and for the chunks |
| 'vector_search gave positions ..., expected ...' | results not sorted, or ids taken instead of payload positions | sort by (-round(score, 6), position) using payload['position'] |
| 'With positions=[1, 3, 5] only those chunks may come back' | the filter applied after the search, or not at all | pass query_filter with MatchAny on the field position |
| RuntimeError 'Storage folder ... is already accessed' | QdrantClient(path=...) used | use QdrantClient(":memory:") filled from vectors.npy |
| 'BM25 for ... top 5 ..., expected ...' in the last check | your S1 chunks differ, or index_text differs | make the S1 check pass first; then compare index_text |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s02` shows all checks pass.
- [ ] You searched the real index once by hand with a code like E-217 in both ways and saw the difference.
- [ ] You can explain why the embedding model does not see codes like E-217.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S2 (Index) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s02_index.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
class Index  # given: folder, chunks, embedder, client, bm25; close()
def index_text(chunk) -> str
def build_index(chunks, index_dir) -> dict
def make_collection(chunks, vecs)  # a qdrant_client.QdrantClient
def load_index(index_dir) -> Index
def bm25_scores(index, query) -> np.ndarray
def vector_search(index, query, limit, positions=None) -> list[tuple[int, float]]
```
Constants: `COLLECTION = "chunks"`, `K1 = 1.2`, `B = 0.75`.

Spec:
- `index_text(chunk)` = `f"{chunk['title']}\n{chunk['text']}"`. Both indexes use this text.
- `build_index(chunks, index_dir)`:
  - `StageError` when there are no chunks, or when the chunk ids are not sorted (the position of a chunk in the list is its id in every index).
  - Remove `index_dir` if it exists, create it, write `chunks.jsonl` (one `json.dumps(c, sort_keys=True)` per line).
  - `emb = get_embedder().fit(texts)` on the index texts of ALL chunks, in order; `emb.save(index_dir / "embedder.npz")`; `vecs = emb.embed(texts)`; `np.save(index_dir / "vectors.npy", vecs)`.
  - BM25 statistics in `bm25.json`: `n` (number of chunks), `doc_len` (number of `keyword_terms` of each index text), `avgdl` (their mean), `df` (for each term, the number of chunks that contain it).
  - `meta.json` = `{"n_chunks": n, "embedder": emb.name, "dim": vecs.shape[1]}`; return it.
- `make_collection(chunks, vecs)`: `QdrantClient(":memory:")`; a collection `chunks` with `VectorParams(size=dim, distance=Distance.COSINE)`; one `PointStruct` per chunk with `id = position`, the vector, and the payload `chunk_id, doc_id, revision, doc_type, status, position`; upsert in batches of 256. Return the client.
- `load_index(index_dir)`: `StageError` when `meta.json` is missing. Read the chunks, `bm25.json` and add `bm25["tf"]` = for each chunk a dict term -> count of its `keyword_terms(index_text(chunk))`; `load_embedder(index_dir / "embedder.npz")`; `np.load(vectors.npy)`; return `Index(index_dir, chunks, embedder, make_collection(chunks, vecs), bm25)`.
- `bm25_scores(index, query)`: one score per chunk (numpy array, index order). For each DISTINCT term of `keyword_terms(query)` with `df > 0`: `idf = log(1 + (n - df + 0.5) / (df + 0.5))`; every chunk with `f = tf[term] > 0` gets `idf * f * (K1 + 1) / (f + K1 * (1 - B + B * doc_len / avgdl))`.
- `vector_search(index, query, limit, positions=None)`: `q = index.embedder.embed([query])[0]`; `client.query_points("chunks", query=q.tolist(), limit=limit, query_filter=...)`; when `positions` is given the filter is `Filter(must=[FieldCondition(key="position", match=MatchAny(any=positions))])`. Return `(payload["position"], score)` pairs sorted by `(-round(score, 6), position)`.

Toy example:
Three chunks with the index texts `oil cooler fins`, `separator element`, `oil filter element`. For the query `oil element`: `oil` is in 2 of 3 chunks, `element` in 2 of 3, so each has `idf = log(1 + (3 - 2 + 0.5) / (2 + 0.5)) = 0.47`. The third chunk contains both words and gets the highest BM25 score. `vector_search(index, "oil element", 2)` returns two `(position, score)` pairs, the closest first, for example `[(2, 0.83), (0, 0.41)]`.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S2
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
