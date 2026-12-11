"""Hợp đồng dữ liệu cho workspace (phiên hội thoại lưu trữ, revision, tác vụ phân tích)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app import config
from app.schemas import AnalyzeResponse, SpeakerRole, TracePoint

AnalysisStatus = Literal["queued", "running", "succeeded", "failed", "superseded"]


class MessageIn(BaseModel):
    speaker: SpeakerRole
    text: str = Field(..., min_length=1, max_length=config.MAX_MESSAGE_LENGTH)

    @field_validator("text")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("không được để trống")
        return v


class MessagePatch(BaseModel):
    speaker: Optional[SpeakerRole] = None
    text: Optional[str] = Field(default=None, min_length=1, max_length=config.MAX_MESSAGE_LENGTH)


class MessageOut(BaseModel):
    id: str
    turn_id: int
    speaker: SpeakerRole
    text: str


class FactIn(BaseModel):
    kind: Literal["sender_account"] = "sender_account"
    value: str = Field(..., min_length=1, max_length=40)
    available_at_turn: int = Field(default=1, ge=1, le=config.MAX_MESSAGES_PER_CONVERSATION)


class FactOut(BaseModel):
    id: str
    kind: str
    label: str
    value: str
    source: str
    source_label: str
    available_at_turn: int
    created_at: str


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=config.MAX_TITLE_LENGTH)
    messages: list[MessageIn] = Field(default_factory=list, max_length=config.MAX_MESSAGES_PER_CONVERSATION)
    facts: list[FactIn] = Field(default_factory=list, max_length=10)


class ConversationPatch(BaseModel):
    title: str = Field(..., min_length=1, max_length=config.MAX_TITLE_LENGTH)


class BulkMessages(BaseModel):
    messages: list[MessageIn] = Field(..., min_length=1, max_length=config.MAX_MESSAGES_PER_CONVERSATION)
    mode: Literal["append", "replace"] = "replace"


class AnalysisRequestIn(BaseModel):
    method: str = Field(default="turnguard", max_length=64)


class AnalysisResult(BaseModel):
    final: AnalyzeResponse
    turns: list[TracePoint]
    first_high_turn: Optional[int] = None


class AnalysisSummary(BaseModel):
    id: str
    conversation_id: str
    revision: int
    method: str
    method_name: str
    model_version: str
    status: AnalysisStatus
    is_stale: bool  # thuộc revision cũ hơn revision hiện tại của hội thoại
    label: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class AnalysisOut(AnalysisSummary):
    result: Optional[AnalysisResult] = None


class ConversationSummary(BaseModel):
    id: str
    title: str
    revision: int
    message_count: int
    created_at: str
    updated_at: str
    latest_label: Optional[str] = None
    latest_is_stale: bool = False


class ConversationDetail(ConversationSummary):
    messages: list[MessageOut]
    facts: list[FactOut]
    latest_analysis: Optional[AnalysisOut] = None  # kết quả gần nhất có dữ liệu (succeeded/superseded)
    active_analysis: Optional[AnalysisSummary] = None  # tác vụ đang chờ/chạy
    last_attempt: Optional[AnalysisSummary] = None  # lần yêu cầu gần nhất (kể cả lỗi)
