import { normalizeAnalysis, requestJson } from "@/api/client";
import type {
  AnalysisOut,
  AnalysisSummary,
  ConversationDetail,
  ConversationSummary,
  MessageDraft,
  ModelStatus,
} from "@/types/workspace";

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

function fixAnalysis<T extends AnalysisOut | null>(a: T): T {
  if (a?.result) {
    a.result.final = normalizeAnalysis(a.result.final);
    a.result.turns = a.result.turns.map((t) => ({ ...t, analysis: normalizeAnalysis(t.analysis) }));
  }
  return a;
}

function fixConversation(c: ConversationDetail): ConversationDetail {
  fixAnalysis(c.latest_analysis);
  return c;
}

const enc = encodeURIComponent;

/** API workspace: phiên hội thoại lưu trong SQLite, mỗi thay đổi tạo revision mới. */
export const workspaceApi = {
  list: (q?: string) =>
    requestJson<ConversationSummary[]>(`/api/conversations${q ? `?q=${enc(q)}` : ""}`),
  create: (body: { title?: string; messages?: MessageDraft[] } = {}) =>
    requestJson<ConversationDetail>("/api/conversations", json("POST", body)).then(fixConversation),
  get: (id: string) => requestJson<ConversationDetail>(`/api/conversations/${enc(id)}`).then(fixConversation),
  rename: (id: string, title: string) =>
    requestJson<ConversationDetail>(`/api/conversations/${enc(id)}`, json("PATCH", { title })).then(
      fixConversation,
    ),
  remove: (id: string) => requestJson<void>(`/api/conversations/${enc(id)}`, json("DELETE")),
  exportUrl: (id: string) => `/api/conversations/${enc(id)}/export`,
  exportData: (id: string) => requestJson<unknown>(`/api/conversations/${enc(id)}/export`),

  addMessage: (id: string, msg: MessageDraft) =>
    requestJson<ConversationDetail>(`/api/conversations/${enc(id)}/messages`, json("POST", msg)).then(
      fixConversation,
    ),
  bulk: (id: string, messages: MessageDraft[], mode: "append" | "replace") =>
    requestJson<ConversationDetail>(
      `/api/conversations/${enc(id)}/messages/bulk`,
      json("POST", { messages, mode }),
    ).then(fixConversation),
  updateMessage: (id: string, mid: string, patch: Partial<MessageDraft>) =>
    requestJson<ConversationDetail>(
      `/api/conversations/${enc(id)}/messages/${enc(mid)}`,
      json("PATCH", patch),
    ).then(fixConversation),
  deleteMessage: (id: string, mid: string) =>
    requestJson<ConversationDetail>(
      `/api/conversations/${enc(id)}/messages/${enc(mid)}`,
      json("DELETE"),
    ).then(fixConversation),

  setSenderAccount: (id: string, value: string, availableAtTurn: number) =>
    requestJson<ConversationDetail>(
      `/api/conversations/${enc(id)}/facts`,
      json("POST", { kind: "sender_account", value, available_at_turn: availableAtTurn }),
    ).then(fixConversation),
  deleteFact: (id: string, fid: string) =>
    requestJson<ConversationDetail>(
      `/api/conversations/${enc(id)}/facts/${enc(fid)}`,
      json("DELETE"),
    ).then(fixConversation),

  requestAnalysis: (id: string, method: string) =>
    requestJson<AnalysisSummary>(`/api/conversations/${enc(id)}/analyses`, json("POST", { method })),
  getAnalysis: (aid: string) => requestJson<AnalysisOut>(`/api/analyses/${enc(aid)}`).then(fixAnalysis),

  modelStatus: () => requestJson<ModelStatus>("/api/model/status"),
  health: () => requestJson<{ status: string; model_loaded: boolean; default_method: string }>("/api/health"),
};
