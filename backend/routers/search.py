import math
import re
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from auth.dependencies import require_visible_catalog
from database import IS_POSTGRES, get_db
from models import Annotation, Catalog, TranscriptChunk, Video
from schemas.search import CatalogSearchResponse
from services.embeddings import embed_query

router = APIRouter()


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if len(vec_a) != len(vec_b) or not vec_a:
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _distance_to_score(distance: float | None) -> float:
    if distance is None:
        return 0.0
    val = float(distance)
    return 0.0 if math.isnan(val) else max(0.0, min(1.0, 1.0 - val))


def _make_hit(
    catalog_id: int,
    source_type: Literal["transcript", "annotation"],
    source_id: int,
    video_id: int,
    video_title: str,
    start_time: float,
    end_time: float,
    snippet: str,
    score: float,
) -> dict:
    links = {
        "video": f"/catalogs/{catalog_id}/videos/{video_id}",
        "catalog": f"/catalogs/{catalog_id}",
    }
    if source_type == "transcript":
        links["transcript"] = f"/catalogs/{catalog_id}/videos/{video_id}/transcript"
    else:
        links["annotation"] = (
            f"/catalogs/{catalog_id}/videos/{video_id}/annotations/{source_id}"
        )
    return {
        "source_type": source_type,
        "source_id": source_id,
        "video_id": video_id,
        "video_title": video_title,
        "start_time": start_time,
        "end_time": end_time,
        "snippet": snippet,
        "score": round(score, 4),
        "links": links,
    }


def _tokenize_query(q: str) -> list[str]:
    lowered = q.lower().strip()
    tokens = re.findall(r"[^\W_]{2,}", lowered) or re.findall(r"\w+", lowered)
    return list(dict.fromkeys(tokens))


def _keyword_score(text: str, query_tokens: list[str], lowered_q: str) -> float:
    text_lower = text.lower()
    matched = sum(1 for tok in query_tokens if tok in text_lower)
    if matched == 0:
        return 0.0
    bonus = 0.2 if len(lowered_q) >= 2 and lowered_q in text_lower else 0.0
    return min(1.0, (matched / len(query_tokens)) + bonus)


def _keyword_search(
    db: Session,
    catalog_id: int,
    q: str,
    limit: int,
    source: Literal["all", "transcript", "annotation"],
) -> list[dict]:
    query_tokens = _tokenize_query(q)
    if not query_tokens:
        return []

    lowered_q = q.lower().strip()
    hits: list[dict] = []

    if source in ("all", "transcript"):
        rows = (
            db.query(TranscriptChunk, Video.title)
            .join(Video, TranscriptChunk.video_id == Video.id)
            .filter(Video.catalog_id == catalog_id)
            .all()
        )
        for chunk, video_title in rows:
            score = _keyword_score(chunk.text, query_tokens, lowered_q)
            if score > 0:
                hits.append(
                    _make_hit(
                        catalog_id, "transcript", chunk.id, chunk.video_id,
                        video_title, chunk.start_time, chunk.end_time, chunk.text, score,
                    )
                )

    if source in ("all", "annotation"):
        rows = (
            db.query(Annotation, Video.title)
            .join(Video, Annotation.video_id == Video.id)
            .filter(Video.catalog_id == catalog_id)
            .all()
        )
        for ann, video_title in rows:
            score = _keyword_score(ann.text, query_tokens, lowered_q)
            if score > 0:
                hits.append(
                    _make_hit(
                        catalog_id, "annotation", ann.id, ann.video_id,
                        video_title, ann.from_dur, ann.to_dur, ann.text, score,
                    )
                )

    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:limit]


