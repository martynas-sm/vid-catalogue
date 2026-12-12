from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from auth.dependencies import get_owned_catalog, require_visible_catalog
from database import get_db
from models import Catalog, TranscriptChunk, Video
from schemas.transcript import TranscriptResponse, TranscriptUpdateRequest
from services.embeddings import embed_texts
from services.transcripts import fetch_youtube_transcript, parse_transcript_text

router = APIRouter()


def _video_guard(catalog_id: int, video_id: int, db: Session) -> Video:
    video = db.get(Video, video_id)
    if video is None or video.catalog_id != catalog_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video with id {video_id} not found in catalog {catalog_id}",
        )
    return video


def _format_timestamp(seconds: float) -> str:
    total_secs = max(0, int(seconds))
    hours, rem = divmod(total_secs, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _make_transcript_links(catalog_id: int, video_id: int) -> dict[str, str]:
    return {
        "self": f"/catalogs/{catalog_id}/videos/{video_id}/transcript",
        "video": f"/catalogs/{catalog_id}/videos/{video_id}",
        "catalog": f"/catalogs/{catalog_id}",
    }


def _build_transcript_response(
    catalog_id: int, video_id: int, chunks: list[TranscriptChunk]
) -> dict:
    raw_lines = [f"[{_format_timestamp(c.start_time)}] {c.text}" for c in chunks]
    return {
        "catalog_id": catalog_id,
        "video_id": video_id,
        "chunks": [c.to_dict() for c in chunks],
        "raw_text": "\n".join(raw_lines),
        "links": _make_transcript_links(catalog_id, video_id),
    }


def _replace_video_transcript_chunks(
    db: Session, video_id: int, chunk_dicts: list[dict]
) -> list[TranscriptChunk]:
    db.query(TranscriptChunk).filter(TranscriptChunk.video_id == video_id).delete(
        synchronize_session=False
    )

    if not chunk_dicts:
        db.commit()
        return []

    texts = [c["text"] for c in chunk_dicts]
    embeddings = embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")

    new_chunks = [
        TranscriptChunk(
            video_id=video_id,
            chunk_index=idx,
            start_time=float(c["start_time"]),
            end_time=float(c["end_time"]),
            text=c["text"],
            embedding=embeddings[idx],
        )
        for idx, c in enumerate(chunk_dicts)
    ]
    db.add_all(new_chunks)
    db.commit()

    return (
        db.query(TranscriptChunk)
        .filter(TranscriptChunk.video_id == video_id)
        .order_by(TranscriptChunk.chunk_index.asc())
        .all()
    )


@router.get(
    "/catalogs/{catalog_id}/videos/{video_id}/transcript",
    response_model=TranscriptResponse,
    summary="Get transcript chunks for a video",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog or video not found"},
    },
)
def get_transcript(
    catalog_id: int,
    video_id: int,
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    _video_guard(catalog.id, video_id, db)
    chunks = (
        db.query(TranscriptChunk)
        .filter(TranscriptChunk.video_id == video_id)
        .order_by(TranscriptChunk.chunk_index.asc())
        .all()
    )
    return _build_transcript_response(catalog_id, video_id, chunks)


@router.put(
    "/catalogs/{catalog_id}/videos/{video_id}/transcript",
    response_model=TranscriptResponse,
    status_code=status.HTTP_200_OK,
    summary="Replace transcript chunks for a video from raw text or explicit chunks",
    responses={
        401: {"description": "Could not validate credentials"},
        403: {"description": "Forbidden: You do not own this catalog"},
        404: {"description": "Catalog or video not found"},
    },
)
def update_transcript(
    catalog_id: int,
    video_id: int,
    payload: TranscriptUpdateRequest,
    catalog: Catalog = Depends(get_owned_catalog),
    db: Session = Depends(get_db),
):
    _video_guard(catalog.id, video_id, db)

    if payload.chunks is not None:
        chunk_dicts = [c.model_dump() for c in payload.chunks]
    elif payload.raw_text is not None and payload.raw_text.strip() == "":
        chunk_dicts = []
    else:
        chunk_dicts = parse_transcript_text(payload.raw_text or "")

    chunks = _replace_video_transcript_chunks(db, video_id, chunk_dicts)
    return _build_transcript_response(catalog_id, video_id, chunks)


@router.post(
    "/catalogs/{catalog_id}/videos/{video_id}/transcript/fetch",
    response_model=TranscriptResponse,
    status_code=status.HTTP_200_OK,
    summary="Auto-fetch YouTube transcript captions for a video",
    responses={
        401: {"description": "Could not validate credentials"},
        403: {"description": "Forbidden: You do not own this catalog"},
        404: {"description": "Catalog or video not found"},
        422: {"description": "Could not fetch YouTube captions automatically"},
    },
)
def fetch_transcript(
    catalog_id: int,
    video_id: int,
    catalog: Catalog = Depends(get_owned_catalog),
    db: Session = Depends(get_db),
):
    video = _video_guard(catalog.id, video_id, db)

    try:
        chunk_dicts = fetch_youtube_transcript(video.url)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    chunks = _replace_video_transcript_chunks(db, video_id, chunk_dicts)
    return _build_transcript_response(catalog_id, video_id, chunks)


@router.delete(
    "/catalogs/{catalog_id}/videos/{video_id}/transcript",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete all transcript chunks for a video",
    responses={
        401: {"description": "Could not validate credentials"},
        403: {"description": "Forbidden: You do not own this catalog"},
        404: {"description": "Catalog or video not found"},
    },
)
def delete_transcript(
    catalog_id: int,
    video_id: int,
    catalog: Catalog = Depends(get_owned_catalog),
    db: Session = Depends(get_db),
):
    _video_guard(catalog.id, video_id, db)
    db.query(TranscriptChunk).filter(TranscriptChunk.video_id == video_id).delete(
        synchronize_session=False
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
