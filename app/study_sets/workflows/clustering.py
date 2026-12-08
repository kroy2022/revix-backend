from starlette.middleware import P
from app.clients import get_supabase_client
from app.documents.schemas.helpers import Document, DocumentChunk
from app.global_schemas.creation_states import StudySetStatus
from app.study_sets.service import update_study_set_status
from app.documents.service import get_document_chunks_for_documents
from app.documents.vector_storage import fetch_vectors
from uuid import UUID

import numpy as np
from collections import defaultdict, Counter
from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import silhouette_score
from scipy.spatial.distance import pdist, squareform

supabase = get_supabase_client()


def _norm(X):
    return X / np.clip(np.linalg.norm(X, axis=-1, keepdims=True), 1e-12, None)


def build_matrix(chunks, dims=1024, smooth=0.15):
    """Row i of the result corresponds to chunks[i]. No reordering."""
    X = _norm(np.asarray([c["embedding"] for c in chunks], dtype=np.float32)[:, :dims])

    # neighbors = adjacent chunks within the same document only
    by_doc = defaultdict(list)
    for i, c in enumerate(chunks):
        by_doc[c["document_id"]].append(i)

    S = X.copy()
    for idxs in by_doc.values():
        idxs.sort(key=lambda i: chunks[i]["page_number"] or 0)  # stable: keeps array order on ties
        for pos, i in enumerate(idxs):
            nbrs = [idxs[j] for j in (pos - 1, pos + 1) if 0 <= j < len(idxs)]
            if nbrs:
                S[i] = (1 - smooth * len(nbrs)) * X[i] + smooth * X[nbrs].sum(axis=0)

    mean = S.mean(axis=0)
    return _norm(S - mean), mean  # persist `mean` if you want incremental assignment later


def cluster_chunks(S, k_min=2, k_max=40, tolerance=0.1, min_silhouette=0.05, step=1):
    n = len(S)
    if n < 6:
        return np.zeros(n, dtype=int)

    cond = pdist(S, metric="cosine")        # computed once
    Z = linkage(cond, method="average")
    D = squareform(cond)

    scores = {}
    for k in range(k_min, min(k_max, n // 3) + 1, step):
        labels = fcluster(Z, k, criterion="maxclust")
        if 2 <= len(set(labels)) < n:
            scores[k] = silhouette_score(D, labels, metric="precomputed")

    # no meaningful structure -> treat the whole upload as one topic
    if not scores or max(scores.values()) < min_silhouette:
        return np.zeros(n, dtype=int)

    best = max(scores.values())
    cutoff = best - tolerance * abs(best)
    k = max(k for k, s in scores.items() if s >= cutoff)
    return fcluster(Z, k, criterion="maxclust") - 1


def absorb_small(S, labels, min_size=3, min_sim=0.35):
    labels = labels.copy()
    ids, counts = np.unique(labels, return_counts=True)
    big = ids[counts >= min_size]
    small = ids[counts < min_size]
    if len(big) == 0:
        return labels
    cents = _norm(np.stack([S[labels == c].mean(axis=0) for c in big]))
    for c in small:
        for i in np.where(labels == c)[0]:
            sims = cents @ S[i]
            labels[i] = big[sims.argmax()] if sims.max() >= min_sim else -1
    return labels


def build_clusters(chunks, labels, S):
    clusters, assignments = [], {}
    for lab in np.unique(labels):
        idx = np.sort(np.where(labels == lab)[0])

        if lab == -1:   # kept and flagged, but never treated as a topic
            for i in idx:
                assignments[chunks[i]["id"]] = {"cluster_id": None, "score": None}
            continue

        centroid = _norm(S[idx].mean(axis=0))
        sims = S[idx] @ centroid
        for i, s in zip(idx, sims):
            assignments[chunks[i]["id"]] = {"cluster_id": int(lab), "score": float(s)}

        top = idx[np.argsort(-sims)[:5]]
        clusters.append({
            "cluster_id": int(lab),
            "chunk_ids": [chunks[i]["id"] for i in idx],
            "doc_ids": list(dict.fromkeys(chunks[i]["document_id"] for i in idx)),
            "representative_chunk_ids": [chunks[i]["id"] for i in top],  # for naming only
            "top_headers": [h for h, _ in Counter(
                chunks[i]["section_header"] for i in idx if chunks[i]["section_header"]
            ).most_common(3)],
            "cohesion": float(sims.mean()),
            "centroid": centroid.tolist(),
        })

    # shares are relative to ALL of a doc's chunks, so the remainder is "unassigned"
    totals = Counter(c["document_id"] for c in chunks)
    doc_counts = defaultdict(Counter)
    for c, lab in zip(chunks, labels):
        if lab != -1:
            doc_counts[c["document_id"]][int(lab)] += 1
    doc_topics = {
        d: {cl: n / totals[d] for cl, n in cnt.items()}
        for d, cnt in doc_counts.items()
    }
    unassigned_ids = [chunks[i]["id"] for i in np.where(labels == -1)[0]]
    return clusters, assignments, doc_topics, unassigned_ids

def cluster_documents(chunks):
    S, mean = build_matrix(chunks)
    labels = absorb_small(S, cluster_chunks(S))
    return build_clusters(chunks, labels, S)


def topic_generation_controller(set_id: UUID, documents: list[Document]) -> bool:
    try:
        # 1. Get document chunks for documents
        document_chunks: list[DocumentChunk] = get_document_chunks_for_documents([doc.id for doc in documents])

        # 2. Fetch vectors for documents
        vectors = fetch_vectors([doc.id for doc in documents])

        # Create lookup dictionary using vector IDs
        embeddings_by_id = {}
        for vector in vectors:
            embeddings_by_id[vector.id] = vector.vector

        # Attach embeddings to corresponding chunks
        doc_chunks_with_embeddings = []
        for chunk in document_chunks:
            doc_chunks_with_embeddings.append({
                "id": chunk.id,
                "document_id": chunk.document_id,
                "page_number": chunk.page_number,
                "section_header": chunk.section_header,
                "content": chunk.content,
                "embedding": embeddings_by_id.get(chunk.id)
            })

        # 3. Generate topics
        clusters, assignments, doc_topics, unassigned_ids = cluster_documents(document_chunks)
        print(f"Clusters: {clusters}")
        print(f"Assignments: {assignments}")
        print(f"Doc topics: {doc_topics}")
        print(f"Unassigned ids: {unassigned_ids}")

        # TODO: START HERE: 3. Store Payload in DB
        

    except Exception as e:
        print(f"Error performing topic generation: {str(e)}")
        return False