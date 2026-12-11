export type RiskLabel = "Chưa đủ bằng chứng" | "Cần xác minh thêm" | "Rủi ro cao";

export type AccountComparison = "Trùng" | "Khác" | "Chưa rõ";

export type SpeakerRole = "Người liên hệ" | "Người nhận tiền";

export interface TurnMessage {
  turn_id: number;
  speaker: SpeakerRole;
  text: string;
}

export interface TransactionEvent {
  event_type: string;
  /** Lượt bắt đầu biết thông tin này; bỏ trống = từ lượt 1 */
  available_at_turn?: number | null;
  source?: string;
  sender_account?: string | null;
  sender_bank?: string | null;
  receiver_account?: string | null;
  amount?: number | null;
  currency?: string;
  timestamp?: string;
  reference_code?: string | null;
}

export interface EvidenceItem {
  turn_id: number;
  speaker: SpeakerRole;
  quote: string;
  signal?: string;
  severity?: "medium" | "high";
}

export interface LedgerInfo {
  sender_account: string | null;
  requested_return_account: string | null;
  bank_name: string | null;
  amount: string | null;
  transaction_ref: string | null;
  claimed_reason: string | null;
  urgency_or_threat: string | null;
  off_channel_link: string | null;
}

export interface RiskProbabilities {
  "Chưa đủ bằng chứng": number;
  "Cần xác minh thêm": number;
  "Rủi ro cao": number;
}

/** Một dòng sổ ghi nhận: thông tin, nguồn, lượt xuất hiện, trạng thái */
export interface LedgerEntry {
  field: string;
  label: string;
  value: string | null;
  source: string;
  source_label: string;
  turn: number | null;
  status: string;
}

export interface MissingItem {
  code: "sender_account" | "refund_account" | "contact_identity" | "other";
  text: string;
  question: string;
  can_provide: boolean;
}

export type DecisionSource = "learned_model" | "rules" | "legacy_gate";

export interface AnalyzeRequest {
  history: TurnMessage[];
  transaction_events: TransactionEvent[];
  method: string;
}

export interface AnalyzeResponse {
  label: RiskLabel;
  reason: string;
  evidence: EvidenceItem[];
  account_comparison: AccountComparison;
  missing_information: string[];
  ledger: LedgerInfo;
  /** Rỗng khi phương pháp luật (has_scores = false) */
  probabilities: Partial<RiskProbabilities>;
  /** Đánh giá riêng của bộ kiểm tra tín hiệu theo luật */
  evidence_label: RiskLabel;
  /** Mô hình AI và bộ kiểm tra tín hiệu cho mức khác nhau */
  models_disagree: boolean;
  decision_source: DecisionSource;
  has_scores: boolean;
  ledger_entries: LedgerEntry[];
  missing_items: MissingItem[];
  explanation_scope: string;
}

export interface TracePoint {
  turn_id: number;
  speaker: SpeakerRole;
  analysis: AnalyzeResponse;
}

export interface AnalyzeTraceResponse {
  method: string;
  turns: TracePoint[];
  /** Lượt đầu tiên phát "Rủi ro cao" (null nếu chưa có) */
  first_high_turn: number | null;
}

export interface AnalysisMethod {
  id: string;
  name: string;
  description: string;
  badge?: string;
}

export interface ScenarioSummary {
  id: string;
  title: string;
  category: string;
  description: string;
  total_turns: number;
  expected_final_label: RiskLabel;
  initial_sender_account: string;
}

export interface ScenarioDetail extends ScenarioSummary {
  transaction_events: TransactionEvent[];
  history: TurnMessage[];
}

export type AppPage = "home" | "workspace" | "replay" | "how-it-works" | "status";
