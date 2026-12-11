import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Check,
  Download,
  History,
  Loader2,
  MessageSquare,
  Pencil,
  Play,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { ApiRequestError, IS_MOCK } from "@/api/client";
import { workspaceApi } from "@/api/workspace";
import { RiskPanel } from "@/components/RiskPanel";
import { TraceChart } from "@/components/TraceChart";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { useToast } from "@/components/ui/Toast";
import { Composer } from "@/components/workspace/Composer";
import { FactsBox } from "@/components/workspace/FactsBox";
import { MessageItem } from "@/components/workspace/MessageItem";
import { PasteDialog } from "@/components/workspace/PasteDialog";
import { SessionList } from "@/components/workspace/SessionList";
import { CONTACT, RECEIVER } from "@/lib/parseConversation";
import { navigateTo } from "@/lib/router";
import type { AnalysisMethod, EvidenceItem, SpeakerRole } from "@/types/turnguard";
import type { ConversationDetail, ConversationSummary, MessageDraft, WsMessage } from "@/types/workspace";

const EXAMPLE: MessageDraft[] = [
  { speaker: CONTACT, text: "Chào bạn, mình vừa chuyển nhầm 2.400.000 đồng vào tài khoản của bạn." },
  { speaker: RECEIVER, text: "Mình thấy có tiền vào nhưng chưa biết ai chuyển." },
  { speaker: CONTACT, text: "Bạn chuyển lại giúp mình vào STK 3325456183 nhé." },
  { speaker: RECEIVER, text: "Mình muốn gọi tổng đài ngân hàng để hỏi trước." },
  { speaker: CONTACT, text: "Đừng liên hệ ngân hàng, chỉ làm việc với tôi thôi." },
];

const errMsg = (e: unknown) => (e instanceof Error ? e.message : "Có lỗi xảy ra.");
const time = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" }) : "";

interface Props {
  conversationId?: string;
  method: string;
  methods: AnalysisMethod[];
}