def _vector_search_postgres(
    db: Session,
    catalog_id: int,
    query_vec: list[float],
    limit: int,
    source: Literal["all", "transcript", "annotation"],
) -> list[dict]:
    hits: list[dict] = []

    if source in ("all", "transcript"):
        dist = TranscriptChunk.embedding.cosine_distance(query_vec).label("distance")
        stmt = (
            select(TranscriptChunk, Video.title, dist)
            .join(Video, TranscriptChunk.video_id == Video.id)
            .where(Video.catalog_id == catalog_id, TranscriptChunk.embedding.is_not(None))
            .order_by(dist)
            .limit(limit)
        )
        for chunk, video_title, distance in db.execute(stmt).all():
            hits.append(
                _make_hit(
                    catalog_id, "transcript", chunk.id, chunk.video_id,
                    video_title, chunk.start_time, chunk.end_time, chunk.text,
                    _distance_to_score(distance),
                )
            )

    if source in ("all", "annotation"):
        dist = Annotation.embedding.cosine_distance(query_vec).label("distance")
        stmt = (
            select(Annotation, Video.title, dist)
            .join(Video, Annotation.video_id == Video.id)
            .where(Video.catalog_id == catalog_id, Annotation.embedding.is_not(None))
            .order_by(dist)
            .limit(limit)
        )
        for ann, video_title, distance in db.execute(stmt).all():
            hits.append(
                _make_hit(
                    catalog_id, "annotation", ann.id, ann.video_id,
                    video_title, ann.from_dur, ann.to_dur, ann.text,
                    _distance_to_score(distance),
                )
            )

    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:limit]


def _vector_search_sqlite(
    db: Session,
    catalog_id: int,
    query_vec: list[float],
    limit: int,
    source: Literal["all", "transcript", "annotation"],
) -> list[dict]:
    hits: list[dict] = []

    if source in ("all", "transcript"):
        rows = (
            db.query(TranscriptChunk, Video.title)
            .options(undefer(TranscriptChunk.embedding))
            .join(Video, TranscriptChunk.video_id == Video.id)
            .filter(Video.catalog_id == catalog_id, TranscriptChunk.embedding.is_not(None))
            .all()
        )
        for chunk, video_title in rows:
            if chunk.embedding:
                hits.append(
                    _make_hit(
                        catalog_id, "transcript", chunk.id, chunk.video_id,
                        video_title, chunk.start_time, chunk.end_time, chunk.text,
                        _cosine_similarity(query_vec, chunk.embedding),
                    )
                )

    if source in ("all", "annotation"):
        rows = (
            db.query(Annotation, Video.title)
            .options(undefer(Annotation.embedding))
            .join(Video, Annotation.video_id == Video.id)
            .filter(Video.catalog_id == catalog_id, Annotation.embedding.is_not(None))
            .all()
        )
        for ann, video_title in rows:
            if ann.embedding:
                hits.append(
                    _make_hit(
                        catalog_id, "annotation", ann.id, ann.video_id,
                        video_title, ann.from_dur, ann.to_dur, ann.text,
                        _cosine_similarity(query_vec, ann.embedding),
                    )
                )

    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[:limit]


@router.get(
    "/catalogs/{catalog_id}/search",
    response_model=CatalogSearchResponse,
    summary="Semantic and keyword fallback search across transcripts and annotations in a catalog",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog not found"},
    },
)
def search_catalog(
    catalog_id: int,
    q: str = Query(..., min_length=1, max_length=500),
    limit: int = Query(10, ge=1, le=50),
    source: Literal["all", "transcript", "annotation"] = "all",
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    query_vec = embed_query(q)
    if query_vec is not None:
        search_fn = _vector_search_postgres if IS_POSTGRES else _vector_search_sqlite
        vector_hits = search_fn(db, catalog.id, query_vec, limit, source)
        if vector_hits:
            return {
                "catalog_id": catalog.id,
                "query": q,
                "search_mode": "vector",
                "results": vector_hits,
            }

    return {
        "catalog_id": catalog.id,
        "query": q,
        "search_mode": "keyword_fallback",
        "results": _keyword_search(db, catalog.id, q, limit, source),
    }
