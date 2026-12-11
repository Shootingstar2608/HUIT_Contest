import { useEffect, useRef, useState } from "react";
import { ArrowLeftRight, Check, Flag, Pencil, Trash2, User, UserCheck, X } from "lucide-react";
import { CONTACT, MAX_TEXT, RECEIVER } from "@/lib/parseConversation";
import type { EvidenceItem, SpeakerRole } from "@/types/turnguard";
import type { WsMessage } from "@/types/workspace";

interface Props {
  message: WsMessage;
  evidence: EvidenceItem[];
  evidenceStale: boolean;
  highlighted: boolean;
  disabled: boolean;
  onSave: (patch: { speaker?: SpeakerRole; text?: string }) => Promise<boolean>;
  onDelete: () => void;
}

export function MessageItem({ message, evidence, evidenceStale, highlighted, disabled, onSave, onDelete }: Props) {
  const isContact = message.speaker === CONTACT;
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(message.text);
  const [speaker, setSpeaker] = useState<SpeakerRole>(message.speaker);
  const [saving, setSaving] = useState(false);
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (highlighted) ref.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlighted]);

  const hasEvidence = evidence.length > 0 && !evidenceStale;
  const high = evidence.some((e) => e.severity === "high");

  async function save() {
    if (!text.trim()) return;
    setSaving(true);
    const ok = await onSave({ speaker, text: text.trim() });
    setSaving(false);
    if (ok) setEditing(false);
  }

  return (
    <div
      ref={ref}
      id={`turn-${message.turn_id}`}
      className={`group flex flex-col ${isContact ? "items-start" : "items-end"} scroll-mt-24 rounded-xl transition-shadow ${
        highlighted ? "ring-2 ring-accent ring-offset-4 ring-offset-[var(--workspace)]" : ""
      }`}
    >
      <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <span className="inline-flex items-center gap-1 font-medium text-slate-700">
          {isContact ? <User className="size-3.5" /> : <UserCheck className="size-3.5 text-accent" />}
          {message.speaker}
        </span>
        <span className="font-mono text-[11px] text-slate-400">Lượt {message.turn_id}</span>
        {hasEvidence && (
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
              high ? "bg-red-100 text-red-700" : "bg-amber-100 text-amber-800"
            }`}
          >
            <Flag className="size-2.5" /> Có bằng chứng
          </span>
        )}
        {!editing && (
          <span className="flex gap-0.5 opacity-100 sm:opacity-0 sm:group-hover:opacity-100 sm:focus-within:opacity-100">
            <button type="button" className="btn-icon" disabled={disabled} aria-label={`Sửa lượt ${message.turn_id}`}
              onClick={() => { setText(message.text); setSpeaker(message.speaker); setEditing(true); }}>
              <Pencil className="size-3.5" />
            </button>
            <button type="button" className="btn-icon" disabled={disabled}
              aria-label={`Đổi vai lượt ${message.turn_id}`} title="Đổi vai người nói"
              onClick={() => void onSave({ speaker: isContact ? RECEIVER : CONTACT })}>
              <ArrowLeftRight className="size-3.5" />
            </button>
            <button type="button" className="btn-icon" disabled={disabled} aria-label={`Xoá lượt ${message.turn_id}`}
              onClick={onDelete}>
              <Trash2 className="size-3.5" />
            </button>
          </span>
        )}
      </div>

      {editing ? (
        <div className="w-full max-w-[85%] space-y-2 rounded-2xl border border-accent-line bg-panel p-3">
          <div role="radiogroup" aria-label="Vai người nói" className="flex gap-1">
            {[CONTACT, RECEIVER].map((r) => (
              <button key={r} type="button" role="radio" aria-checked={speaker === r} onClick={() => setSpeaker(r)}
                className={`rounded-full px-2.5 py-1 text-xs font-semibold ${speaker === r ? "bg-accent-soft text-accent ring-1 ring-accent-line" : "text-slate-500 hover:bg-slate-100"}`}>
                {r}
              </button>
            ))}
          </div>
          <textarea value={text} maxLength={MAX_TEXT} rows={3} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") setEditing(false);
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void save();
            }}
            aria-label={`Nội dung lượt ${message.turn_id}`} className="field resize-y" autoFocus />
          <div className="flex justify-end gap-2">
            <button type="button" className="btn-secondary" onClick={() => setEditing(false)}>
              <X className="size-3.5" /> Huỷ
            </button>
            <button type="button" className="btn-primary" disabled={saving || !text.trim()} onClick={() => void save()}>
              <Check className="size-3.5" /> {saving ? "Đang lưu…" : "Lưu"}
            </button>
          </div>
        </div>
      ) : (
        <div
          className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-xs ${
            isContact ? "rounded-tl-sm" : "rounded-tr-sm"
          } ${
            hasEvidence
              ? high
                ? "border-2 border-red-300 bg-red-50/70 text-slate-900"
                : "border-2 border-amber-300 bg-amber-50/70 text-slate-900"
              : isContact
                ? "border border-slate-200 bg-panel text-slate-800"
                : "border border-accent-line bg-accent-soft text-slate-900"
          }`}
        >
          <p className="whitespace-pre-wrap break-words">{message.text}</p>
          {hasEvidence && (
            <div className={`mt-2 border-t pt-1.5 text-[11px] font-medium ${high ? "border-red-200 text-red-700" : "border-amber-200 text-amber-800"}`}>
              {evidence.map((ev, i) => (
                <div key={i}>• {ev.signal || "Tín hiệu được ghi nhận"}</div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
