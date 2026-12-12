from typing import Literal

from pydantic import BaseModel, Field


class CatalogSearchHit(BaseModel):
    source_type: Literal["transcript", "annotation"] = Field(..., examples=["transcript"])
    source_id: int = Field(..., examples=[12])
    video_id: int = Field(..., examples=[1])
    video_title: str = Field(
        ..., examples=["The determinant | Chapter 6, Essence of linear algebra"]
    )
    start_time: float = Field(..., examples=[159.0])
    end_time: float = Field(..., examples=[222.0])
    snippet: str = Field(
        ..., examples=["The determinant tells you how much a transformation scales area."]
    )
    score: float = Field(..., ge=0.0, le=1.0, examples=[0.8924])
    links: dict[str, str] = Field(
        default_factory=dict,
        examples=[
            {
                "video": "/catalogs/1/videos/1",
                "catalog": "/catalogs/1",
                "transcript": "/catalogs/1/videos/1/transcript",
            }
        ],
    )


class CatalogSearchResponse(BaseModel):
    catalog_id: int = Field(..., examples=[1])
    query: str = Field(..., examples=["area scaling factor"])
    search_mode: Literal["vector", "keyword_fallback"] = Field(..., examples=["vector"])
    results: list[CatalogSearchHit]
