from datetime import datetime

from pydantic import BaseModel, Field

from schemas.common import PaginationMeta


class AdminVideoItem(BaseModel):
    id: int = Field(..., examples=[1])
    catalog_id: int = Field(..., examples=[1])
    catalog_name: str = Field(..., examples=["Linear Algebra"])
    owner_username: str | None = Field(default=None, examples=["adomas"])
    title: str = Field(
        ..., examples=["The determinant | Chapter 6, Essence of linear algebra"]
    )
    url: str = Field(..., examples=["https://www.youtube.com/watch?v=Ip3X9LOh2dk"])
    duration: float = Field(..., examples=[603.0])
    description: str | None = Field(default=None, examples=["Geometric intuition of determinants."])
    annotation_count: int = Field(default=0, examples=[4])
    created_at: datetime
    updated_at: datetime
    links: dict[str, str] = Field(
        default_factory=dict,
        examples=[{"self": "/catalogs/1/videos/1", "catalog": "/catalogs/1"}],
    )


class AdminVideoListResponse(BaseModel):
    videos: list[AdminVideoItem]
    pagination: PaginationMeta
    links: dict[str, str] = Field(default_factory=dict)


class AdminAnnotationItem(BaseModel):
    id: int = Field(..., examples=[1])
    video_id: int = Field(..., examples=[1])
    video_title: str = Field(
        ..., examples=["The determinant | Chapter 6, Essence of linear algebra"]
    )
    catalog_id: int = Field(..., examples=[1])
    catalog_name: str = Field(..., examples=["Linear Algebra"])
    user_id: int | None = Field(default=None, examples=[2])
    author_username: str | None = Field(default=None, examples=["martynas"])
    text: str = Field(..., examples=["Understanding determinants as scaling factors"])
    from_dur: float = Field(..., examples=[0.0])
    to_dur: float = Field(..., examples=[159.0])
    created_at: datetime
    updated_at: datetime
    links: dict[str, str] = Field(
        default_factory=dict,
        examples=[
            {
                "self": "/catalogs/1/videos/1/annotations/1",
                "video": "/catalogs/1/videos/1",
                "catalog": "/catalogs/1",
            }
        ],
    )


class AdminAnnotationListResponse(BaseModel):
    annotations: list[AdminAnnotationItem]
    pagination: PaginationMeta
    links: dict[str, str] = Field(default_factory=dict)
