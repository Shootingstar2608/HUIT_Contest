import { useState, type FormEvent } from "react";
import { ArrowUp, User, UserCheck } from "lucide-react";
import { CONTACT, MAX_TEXT, RECEIVER } from "@/lib/parseConversation";
import type { SpeakerRole } from "@/types/turnguard";

/** Ô nhập từng lượt. Bản nháp chỉ xoá khi máy chủ đã lưu thành công; khoá nút khi đang gửi. */
export function Composer({
  onSend,
  disabled,
  nextSpeaker,
}: {
  onSend: (speaker: SpeakerRole, text: string) => Promise<boolean>;
  disabled: boolean;
  nextSpeaker: SpeakerRole;
}) {
  const [speaker, setSpeaker] = useState<SpeakerRole | null>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const role = speaker ?? nextSpeaker;

  async function submit(e?: FormEvent) {
    e?.preventDefault();
    const t = text.trim();
    if (!t || sending) return;
    setSending(true);
    const ok = await onSend(role, t);
    setSending(false);
    if (ok) {
      setText("");
      setSpeaker(null); // lượt sau gợi ý vai còn lại
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2 border-t border-slate-200 p-3">
      <div role="radiogroup" aria-label="Người viết tin nhắn tiếp theo" className="flex gap-1">
        {[
          { id: CONTACT, Icon: User },
          { id: RECEIVER, Icon: UserCheck },
        ].map(({ id, Icon }) => (
          <button key={id} type="button" role="radio" aria-checked={role === id} onClick={() => setSpeaker(id)}
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
              role === id ? "bg-accent-soft text-accent ring-1 ring-accent-line" : "text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            }`}>
            <Icon className="size-3.5" aria-hidden="true" /> {id}
          </button>
        ))}
      </div>
      <div className="flex items-end gap-2 rounded-xl border border-slate-300 bg-slate-50 py-1.5 pr-1.5 pl-3.5 focus-within:border-accent">
        <textarea
          value={text}
          rows={1}
          maxLength={MAX_TEXT}
          disabled={disabled}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              void submit();
            }
          }}
          placeholder="Nhập tin nhắn… (Enter để thêm, Shift+Enter xuống dòng)"
          aria-label={`Tin nhắn của ${role}`}
          className="max-h-40 min-w-0 flex-1 resize-none bg-transparent py-1.5 text-sm focus:outline-none [&:focus-visible]:outline-none"
        />
        {text.length > MAX_TEXT - 150 && (
          <span className="pb-2 font-mono text-[11px] text-slate-400">{text.length}/{MAX_TEXT}</span>
        )}
        <button type="submit" aria-label="Thêm tin nhắn" disabled={disabled || sending || !text.trim()}
          className="grid size-8 shrink-0 place-items-center rounded-lg bg-action text-action-ink hover:bg-action-hover disabled:opacity-30">
          <ArrowUp className="size-4" />
        </button>
      </div>
    </form>
  );
}
