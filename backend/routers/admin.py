from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from auth.dependencies import require_role
from database import get_db
from models import Annotation, Catalog, User, Video
from schemas.admin import AdminAnnotationListResponse, AdminVideoListResponse
from schemas.common import make_pagination_links

router = APIRouter(dependencies=[Depends(require_role("admin"))])


@router.get(
    "/admin/videos",
    response_model=AdminVideoListResponse,
    summary="Admin list of all videos across catalogs without N+1 queries",
)
def list_admin_videos(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    ann_subq = (
        db.query(
            Annotation.video_id.label("video_id"),
            func.count(Annotation.id).label("ann_count"),
        )
        .group_by(Annotation.video_id)
        .subquery()
    )

    query = (
        db.query(
            Video,
            Catalog.name.label("catalog_name"),
            User.username.label("owner_username"),
            func.coalesce(ann_subq.c.ann_count, 0).label("annotation_count"),
        )
        .join(Catalog, Video.catalog_id == Catalog.id)
        .outerjoin(User, Catalog.user_id == User.id)
        .outerjoin(ann_subq, ann_subq.c.video_id == Video.id)
    )

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            Video.title.ilike(pattern)
            | Catalog.name.ilike(pattern)
            | User.username.ilike(pattern)
        )

    total = query.count()
    rows = query.order_by(Video.id.desc()).offset(offset).limit(limit).all()

    pagination_links = make_pagination_links(
        base_path="/admin/videos",
        limit=limit,
        offset=offset,
        total=total,
        extra_params={"q": q} if q else None,
    )

    return {
        "videos": [
            {
                **video.to_dict(),
                "catalog_name": catalog_name,
                "owner_username": owner_username,
                "annotation_count": int(annotation_count),
                "links": {
                    "self": f"/catalogs/{video.catalog_id}/videos/{video.id}",
                    "catalog": f"/catalogs/{video.catalog_id}",
                    "annotations": f"/catalogs/{video.catalog_id}/videos/{video.id}/annotations",
                },
            }
            for video, catalog_name, owner_username, annotation_count in rows
        ],
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "links": pagination_links,
    }


@router.get(
    "/admin/annotations",
    response_model=AdminAnnotationListResponse,
    summary="Admin list of all annotations across catalogs without N+1 queries",
)
def list_admin_annotations(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    query = (
        db.query(
            Annotation,
            Video.title.label("video_title"),
            Catalog.id.label("catalog_id"),
            Catalog.name.label("catalog_name"),
            User.username.label("author_username"),
        )
        .join(Video, Annotation.video_id == Video.id)
        .join(Catalog, Video.catalog_id == Catalog.id)
        .outerjoin(User, Annotation.user_id == User.id)
    )

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            Annotation.text.ilike(pattern)
            | Video.title.ilike(pattern)
            | Catalog.name.ilike(pattern)
            | User.username.ilike(pattern)
        )

    total = query.count()
    rows = query.order_by(Annotation.id.desc()).offset(offset).limit(limit).all()

    pagination_links = make_pagination_links(
        base_path="/admin/annotations",
        limit=limit,
        offset=offset,
        total=total,
        extra_params={"q": q} if q else None,
    )

    return {
        "annotations": [
            {
                **ann.to_dict(),
                "video_title": video_title,
                "catalog_id": catalog_id,
                "catalog_name": catalog_name,
                "author_username": author_username,
                "links": {
                    "self": f"/catalogs/{catalog_id}/videos/{ann.video_id}/annotations/{ann.id}",
                    "video": f"/catalogs/{catalog_id}/videos/{ann.video_id}",
                    "catalog": f"/catalogs/{catalog_id}",
                },
            }
            for ann, video_title, catalog_id, catalog_name, author_username in rows
        ],
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "links": pagination_links,
    }
