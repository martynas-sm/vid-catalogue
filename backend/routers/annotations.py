from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, joinedload

from auth.dependencies import (
    can_view_catalog,
    get_current_user,
    get_owned_annotation,
    require_visible_catalog,
)
from database import get_db
from models import Annotation, Catalog, User, Video
from schemas.annotation import (
    AnnotationCreate,
    AnnotationListResponse,
    AnnotationResponse,
    AnnotationUpdate,
)
from schemas.common import make_pagination_links
from services.embeddings import embed_texts

router = APIRouter()


def _video_guard(catalog_id: int, video_id: int, db: Session) -> Video:
    video = db.get(Video, video_id)
    if video is None or video.catalog_id != catalog_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video with id {video_id} not found in catalog {catalog_id}",
        )
    return video


def make_annotation_links(
    catalog_id: int, video_id: int, annotation_id: int
) -> dict[str, str]:
    return {
        "self": f"/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}",
        "video": f"/catalogs/{catalog_id}/videos/{video_id}",
        "catalog": f"/catalogs/{catalog_id}",
    }


def _serialize_annotation(
    annotation: Annotation,
    catalog_id: int,
    video_id: int,
    author_username: str | None = None,
) -> dict:
    resolved_author = (
        author_username
        if author_username is not None
        else (annotation.author.username if annotation.author is not None else None)
    )
    return {
        **annotation.to_dict(),
        "author_username": resolved_author,
        "links": make_annotation_links(catalog_id, video_id, annotation.id),
    }


@router.get(
    "/catalogs/{catalog_id}/videos/{video_id}/annotations",
    response_model=AnnotationListResponse,
    summary="List annotations for a video with pagination and filtering",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog or video not found"},
    },
)
def get_annotations(
    catalog_id: int,
    video_id: int,
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    text: str | None = None,
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    _video_guard(catalog.id, video_id, db)

    query = (
        db.query(Annotation)
        .options(joinedload(Annotation.author))
        .filter(Annotation.video_id == video_id)
    )
    if text:
        query = query.filter(Annotation.text.ilike(f"%{text}%"))

    total = query.count()
    annotations = query.order_by(Annotation.from_dur.asc(), Annotation.id.asc()).offset(offset).limit(limit).all()

    pagination_links = make_pagination_links(
        base_path=f"/catalogs/{catalog_id}/videos/{video_id}/annotations",
        limit=limit,
        offset=offset,
        total=total,
        extra_params={"text": text} if text else None,
    )

    return {
        "annotations": [
            _serialize_annotation(a, catalog_id, video_id) for a in annotations
        ],
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "links": {
            **pagination_links,
            "video": f"/catalogs/{catalog_id}/videos/{video_id}",
            "catalog": f"/catalogs/{catalog_id}",
        },
    }


@router.post(
    "/catalogs/{catalog_id}/videos/{video_id}/annotations",
    response_model=AnnotationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new annotation for a video",
    responses={
        201: {
            "description": "Annotation created successfully",
            "headers": {
                "Location": {
                    "description": "URI of the created annotation resource",
                    "schema": {"type": "string"},
                }
            },
        },
        401: {"description": "Could not validate credentials"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog or video not found"},
    },
)
def create_annotation(
    catalog_id: int,
    video_id: int,
    payload: AnnotationCreate,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    catalog = db.get(Catalog, catalog_id)
    if catalog is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Catalog with id {catalog_id} not found",
        )
    if not can_view_catalog(catalog, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have access to this private catalog",
        )
    _video_guard(catalog_id, video_id, db)

    embedding = embed_texts([payload.text], task_type="RETRIEVAL_DOCUMENT")[0]
    annotation_data = payload.model_dump()
    annotation = Annotation(
        video_id=video_id,
        user_id=current_user.id,
        embedding=embedding,
        **annotation_data,
    )
    db.add(annotation)
    db.commit()
    db.refresh(annotation)

    location = f"/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation.id}"
    response.headers["Location"] = location

    return _serialize_annotation(
        annotation, catalog_id, video_id, author_username=current_user.username
    )


@router.get(
    "/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}",
    response_model=AnnotationResponse,
    summary="Get an annotation by ID",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Annotation not found in scoped video"},
    },
)
def get_annotation(
    catalog_id: int,
    video_id: int,
    annotation_id: int,
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    _video_guard(catalog.id, video_id, db)

    annotation = (
        db.query(Annotation)
        .options(joinedload(Annotation.author))
        .filter(Annotation.id == annotation_id, Annotation.video_id == video_id)
        .first()
    )
    if annotation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Annotation with id {annotation_id} not found for video {video_id}",
        )

    return _serialize_annotation(annotation, catalog_id, video_id)


@router.put(
    "/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}",
    response_model=AnnotationResponse,
    summary="Replace an annotation by ID",
    responses={
        403: {"description": "Forbidden: You do not own this annotation"},
        404: {"description": "Annotation not found in scoped video"},
    },
)
def update_annotation(
    catalog_id: int,
    video_id: int,
    payload: AnnotationUpdate,
    annotation: Annotation = Depends(get_owned_annotation),
    db: Session = Depends(get_db),
):
    annotation.text = payload.text
    annotation.from_dur = payload.from_dur
    annotation.to_dur = payload.to_dur
    annotation.embedding = embed_texts([payload.text], task_type="RETRIEVAL_DOCUMENT")[0]

    db.commit()
    db.refresh(annotation)

    author_username = annotation.author.username if annotation.author is not None else None
    return _serialize_annotation(
        annotation, catalog_id, video_id, author_username=author_username
    )


@router.delete(
    "/catalogs/{catalog_id}/videos/{video_id}/annotations/{annotation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an annotation by ID",
    responses={
        403: {"description": "Forbidden: You do not own this annotation"},
        404: {"description": "Annotation not found in scoped video"},
    },
)
def delete_annotation(
    annotation: Annotation = Depends(get_owned_annotation),
    db: Session = Depends(get_db),
):
    db.delete(annotation)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
