from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from auth.dependencies import (
    get_optional_current_user,
    get_owned_catalog,
    require_role,
    require_visible_catalog,
)
from database import get_db
from models import Annotation, Catalog, User, Video
from schemas.catalog import (
    CatalogCreate,
    CatalogDashboardResponse,
    CatalogListResponse,
    CatalogResponse,
    CatalogUpdate,
)
from schemas.common import make_pagination_links

router = APIRouter()


def make_catalog_links(catalog_id: int) -> dict[str, str]:
    return {
        "self": f"/catalogs/{catalog_id}",
        "videos": f"/catalogs/{catalog_id}/videos",
        "dashboard": f"/catalogs/{catalog_id}/dashboard",
    }


def _serialize_catalogs(db: Session, catalogs: list[Catalog]) -> list[dict]:
    if not catalogs:
        return []

    catalog_ids = [c.id for c in catalogs]
    owner_ids = {c.user_id for c in catalogs if c.user_id is not None}

    owner_map: dict[int, str] = {}
    if owner_ids:
        owner_map = dict(
            db.query(User.id, User.username).filter(User.id.in_(owner_ids)).all()
        )

    video_count_map = dict(
        db.query(Video.catalog_id, func.count(Video.id))
        .filter(Video.catalog_id.in_(catalog_ids))
        .group_by(Video.catalog_id)
        .all()
    )

    annotation_count_map = dict(
        db.query(Video.catalog_id, func.count(Annotation.id))
        .join(Annotation, Annotation.video_id == Video.id)
        .filter(Video.catalog_id.in_(catalog_ids))
        .group_by(Video.catalog_id)
        .all()
    )

    return [
        {
            **c.to_dict(),
            "owner_username": owner_map.get(c.user_id) if c.user_id is not None else None,
            "video_count": int(video_count_map.get(c.id, 0)),
            "annotation_count": int(annotation_count_map.get(c.id, 0)),
            "links": make_catalog_links(c.id),
        }
        for c in catalogs
    ]


@router.get(
    "/catalogs",
    response_model=CatalogListResponse,
    summary="List catalogs with pagination, visibility, and filtering",
)
def get_catalogs(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    name: str | None = None,
    mine: bool = False,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    if mine and current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    query = db.query(Catalog)

    if mine:
        query = query.filter(Catalog.user_id == current_user.id)
    elif current_user is None:
        query = query.filter(Catalog.is_public.is_(True))
    elif current_user.role != "admin":
        query = query.filter(
            (Catalog.is_public.is_(True)) | (Catalog.user_id == current_user.id)
        )

    if name:
        query = query.filter(Catalog.name.ilike(f"%{name}%"))

    total = query.count()
    catalogs = query.order_by(Catalog.id.asc()).offset(offset).limit(limit).all()

    extra_params: dict[str, str | None] = {}
    if name:
        extra_params["name"] = name
    if mine:
        extra_params["mine"] = "true"

    links = make_pagination_links(
        base_path="/catalogs",
        limit=limit,
        offset=offset,
        total=total,
        extra_params=extra_params or None,
    )

    return {
        "catalogs": _serialize_catalogs(db, catalogs),
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "links": links,
    }


@router.post(
    "/catalogs",
    response_model=CatalogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new catalog",
    responses={
        201: {
            "description": "Catalog created successfully",
            "headers": {
                "Location": {
                    "description": "URI of the created catalog resource",
                    "schema": {"type": "string"},
                }
            },
        },
        403: {"description": "Forbidden: Insufficient role permissions"},
    },
)
def create_catalog(
    payload: CatalogCreate,
    response: Response,
    current_user: User = Depends(require_role("admin", "creator")),
    db: Session = Depends(get_db),
):
    catalog_data = payload.model_dump()
    catalog_data["user_id"] = current_user.id
    catalog = Catalog(**catalog_data)
    db.add(catalog)
    db.commit()
    db.refresh(catalog)

    location = f"/catalogs/{catalog.id}"
    response.headers["Location"] = location

    return _serialize_catalogs(db, [catalog])[0]


@router.get(
    "/catalogs/{catalog_id}",
    response_model=CatalogResponse,
    summary="Get a catalog by ID",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog not found"},
    },
)
def get_catalog(
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    return _serialize_catalogs(db, [catalog])[0]


@router.put(
    "/catalogs/{catalog_id}",
    response_model=CatalogResponse,
    summary="Replace a catalog by ID",
    responses={
        403: {"description": "Forbidden: You do not own this catalog"},
        404: {"description": "Catalog not found"},
    },
)
def update_catalog(
    payload: CatalogUpdate,
    catalog: Catalog = Depends(get_owned_catalog),
    db: Session = Depends(get_db),
):
    catalog.name = payload.name
    catalog.description = payload.description
    catalog.is_public = payload.is_public

    db.commit()
    db.refresh(catalog)

    return _serialize_catalogs(db, [catalog])[0]


@router.delete(
    "/catalogs/{catalog_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a catalog by ID",
    responses={
        403: {"description": "Forbidden: You do not own this catalog"},
        404: {"description": "Catalog not found"},
    },
)
def delete_catalog(
    catalog: Catalog = Depends(get_owned_catalog),
    db: Session = Depends(get_db),
):
    db.delete(catalog)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/catalogs/{catalog_id}/dashboard",
    response_model=CatalogDashboardResponse,
    summary="Get composite catalog dashboard",
    responses={
        401: {"description": "Authentication required for private catalog"},
        403: {"description": "Forbidden: You do not have access to this private catalog"},
        404: {"description": "Catalog not found"},
    },
)
def get_catalog_dashboard(
    catalog: Catalog = Depends(require_visible_catalog),
    db: Session = Depends(get_db),
):
    catalog_id = catalog.id
    videos = (
        db.query(Video)
        .filter(Video.catalog_id == catalog_id)
        .order_by(Video.created_at.desc())
        .all()
    )
    video_ids = [v.id for v in videos]

    annotation_counts: dict[int, int] = {}
    if video_ids:
        annotation_counts = {
            vid: int(cnt)
            for vid, cnt in db.query(Annotation.video_id, func.count(Annotation.id))
            .filter(Annotation.video_id.in_(video_ids))
            .group_by(Annotation.video_id)
            .all()
        }

    total_annotations = sum(annotation_counts.values())

    recent_videos = [
        {
            "id": v.id,
            "title": v.title,
            "duration": v.duration,
            "annotation_count": annotation_counts.get(v.id, 0),
            "links": {"self": f"/catalogs/{catalog_id}/videos/{v.id}"},
        }
        for v in videos[:5]
    ]

    return {
        "catalog": _serialize_catalogs(db, [catalog])[0],
        "stats": {
            "total_videos": len(videos),
            "total_annotations": total_annotations,
        },
        "recent_videos": recent_videos,
        "links": {
            "self": f"/catalogs/{catalog_id}/dashboard",
            "catalog": f"/catalogs/{catalog_id}",
        },
    }
