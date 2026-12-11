import type { AnalyzeResponse, RiskLabel, SpeakerRole, TracePoint } from "@/types/turnguard";

export type AnalysisStatus = "queued" | "running" | "succeeded" | "failed" | "superseded";

export interface WsMessage {
  id: string;
  turn_id: number;
  speaker: SpeakerRole;
  text: string;
}

export interface WsFact {
  id: string;
  kind: "sender_account";
  label: string;
  value: string;
  source: string;
  source_label: string;
  available_at_turn: number;
  created_at: string;
}

export interface AnalysisSummary {
  id: string;
  conversation_id: string;
  revision: number;
  method: string;
  method_name: string;
  model_version: string;
  status: AnalysisStatus;
  is_stale: boolean;
  label: RiskLabel | null;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface AnalysisResult {
  final: AnalyzeResponse;
  turns: TracePoint[];
  first_high_turn: number | null;
}

export interface AnalysisOut extends AnalysisSummary {
  result: AnalysisResult | null;
}

export interface ConversationSummary {
  id: string;
  title: string;
  revision: number;
  message_count: number;
  created_at: string;
  updated_at: string;
  latest_label: RiskLabel | null;
  latest_is_stale: boolean;
}

export interface ConversationDetail extends ConversationSummary {
  messages: WsMessage[];
  facts: WsFact[];
  latest_analysis: AnalysisOut | null;
  active_analysis: AnalysisSummary | null;
  last_attempt: AnalysisSummary | null;
}

export interface MessageDraft {
  speaker: SpeakerRole;
  text: string;
}

export interface ModelStatus {
  model_loaded: boolean;
  model_file: string;
  model_fingerprint: string | null;
  model_updated_at: string | null;
  load_seconds: number | null;
  load_error: string | null;
  encoder_present: boolean;
  encoder_ready: boolean;
  encoder_error: string | null;
  encoder: string | null;
  available_methods: string[];
  default_method: string;
  queue: { pending: number; running: string | null; max: number };
  storage: {
    engine: string;
    path: string;
    schema_version: number;
    conversations: number;
    messages: number;
    facts: number;
    analyses: number;
  };
  python: string;
}
