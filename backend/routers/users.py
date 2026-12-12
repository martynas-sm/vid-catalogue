from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from auth.dependencies import require_role
from database import get_db
from models import User
from schemas.common import make_pagination_links
from schemas.user import (
    UserListResponse,
    UserResponse,
    UserUpdate,
)

router = APIRouter(dependencies=[Depends(require_role("admin"))])


def make_user_links(user_id: int) -> dict[str, str]:
    return {"self": f"/users/{user_id}"}


@router.get(
    "/users",
    response_model=UserListResponse,
    summary="List users with pagination and filtering",
)
def get_users(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    username: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if username:
        query = query.filter(User.username.ilike(f"%{username}%"))
    total = query.count()
    users = query.offset(offset).limit(limit).all()

    pagination_links = make_pagination_links(
        base_path="/users",
        limit=limit,
        offset=offset,
        total=total,
        extra_params={"username": username} if username else None,
    )

    return {
        "users": [
            {
                **u.to_dict(),
                "links": make_user_links(u.id),
            }
            for u in users
        ],
        "pagination": {"limit": limit, "offset": offset, "total": total},
        "links": pagination_links,
    }


@router.get(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID",
    responses={404: {"description": "User not found"}},
)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    return {
        **user.to_dict(),
        "links": make_user_links(user.id),
    }


@router.put(
    "/users/{user_id}",
    response_model=UserResponse,
    summary="Replace a user by ID",
    responses={
        404: {"description": "User not found"},
        409: {"description": "Username or email is already taken by another user"},
    },
)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    # Check for duplicate on another user
    conflict = (
        db.query(User)
        .filter(
            (User.id != user_id)
            & ((User.username == payload.username) | (User.email == payload.email))
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already taken by another user",
        )

    user.username = payload.username
    user.email = payload.email
    user.role = payload.role

    db.commit()
    db.refresh(user)

    return {
        **user.to_dict(),
        "links": make_user_links(user.id),
    }


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user by ID",
    responses={404: {"description": "User not found"}},
)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
