"""Hybrid Search Service combining dense vector similarity and sparse keyword search.

Owner: Member 2 (Backend & Database Lead)
Domain: /backend/app/services/rag
Specification: devdocs/p2/p2.2.txt (Chapters 6 & 7)
Architecture: docs/Architecture/ai-rag-engine.md
ADR: ADR-035 (Reciprocal Rank Fusion)
"""

import math
import re
from collections import Counter
from typing import Any
from uuid import UUID

from backend.app.models.document import Document
from backend.app.models.knowledge import DocumentChunk
from backend.app.services.rag.contracts import (
    DefaultRRFHybridFuser,
    HybridCandidateChunk,
    HybridSearchConfig,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


class HybridSearchService:
    """Orchestrates multi-tenant dense vector search (pgvector HNSW), sparse BM25 search, and RRF rank fusion."""

    def __init__(self, fuser: DefaultRRFHybridFuser | None = None):
        self.fuser = fuser or DefaultRRFHybridFuser()

    @staticmethod
    def _cosine_similarity(v1: list[float], v2: list[float]) -> float:
        if not v1 or not v2 or len(v1) != len(v2):
            return 0.0
        dot = sum(a * b for a, b in zip(v1, v2, strict=False))
        norm1 = math.sqrt(sum(a * a for a in v1))
        norm2 = math.sqrt(sum(b * b for b in v2))
        if norm1 == 0.0 or norm2 == 0.0:
            return 0.0
        return max(-1.0, min(1.0, dot / (norm1 * norm2)))

    @staticmethod
    def _is_postgres(db: AsyncSession) -> bool:
        try:
            bind = db.get_bind()
            return getattr(getattr(bind, "dialect", None), "name", "") == "postgresql"
        except Exception:  # noqa: BLE001
            return False

    async def _search_postgresql(
        self,
        db: AsyncSession,
        query: str,
        query_vector: list[float] | None,
        organization_id: UUID,
        active_config: HybridSearchConfig,
        project_id: UUID | None = None,
    ) -> list[HybridCandidateChunk]:
        """Executes native PostgreSQL pgvector HNSW cosine distance + tsvector ranking."""
        base_filters = [
            Document.organization_id == organization_id,
            Document.deleted_at.is_(None),
        ]
        if project_id and hasattr(Document, "project_id"):
            base_filters.append(Document.project_id == project_id)

        dense_candidates: list[HybridCandidateChunk] = []
        if query_vector:
            distance_expr = DocumentChunk.embedding.cosine_distance(query_vector)
            dense_stmt = (
                select(DocumentChunk, Document, (1.0 - distance_expr).label("sim"))
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(*base_filters, DocumentChunk.embedding.is_not(None))
                .order_by(distance_expr.asc())
                .limit(active_config.candidate_limit)
            )
            dense_rows = (await db.execute(dense_stmt)).all()
            for chunk, doc, sim in dense_rows:
                dense_candidates.append(
                    self._to_candidate(chunk, doc, dense_sim=float(sim or 0.0), sparse_score=0.0)
                )

        sparse_candidates: list[HybridCandidateChunk] = []
        if query.strip():
            ts_vec = func.to_tsvector("english", DocumentChunk.content)
            ts_query = func.plainto_tsquery("english", query)
            rank_expr = func.ts_rank_cd(ts_vec, ts_query)
            sparse_stmt = (
                select(DocumentChunk, Document, rank_expr.label("rank"))
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(*base_filters, ts_vec.op("@@")(ts_query))
                .order_by(rank_expr.desc())
                .limit(active_config.candidate_limit)
            )
            sparse_rows = (await db.execute(sparse_stmt)).all()
            for chunk, doc, rank in sparse_rows:
                sparse_candidates.append(
                    self._to_candidate(chunk, doc, dense_sim=0.0, sparse_score=float(rank or 0.0))
                )

        return self.fuser.fuse(
            dense_results=dense_candidates,
            sparse_results=sparse_candidates,
            config=active_config,
        )

    async def search(
        self,
        db: AsyncSession,
        query: str,
        query_vector: list[float] | None,
        organization_id: UUID,
        config: HybridSearchConfig | None = None,
        department_id: UUID | None = None,
        project_id: UUID | None = None,
    ) -> list[HybridCandidateChunk]:
        """Executes tenant-isolated hybrid retrieval and fuses candidate rankings via RRF."""
        active_config = config or HybridSearchConfig()

        if self._is_postgres(db):
            return await self._search_postgresql(
                db=db,
                query=query,
                query_vector=query_vector,
                organization_id=organization_id,
                active_config=active_config,
                project_id=project_id,
            )

        # SQLite / in-memory fallback with cosine similarity + Okapi BM25
        stmt = (
            select(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                Document.organization_id == organization_id,
                Document.deleted_at.is_(None),
            )
        )

        if project_id and hasattr(Document, "project_id"):
            stmt = stmt.where(Document.project_id == project_id)

        result = await db.execute(stmt)
        rows = result.all()

        if not rows:
            return []

        all_chunks: list[tuple[DocumentChunk, Document]] = rows

        # 1. Dense Vector Search scoring
        dense_candidates: list[HybridCandidateChunk] = []
        if query_vector:
            scored_dense: list[tuple[float, DocumentChunk, Document]] = []
            for chunk, doc in all_chunks:
                if chunk.embedding is not None:
                    sim = self._cosine_similarity(query_vector, chunk.embedding)
                    scored_dense.append((sim, chunk, doc))

            scored_dense.sort(key=lambda item: item[0], reverse=True)
            for sim, chunk, doc in scored_dense[: active_config.candidate_limit]:
                dense_candidates.append(
                    self._to_candidate(chunk, doc, dense_sim=sim, sparse_score=0.0)
                )

        # 2. Sparse Okapi BM25 Lexical Search scoring (k1=1.5, b=0.75)
        query_tokens = re.findall(r"\w+", query.lower())
        query_term_set = set(query_tokens)
        tokenized_docs = [re.findall(r"\w+", chunk.content.lower()) for chunk, _ in all_chunks]
        num_docs = len(tokenized_docs)
        avg_dl = sum(len(t) for t in tokenized_docs) / max(1, num_docs)
        doc_freqs: dict[str, int] = {}
        for term in query_term_set:
            doc_freqs[term] = sum(1 for toks in tokenized_docs if term in toks)

        k1, b = 1.5, 0.75
        scored_sparse: list[tuple[float, DocumentChunk, Document]] = []

        for (chunk, doc), chunk_tokens in zip(all_chunks, tokenized_docs, strict=False):
            if not chunk_tokens:
                continue
            tf_counts = Counter(chunk_tokens)
            dl = len(chunk_tokens)
            bm25 = 0.0
            for term in query_term_set:
                tf = tf_counts.get(term, 0)
                if tf == 0:
                    continue
                df = doc_freqs.get(term, 0)
                idf = math.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
                bm25 += idf * ((tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * (dl / max(1.0, avg_dl)))))

            if bm25 > 0.0:
                if query.lower() in chunk.content.lower():
                    bm25 += 2.0
                scored_sparse.append((bm25, chunk, doc))

        scored_sparse.sort(key=lambda item: item[0], reverse=True)
        sparse_candidates: list[HybridCandidateChunk] = []
        for score, chunk, doc in scored_sparse[: active_config.candidate_limit]:
            sparse_candidates.append(
                self._to_candidate(chunk, doc, dense_sim=0.0, sparse_score=score)
            )

        # 3. Reciprocal Rank Fusion (RRF)
        return self.fuser.fuse(
            dense_results=dense_candidates,
            sparse_results=sparse_candidates,
            config=active_config,
        )

    @staticmethod
    def _to_candidate(
        chunk: DocumentChunk,
        doc: Document,
        dense_sim: float,
        sparse_score: float,
    ) -> HybridCandidateChunk:
        meta: dict[str, Any] = chunk.metadata_json if isinstance(chunk.metadata_json, dict) else {}
        page_num = meta.get("page_number")
        section = meta.get("section_title")

        # Inject document scope metadata
        dept_id = getattr(doc, "department_id", None)
        proj_id = getattr(doc, "project_id", None)
        if dept_id:
            meta["department_id"] = str(dept_id)
        if proj_id:
            meta["project_id"] = str(proj_id)
        meta["document_title"] = doc.title

        return HybridCandidateChunk(
            chunk_id=chunk.id,
            document_id=doc.id,
            document_title=doc.title,
            document_version_id=chunk.document_version_id,
            page_number=page_num,
            section_title=section,
            content=chunk.content,
            dense_similarity=dense_sim,
            sparse_score=sparse_score,
            metadata=meta,
            created_at=chunk.created_at,
        )
