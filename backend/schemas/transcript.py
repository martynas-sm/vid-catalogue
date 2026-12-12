from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TranscriptChunkInput(BaseModel):
    start_time: float = Field(
        default=0.0, ge=0.0, description="Chunk start in seconds", examples=[0.0]
    )
    end_time: float = Field(
        default=0.0, ge=0.0, description="Chunk end in seconds", examples=[42.5]
    )
    text: str = Field(
        ...,
        min_length=1,
        description="Transcript chunk text",
        examples=["Linear transformations scale areas by a constant factor."],
    )

    @model_validator(mode="after")
    def check_interval(self):
        if self.end_time < self.start_time:
            raise ValueError("end_time cannot be less than start_time")
        return self


class TranscriptUpdateRequest(BaseModel):
    raw_text: str | None = Field(
        default=None,
        description="Raw plain or timestamped transcript text (empty string clears transcript)",
        examples=["[00:00] Intro to determinants.\n[01:15] Area scaling in 2D."],
    )
    chunks: list[TranscriptChunkInput] | None = Field(
        default=None,
        description="Explicit list of transcript chunks",
    )

    @model_validator(mode="after")
    def check_payload_present(self):
        if self.raw_text is None and self.chunks is None:
            raise ValueError("Either raw_text or chunks must be provided")
        return self


class TranscriptChunkResponse(BaseModel):
    id: int = Field(..., examples=[1])
    video_id: int = Field(..., examples=[1])
    chunk_index: int = Field(..., examples=[0])
    start_time: float = Field(..., examples=[0.0])
    end_time: float = Field(..., examples=[42.5])
    text: str = Field(..., examples=["Intro to determinants and scaling factors."])
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TranscriptResponse(BaseModel):
    catalog_id: int = Field(..., examples=[1])
    video_id: int = Field(..., examples=[1])
    chunks: list[TranscriptChunkResponse]
    raw_text: str = Field(
        ..., examples=["[00:00] Intro to determinants and scaling factors."]
    )
    links: dict[str, str] = Field(
        default_factory=dict,
        examples=[
            {
                "self": "/catalogs/1/videos/1/transcript",
                "video": "/catalogs/1/videos/1",
                "catalog": "/catalogs/1",
            }
        ],
    )
