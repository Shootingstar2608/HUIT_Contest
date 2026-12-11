import type {
  AnalysisMethod,
  AnalyzeRequest,
  AnalyzeResponse,
  AnalyzeTraceResponse,
  ScenarioDetail,
  ScenarioSummary,
  TracePoint,
} from "@/types/turnguard";
import { MOCK_METHODS } from "@/api/mock/methods";
import { MOCK_SCENARIOS, MOCK_SCENARIO_SUMMARIES } from "@/api/mock/scenarios";
import { mockAnalyzeConversation, mockAnalyzeTrace } from "@/api/mock/analyzer";

// Mặc định gọi API thật (cùng origin: backend phục vụ luôn giao diện, hoặc Vite proxy /api khi dev).
// VITE_USE_MOCK=true  -> chạy bằng dữ liệu giả trong src/api/mock (không cần backend).
// VITE_API_URL=https://... -> trỏ sang backend/API khác (nhớ cấu hình CORS_ALLOW_ORIGINS ở backend).
const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";
const API_BASE_URL = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

/** Lỗi API có mã cụ thể (backend trả {detail: {code, message, field}}) */
export class ApiRequestError extends Error {
  status: number;
  code: string;
  field: string | null;
  constructor(status: number, code: string, message: string, field: string | null = null) {
    super(message);
    this.status = status;
    this.code = code;
    this.field = field;
  }
}

export async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiRequestError(
      0,
      "network_error",
      "Không kết nối được máy chủ. Kiểm tra backend đang chạy rồi thử lại.",
    );
  }
  if (response.status === 204) return undefined as T;
  const text = await response.text().catch(() => "");
  if (!response.ok) {
    let code = `http_${response.status}`;
    let message = text || response.statusText;
    let field: string | null = null;
    try {
      const detail = JSON.parse(text)?.detail;
      if (typeof detail === "string") message = detail;
      else if (detail && typeof detail === "object") {
        code = detail.code ?? code;
        message = detail.message ?? message;
        field = detail.field ?? null;
      }
    } catch {
      /* giữ nguyên văn bản */
    }
    if (response.status >= 500 && code.startsWith("http_")) {
      message = `Máy chủ gặp lỗi (${response.status}). Thử lại sau ít giây.`;
    }
    throw new ApiRequestError(response.status, code, message, field);
  }
  return (text ? JSON.parse(text) : undefined) as T;
}

export const IS_MOCK = USE_MOCK;

/** Bổ sung trường còn thiếu (dữ liệu mock cũ hoặc API khác) để giao diện luôn có đủ dữ liệu. */
export function normalizeAnalysis(a: Partial<AnalyzeResponse> & Pick<AnalyzeResponse, "label">): AnalyzeResponse {
  const probabilities = a.probabilities ?? {};
  return {
    reason: "",
    evidence: [],
    account_comparison: "Chưa rõ",
    missing_information: [],
    ledger: {
      sender_account: null,
      requested_return_account: null,
      bank_name: null,
      amount: null,
      transaction_ref: null,
      claimed_reason: null,
      urgency_or_threat: null,
      off_channel_link: null,
    },
    evidence_label: a.label,
    models_disagree: false,
    decision_source: "rules",
    has_scores: Object.keys(probabilities).length > 0,
    ledger_entries: [],
    missing_items: (a.missing_information ?? []).map((text) => ({
      code: "other" as const,
      text,
      question: text,
      can_provide: false,
    })),
    explanation_scope: "",
    ...a,
    probabilities,
  } as AnalyzeResponse;
}

type LooseAnalysis = Partial<AnalyzeResponse> & Pick<AnalyzeResponse, "label">;

function normalizeTrace(t: {
  method?: string;
  turns: Array<Omit<TracePoint, "analysis"> & { analysis: LooseAnalysis }>;
  first_high_turn?: number | null;
}): AnalyzeTraceResponse {
  const turns = t.turns.map((p) => ({ ...p, analysis: normalizeAnalysis(p.analysis) }));
  return {
    method: t.method ?? "",
    turns,
    first_high_turn:
      t.first_high_turn ?? turns.find((p) => p.analysis.label === "Rủi ro cao")?.turn_id ?? null,
  };
}

export const turnGuardApi = {
  async getMethods(): Promise<AnalysisMethod[]> {
    if (USE_MOCK) {
      return MOCK_METHODS;
    }
    return requestJson<AnalysisMethod[]>("/api/methods");
  },

  async getScenarios(): Promise<ScenarioSummary[]> {
    if (USE_MOCK) {
      return MOCK_SCENARIO_SUMMARIES;
    }
    return requestJson<ScenarioSummary[]>("/api/scenarios");
  },

  async getScenarioById(id: string): Promise<ScenarioDetail> {
    if (USE_MOCK) {
      const found = MOCK_SCENARIOS.find((s) => s.id === id);
      if (!found) {
        throw new Error(`Không tìm thấy tình huống "${id}"`);
      }
      return found;
    }
    return requestJson<ScenarioDetail>(`/api/scenarios/${encodeURIComponent(id)}`);
  },

  async analyze(payload: AnalyzeRequest): Promise<AnalyzeResponse> {
    if (USE_MOCK) {
      return normalizeAnalysis(mockAnalyzeConversation(payload));
    }
    return normalizeAnalysis(
      await requestJson<AnalyzeResponse>("/api/analyze", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    );
  },

  async analyzeTrace(payload: AnalyzeRequest): Promise<AnalyzeTraceResponse> {
    if (USE_MOCK) {
      return normalizeTrace(mockAnalyzeTrace(payload));
    }
    return normalizeTrace(
      await requestJson<AnalyzeTraceResponse>("/api/analyze/trace", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    );
  },
};
