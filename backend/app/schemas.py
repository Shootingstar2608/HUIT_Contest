from typing import Literal, Optional
from pydantic import BaseModel, Field

RiskLabel = Literal[
    "Chưa đủ bằng chứng",
    "Cần xác minh thêm",
    "Rủi ro cao",
]

AccountComparison = Literal["Trùng", "Khác", "Chưa rõ"]
SpeakerRole = Literal["Người liên hệ", "Người nhận tiền"]

MAX_MESSAGE_LENGTH = 500
MAX_HISTORY_TURNS = 100


class TurnMessage(BaseModel):
    turn_id: int = Field(..., ge=1)
    speaker: SpeakerRole
    text: str = Field(..., min_length=1, max_length=MAX_MESSAGE_LENGTH)


class TransactionEvent(BaseModel):
    event_type: str = Field(default="incoming_transfer", max_length=64)
    # Lượt mà thông tin này bắt đầu "được biết" (turnguard không dùng thông tin tương lai).
    # Bỏ trống = có từ lượt 1.
    available_at_turn: Optional[int] = Field(default=None, ge=1)
    source: str = Field(default="user_input", max_length=32)
    sender_account: Optional[str] = Field(default=None, max_length=64)
    sender_bank: Optional[str] = Field(default=None, max_length=64)
    receiver_account: Optional[str] = Field(default=None, max_length=64)
    amount: Optional[float] = None
    currency: Optional[str] = Field(default="VND", max_length=16)
    timestamp: Optional[str] = Field(default=None, max_length=64)
    reference_code: Optional[str] = Field(default=None, max_length=64)


class EvidenceItem(BaseModel):
    turn_id: int
    speaker: SpeakerRole
    quote: str
    signal: Optional[str] = None
    severity: Optional[Literal["medium", "high"]] = None


class LedgerInfo(BaseModel):
    sender_account: Optional[str] = None
    requested_return_account: Optional[str] = None
    bank_name: Optional[str] = None
    amount: Optional[str] = None
    transaction_ref: Optional[str] = None
    claimed_reason: Optional[str] = None
    urgency_or_threat: Optional[str] = None
    off_channel_link: Optional[str] = None


class LedgerEntry(BaseModel):
    """Một dòng trong sổ ghi nhận: thông tin + nguồn + lượt xuất hiện + trạng thái."""
    field: str
    label: str
    value: Optional[str] = None
    source: str
    source_label: str
    turn: Optional[int] = None
    status: str


DecisionSource = Literal["learned_model", "rules", "legacy_gate"]


class MissingItem(BaseModel):
    """Một thông tin còn thiếu, kèm câu hỏi làm rõ theo mẫu cố định (không dùng LLM)."""
    code: Literal["sender_account", "refund_account", "contact_identity", "other"]
    text: str  # nguyên văn từ bộ kiểm tra của turnguard
    question: str
    can_provide: bool  # người dùng bổ sung được qua biểu mẫu


class AnalyzeRequest(BaseModel):
    history: list[TurnMessage] = Field(..., max_length=MAX_HISTORY_TURNS)
    transaction_events: list[TransactionEvent] = Field(default_factory=list)
    method: str = Field(default="turnguard", max_length=64)


class AnalyzeResponse(BaseModel):
    label: RiskLabel
    reason: str
    evidence: list[EvidenceItem]
    account_comparison: AccountComparison
    missing_information: list[str]
    ledger: LedgerInfo
    probabilities: dict[str, float]
    # --- bổ sung (không phá hợp đồng cũ) ---
    evidence_label: RiskLabel  # đánh giá riêng của bộ kiểm tra tín hiệu theo luật
    models_disagree: bool  # mô hình AI và bộ kiểm tra tín hiệu cho mức khác nhau
    decision_source: DecisionSource
    has_scores: bool  # False với phương pháp luật (keyword/evidence): probabilities rỗng
    ledger_entries: list[LedgerEntry] = Field(default_factory=list)
    missing_items: list[MissingItem] = Field(default_factory=list)
    explanation_scope: str = ""


class TracePoint(BaseModel):
    turn_id: int
    speaker: SpeakerRole
    analysis: AnalyzeResponse


class AnalyzeTraceResponse(BaseModel):
    method: str
    turns: list[TracePoint]
    first_high_turn: Optional[int] = None  # lượt đầu tiên phát "Rủi ro cao"


class AnalysisMethod(BaseModel):
    id: str
    name: str
    description: str
    badge: Optional[str] = None


class ScenarioSummary(BaseModel):
    id: str
    title: str
    category: str
    description: str
    total_turns: int
    expected_final_label: RiskLabel
    initial_sender_account: str


class ScenarioDetail(ScenarioSummary):
    transaction_events: list[TransactionEvent]
    history: list[TurnMessage]