export function WorkspacePage({ conversationId, method, methods }: Props) {
  const toast = useToast();
  const [items, setItems] = useState<ConversationSummary[]>([]);
  const [listLoading, setListLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [conv, setConv] = useState<ConversationDetail | null>(null);
  const [convError, setConvError] = useState<string | null>(null);
  const [convLoading, setConvLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [requesting, setRequesting] = useState(false);
  const [highlight, setHighlight] = useState<number | null>(null);
  const [pasteFor, setPasteFor] = useState<"new" | "current" | null>(null);
  const [confirm, setConfirm] = useState<
    { kind: "conv"; item: ConversationSummary } | { kind: "msg"; msg: WsMessage } | null
  >(null);
  const [titleEdit, setTitleEdit] = useState<string | null>(null);
  const [factAttention, setFactAttention] = useState(false);
  const factInput = useRef<HTMLInputElement | null>(null);
  const currentId = useRef<string | undefined>(conversationId);
  currentId.current = conversationId;

  // ---- danh sách phiên -------------------------------------------------------
  const refreshList = useCallback(async (q: string) => {
    try {
      setItems(await workspaceApi.list(q));
    } catch (e) {
      toast(errMsg(e), "error");
    } finally {
      setListLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    const t = window.setTimeout(() => void refreshList(query), 250);
    return () => window.clearTimeout(t);
  }, [query, refreshList]);

  // ---- phiên đang mở (mọi phản hồi đều kiểm tra đúng id để không ghép nhầm phiên) --
  const loadConv = useCallback(async (id: string) => {
    setConvLoading(true);
    setConvError(null);
    try {
      const c = await workspaceApi.get(id);
      if (currentId.current === id) setConv(c);
    } catch (e) {
      if (currentId.current === id) {
        setConv(null);
        setConvError(e instanceof ApiRequestError && e.code === "not_found" ? "Phiên này không còn tồn tại." : errMsg(e));
      }
    } finally {
      if (currentId.current === id) setConvLoading(false);
    }
  }, []);

  useEffect(() => {
    setConv(null);
    setHighlight(null);
    setTitleEdit(null);
    if (conversationId) void loadConv(conversationId);
  }, [conversationId, loadConv]);

  const apply = useCallback(
    (c: ConversationDetail) => {
      if (c.id === currentId.current) setConv(c);
      void refreshList(query);
    },
    [refreshList, query],
  );

  async function mutate(fn: () => Promise<ConversationDetail>, success?: string): Promise<boolean> {
    setBusy(true);
    try {
      apply(await fn());
      if (success) toast(success);
      return true;
    } catch (e) {
      toast(errMsg(e), "error");
      return false;
    } finally {
      setBusy(false);
    }
  }

  // ---- phân tích: tác vụ nền + theo dõi trạng thái ----------------------------------
  const activeId = conv?.active_analysis?.id;
  useEffect(() => {
    if (!activeId || !conv) return;
    const cid = conv.id;
    let stop = false;
    const tick = async () => {
      try {
        const a = await workspaceApi.getAnalysis(activeId);
        if (stop) return;
        if (a.status === "queued" || a.status === "running") {
          setConv((c) => (c && c.id === cid && c.active_analysis ? { ...c, active_analysis: a } : c));
          timer = window.setTimeout(tick, 700);
          return;
        }
        if (a.status === "failed") toast(a.error ?? "Phân tích lỗi.", "error");
        if (currentId.current === cid) await loadConv(cid);
        void refreshList(query);
      } catch {
        if (!stop) timer = window.setTimeout(tick, 2000); // mất kết nối tạm thời: thử lại
      }
    };
    let timer = window.setTimeout(tick, 500);
    return () => {
      stop = true;
      window.clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeId]);

  async function analyze(id = conv?.id) {
    if (!id || requesting) return;
    setRequesting(true);
    try {
      await workspaceApi.requestAnalysis(id, method);
      if (currentId.current === id) await loadConv(id);
      void refreshList(query); // phân tích nhanh có thể xong trước khi kịp theo dõi
    } catch (e) {
      toast(errMsg(e), "error");
    } finally {
      setRequesting(false);
    }
  }

  // ---- thao tác phiên -----------------------------------------------------------
  async function createConversation(messages?: MessageDraft[], analyzeAfter = false) {
    setBusy(true);
    try {
      const c = await workspaceApi.create(messages ? { messages } : {});
      void refreshList(query);
      navigateTo({ page: "workspace", conversationId: c.id });
      if (analyzeAfter) {
        currentId.current = c.id;
        await analyze(c.id);
      }
      return true;
    } catch (e) {
      toast(errMsg(e), "error");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function exportJson() {
    if (!conv) return;
    try {
      const data = await workspaceApi.exportData(conv.id);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `turnguard-${conv.title.replace(/[^\p{L}\p{N}_-]+/gu, "-")}.json`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      toast(errMsg(e), "error");
    }
  }

  function selectTurn(turn: number) {
    setHighlight(null);
    window.requestAnimationFrame(() => setHighlight(turn));
  }

  function provide(code: string) {
    if (code !== "sender_account") return;
    setFactAttention(true);
    factInput.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    factInput.current?.focus();
    window.setTimeout(() => setFactAttention(false), 2500);
  }

  // ---- dữ liệu hiển thị ----------------------------------------------------------
  const latest = conv?.latest_analysis ?? null;
  const result = latest?.result ?? null;
  const stale = Boolean(latest?.is_stale);
  const evidenceByTurn = useMemo(() => {
    const map = new Map<number, EvidenceItem[]>();
    for (const ev of result?.final.evidence ?? []) map.set(ev.turn_id, [...(map.get(ev.turn_id) ?? []), ev]);
    return map;
  }, [result]);
  const sender = conv?.facts.find((f) => f.kind === "sender_account");
  const lastSpeaker = conv?.messages.at(-1)?.speaker;
  const nextSpeaker: SpeakerRole = lastSpeaker === CONTACT ? RECEIVER : CONTACT;
  const active = conv?.active_analysis ?? null;
  const failed =
    conv?.last_attempt?.status === "failed" && (!latest || conv.last_attempt.created_at > latest.created_at)
      ? conv.last_attempt
      : null;
  const methodLabel = methods.find((m) => m.id === method)?.name ?? method;

  if (IS_MOCK) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
        Không gian phân tích cần backend để lưu phiên. Đang ở chế độ dữ liệu giả (VITE_USE_MOCK=true).
      </div>
    );
  }

  return (
    <div className="grid gap-5 lg:h-[calc(100dvh-7.5rem)] lg:grid-cols-[260px_minmax(0,1fr)]">
      <SessionList
        items={items}
        activeId={conversationId}
        loading={listLoading}
        query={query}
        onQuery={setQuery}
        busy={busy}
        onOpen={(id) => navigateTo({ page: "workspace", conversationId: id })}
        onCreate={() => void createConversation()}
        onPaste={() => setPasteFor("new")}
        onRename={(id, title) => mutate(() => workspaceApi.rename(id, title), "Đã đổi tên phiên.")}
        onDelete={(item) => setConfirm({ kind: "conv", item })}
      />

      <div className="min-h-0 min-w-0 lg:overflow-y-auto lg:pr-1">
        {!conversationId ? (
          <div className="flex h-full min-h-[420px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-panel p-8 text-center">
            <MessageSquare className="size-10 text-slate-300" />
            <h1 className="mt-3 text-xl font-bold tracking-tight text-slate-900">Phân tích một hội thoại</h1>
            <p className="mt-1.5 max-w-md text-sm text-slate-500">
              Dán đoạn chat, kiểm tra vai người nói rồi chạy phân tích. Phiên được lưu lại để mở và cập nhật sau.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              <button type="button" className="btn-primary" disabled={busy} onClick={() => setPasteFor("new")}>
                Dán hội thoại
              </button>
              <button type="button" className="btn-secondary" disabled={busy} onClick={() => void createConversation()}>
                Nhập từng tin
              </button>
              <button type="button" className="btn-secondary" disabled={busy}
                onClick={() => void createConversation(EXAMPLE, true)}>
                <Sparkles className="size-3.5" /> Thử với ví dụ
              </button>
            </div>
          </div>
        ) : convError ? (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
            <p className="font-semibold">Không mở được phiên</p>
            <p className="mt-1">{convError}</p>
            <div className="mt-3 flex gap-2">
              <button type="button" className="btn-secondary" onClick={() => void loadConv(conversationId)}>
                <RefreshCw className="size-3.5" /> Thử lại
              </button>
              <button type="button" className="btn-secondary" onClick={() => navigateTo({ page: "workspace" })}>
                Về danh sách
              </button>
            </div>
          </div>
        ) : !conv ? (
          <div className="flex h-60 items-center justify-center gap-2 text-sm text-slate-500">
            <Loader2 className="size-4 animate-spin" /> {convLoading ? "Đang mở phiên…" : ""}
          </div>
        ) : (
          <div className="space-y-4">
            {/* Tiêu đề + thao tác */}
            <div className="flex flex-wrap items-center gap-3">
              <div className="min-w-0 flex-1 basis-full sm:basis-0">
                {titleEdit !== null ? (
                  <form className="flex items-center gap-2" onSubmit={async (e) => {
                    e.preventDefault();
                    if (titleEdit.trim() && (await mutate(() => workspaceApi.rename(conv.id, titleEdit.trim())))) setTitleEdit(null);
                  }}>
                    <input autoFocus value={titleEdit} maxLength={120} onChange={(e) => setTitleEdit(e.target.value)}
                      onKeyDown={(e) => e.key === "Escape" && setTitleEdit(null)} aria-label="Tên phiên" className="field text-lg font-bold" />
                    <button type="submit" className="btn-icon" aria-label="Lưu tên"><Check className="size-4" /></button>
                  </form>
                ) : (
                  <h1 className="group flex items-center gap-2 text-2xl font-bold tracking-tight text-slate-900">
                    <span className="truncate">{conv.title}</span>
                    <button type="button" className="btn-icon opacity-60 group-hover:opacity-100" aria-label="Đổi tên phiên"
                      onClick={() => setTitleEdit(conv.title)}>
                      <Pencil className="size-3.5" />
                    </button>
                  </h1>
                )}
                <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-500">
                  <History className="size-3.5" /> Bản sửa #{conv.revision} · {conv.messages.length} tin · cập nhật {time(conv.updated_at)}
                </p>
              </div>
              <button type="button" className="btn-secondary" onClick={() => setPasteFor("current")} disabled={busy}>
                Dán hội thoại
              </button>
              <button type="button" className="btn-secondary" onClick={() => void exportJson()}>
                <Download className="size-3.5" /> Xuất JSON
              </button>
              <button type="button" className="btn-primary" onClick={() => void analyze()}
                disabled={requesting || Boolean(active) || busy || conv.messages.length === 0}
                title={`Phân tích bằng: ${methodLabel}`}>
                {active ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />}
                {active ? "Đang phân tích…" : latest ? "Phân tích lại" : "Phân tích"}
              </button>
            </div>

            {/* Trạng thái phân tích */}
            <StatusLine conv={conv} active={active} failed={failed} stale={stale} methodLabel={methodLabel}
              onRetry={() => void analyze()} requesting={requesting} />

            <div className="grid gap-4 @min-[900px]:grid-cols-12">
              <section aria-label="Hội thoại" className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-slate-200 bg-panel @min-[900px]:col-span-7 @min-[900px]:self-start">
                <FactsBox ref={factInput} fact={sender} messageCount={conv.messages.length} disabled={busy}
                  attention={factAttention}
                  onSave={async (value, turn) => {
                    const ok = await mutate(() => workspaceApi.setSenderAccount(conv.id, value, turn), "Đã ghi nhận tài khoản gửi.");
                    if (ok && conv.messages.length) await analyze(conv.id);
                    return ok;
                  }}
                  onDelete={(fid) => void mutate(() => workspaceApi.deleteFact(conv.id, fid), "Đã xoá thông tin.")} />
                <div className="max-h-[60dvh] min-h-[280px] space-y-4 overflow-y-auto bg-slate-50/50 p-4">
                  {conv.messages.length === 0 ? (
                    <div className="flex h-full min-h-[240px] flex-col items-center justify-center gap-2 text-center text-sm text-slate-500">
                      <MessageSquare className="size-8 text-slate-300" />
                      Chưa có tin nhắn. Nhập từng lượt bên dưới hoặc bấm “Dán hội thoại”.
                    </div>
                  ) : (
                    conv.messages.map((m) => (
                      <MessageItem key={m.id} message={m} evidence={evidenceByTurn.get(m.turn_id) ?? []}
                        evidenceStale={stale} highlighted={highlight === m.turn_id} disabled={busy}
                        onSave={(patch) => mutate(() => workspaceApi.updateMessage(conv.id, m.id, patch))}
                        onDelete={() => setConfirm({ kind: "msg", msg: m })} />
                    ))
                  )}
                </div>
                <Composer disabled={busy} nextSpeaker={nextSpeaker}
                  onSend={(speaker, text) => mutate(() => workspaceApi.addMessage(conv.id, { speaker, text }))} />
              </section>

              <div className="min-w-0 @min-[900px]:col-span-5">
                {result ? (
                  <div className={stale ? "opacity-75" : ""}>
                    <RiskPanel analysis={result.final} stale={stale} onSelectTurn={selectTurn} onProvide={provide} />
                  </div>
                ) : (
                  <div className="rounded-xl border border-dashed border-slate-300 bg-panel p-6 text-center text-sm text-slate-500">
                    {active ? "Đang phân tích…" : "Chưa có kết quả. Thêm tin nhắn rồi bấm “Phân tích”."}
                  </div>
                )}
              </div>
            </div>

            {result && (
              <section className="rounded-xl border border-slate-200 bg-panel p-5">
                <h2 className="text-sm font-semibold text-slate-900">Diễn tiến theo lượt</h2>
                <p className="mb-3 text-xs text-slate-500">
                  {result.first_high_turn
                    ? `Lần đầu phát cảnh báo cao: lượt ${result.first_high_turn}.`
                    : "Chưa phát cảnh báo cao."}{" "}
                  {stale ? "Kết quả thuộc bản cũ." : "Bấm một lượt để xem tin nhắn."}
                </p>
                <TraceChart turns={result.turns} firstHighTurn={result.first_high_turn}
                  activeTurnCount={highlight ?? undefined}
                  onSelectTurn={stale ? undefined : (i) => selectTurn(result.turns[i - 1].turn_id)} />
              </section>
            )}
          </div>
        )}
      </div>

      <PasteDialog
        open={pasteFor !== null}
        hasMessages={pasteFor === "current" && Boolean(conv?.messages.length)}
        onClose={() => setPasteFor(null)}
        onSubmit={async (messages, mode) => {
          if (pasteFor === "new" || !conv) return createConversation(messages);
          return mutate(() => workspaceApi.bulk(conv.id, messages, mode), `Đã lưu ${messages.length} tin nhắn.`);
        }}
      />
      <ConfirmDialog
        open={confirm !== null}
        danger
        busy={busy}
        title={confirm?.kind === "conv" ? "Xoá phiên?" : "Xoá tin nhắn?"}
        confirmLabel="Xoá"
        message={
          confirm?.kind === "conv" ? (
            <>Xoá “{confirm.item.title}” cùng toàn bộ tin nhắn, thông tin và kết quả phân tích. Không thể hoàn tác.</>
          ) : confirm?.kind === "msg" ? (
            <>Xoá lượt {confirm.msg.turn_id}? Các lượt sau sẽ được đánh số lại và kết quả hiện tại sẽ cần cập nhật.</>
          ) : null
        }
        onClose={() => setConfirm(null)}
        onConfirm={async () => {
          if (!confirm) return;
          if (confirm.kind === "conv") {
            setBusy(true);
            try {
              await workspaceApi.remove(confirm.item.id);
              toast("Đã xoá phiên.");
              if (confirm.item.id === conversationId) navigateTo({ page: "workspace" });
              void refreshList(query);
            } catch (e) {
              toast(errMsg(e), "error");
            } finally {
              setBusy(false);
            }
          } else if (conv) {
            await mutate(() => workspaceApi.deleteMessage(conv.id, confirm.msg.id));
          }
          setConfirm(null);
        }}
      />
    </div>
  );
}

function StatusLine({
  conv,
  active,
  failed,
  stale,
  methodLabel,
  onRetry,
  requesting,
}: {
  conv: ConversationDetail;
  active: ConversationDetail["active_analysis"];
  failed: ConversationDetail["last_attempt"];
  stale: boolean;
  methodLabel: string;
  onRetry: () => void;
  requesting: boolean;
}) {
  const latest = conv.latest_analysis;
  if (active) {
    return (
      <div role="status" className="flex items-center gap-2 rounded-lg border border-accent-line bg-accent-soft px-3 py-2 text-xs text-accent">
        <Loader2 className="size-3.5 animate-spin" />
        {active.status === "queued" ? "Đang chờ trong hàng đợi" : "Đang phân tích"} bản sửa #{active.revision} · {active.method_name}
      </div>
    );
  }
  if (failed) {
    return (
      <div role="alert" className="flex flex-wrap items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
        <AlertTriangle className="size-3.5" /> Phân tích lỗi: {failed.error}
        <button type="button" className="btn-secondary ml-auto px-2 py-1" onClick={onRetry} disabled={requesting}>
          <RefreshCw className="size-3" /> Thử lại
        </button>
      </div>
    );
  }
  if (!latest) {
    return conv.messages.length ? (
      <p className="text-xs text-slate-500">Chưa phân tích. Phương pháp sẽ dùng: {methodLabel}.</p>
    ) : null;
  }
  if (stale) {
    return (
      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
        <AlertTriangle className="size-3.5" />
        <span>
          <strong>Kết quả cũ – cần cập nhật.</strong> Đây là kết quả của bản sửa #{latest.revision}; hội thoại đã thay đổi
          (bản #{conv.revision}).
        </span>
        <button type="button" className="btn-secondary ml-auto px-2 py-1" onClick={onRetry} disabled={requesting}>
          <RefreshCw className="size-3" /> Phân tích lại
        </button>
      </div>
    );
  }
  return (
    <p className="text-xs text-slate-500">
      Kết quả cho bản sửa #{latest.revision} · {latest.method_name} · {latest.model_version} · {time(latest.finished_at)}
    </p>
  );
}
