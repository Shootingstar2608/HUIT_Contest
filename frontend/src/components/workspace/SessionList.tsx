import { useState } from "react";
import { Check, ClipboardPaste, MessageSquarePlus, Pencil, Search, Trash2, X } from "lucide-react";
import { RiskBadge } from "@/components/RiskBadge";
import type { ConversationSummary } from "@/types/workspace";

interface Props {
  items: ConversationSummary[];
  activeId?: string;
  loading: boolean;
  query: string;
  onQuery: (q: string) => void;
  onOpen: (id: string) => void;
  onCreate: () => void;
  onPaste: () => void;
  onRename: (id: string, title: string) => Promise<boolean>;
  onDelete: (item: ConversationSummary) => void;
  busy: boolean;
}

const fmt = (iso: string) =>
  new Date(iso).toLocaleString("vi-VN", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });

export function SessionList(p: Props) {
  const [editing, setEditing] = useState<string | null>(null);
  const [title, setTitle] = useState("");

  async function saveTitle(id: string) {
    if (!title.trim()) return;
    if (await p.onRename(id, title.trim())) setEditing(null);
  }

  return (
    <aside aria-label="Danh sách phiên" className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-panel">
      <div className="space-y-2 border-b border-slate-200 p-3">
        <div className="grid grid-cols-2 gap-2">
          <button type="button" onClick={p.onCreate} disabled={p.busy} className="btn-primary">
            <MessageSquarePlus className="size-3.5" /> Phiên mới
          </button>
          <button type="button" onClick={p.onPaste} disabled={p.busy} className="btn-secondary">
            <ClipboardPaste className="size-3.5" /> Dán
          </button>
        </div>
        <label className="relative block">
          <span className="sr-only">Tìm phiên theo tên</span>
          <Search className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-slate-400" />
          <input
            value={p.query}
            onChange={(e) => p.onQuery(e.target.value)}
            placeholder="Tìm theo tên phiên…"
            className="field py-1.5 pl-8 text-xs"
          />
        </label>
      </div>
      <ul className="min-h-0 flex-1 space-y-1 overflow-y-auto p-2" aria-busy={p.loading}>
        {p.loading && p.items.length === 0 && (
          <li className="px-2 py-6 text-center text-xs text-slate-500">Đang tải danh sách…</li>
        )}
        {!p.loading && p.items.length === 0 && (
          <li className="px-2 py-6 text-center text-xs text-slate-500">
            {p.query ? "Không có phiên nào khớp." : "Chưa có phiên nào. Tạo phiên mới hoặc dán một đoạn hội thoại."}
          </li>
        )}
        {p.items.map((it) => {
          const active = it.id === p.activeId;
          return (
            <li key={it.id}>
              {editing === it.id ? (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void saveTitle(it.id);
                  }}
                  className="flex items-center gap-1 rounded-lg border border-accent-line bg-accent-soft p-1.5"
                >
                  <input
                    autoFocus
                    value={title}
                    maxLength={120}
                    onChange={(e) => setTitle(e.target.value)}
                    onKeyDown={(e) => e.key === "Escape" && setEditing(null)}
                    aria-label="Tên phiên"
                    className="field min-w-0 flex-1 py-1 text-xs"
                  />
                  <button type="submit" className="btn-icon" aria-label="Lưu tên">
                    <Check className="size-3.5" />
                  </button>
                  <button type="button" className="btn-icon" aria-label="Huỷ" onClick={() => setEditing(null)}>
                    <X className="size-3.5" />
                  </button>
                </form>
              ) : (
                <div
                  className={`group flex items-start gap-1 rounded-lg border px-2.5 py-2 ${
                    active ? "border-accent-line bg-accent-soft" : "border-transparent hover:bg-slate-50"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => p.onOpen(it.id)}
                    aria-current={active ? "true" : undefined}
                    className="min-w-0 flex-1 text-left"
                  >
                    <span className={`block truncate text-[13px] font-semibold ${active ? "text-accent" : "text-slate-800"}`}>
                      {it.title}
                    </span>
                    <span className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                      {it.latest_label ? (
                        <RiskBadge label={it.latest_label} size="sm" />
                      ) : (
                        <span>Chưa phân tích</span>
                      )}
                      {it.latest_is_stale && <span className="font-medium text-amber-700">· cần cập nhật</span>}
                    </span>
                    <span className="mt-1 block text-[11px] text-slate-400">
                      {it.message_count} tin · {fmt(it.updated_at)}
                    </span>
                  </button>
                  <div className="flex shrink-0 flex-col opacity-100 lg:opacity-0 lg:group-hover:opacity-100 lg:focus-within:opacity-100">
                    <button
                      type="button"
                      className="btn-icon"
                      aria-label={`Đổi tên ${it.title}`}
                      onClick={() => {
                        setEditing(it.id);
                        setTitle(it.title);
                      }}
                    >
                      <Pencil className="size-3.5" />
                    </button>
                    <button type="button" className="btn-icon" aria-label={`Xoá ${it.title}`} onClick={() => p.onDelete(it)}>
                      <Trash2 className="size-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </aside>
  );
}
