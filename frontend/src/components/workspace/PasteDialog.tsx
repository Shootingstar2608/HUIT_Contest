import { useMemo, useState } from "react";
import { AlertTriangle, ArrowLeftRight, Info, Trash2 } from "lucide-react";
import { Dialog } from "@/components/ui/Dialog";
import { CONTACT, RECEIVER, parseAuto, type ParsedRow } from "@/lib/parseConversation";
import type { MessageDraft } from "@/types/workspace";

const EXAMPLE = `A: Chào bạn, mình vừa chuyển nhầm 2.400.000đ vào tài khoản của bạn.
B: Mình thấy có tiền vào, tiền đến từ tài khoản 2325389578.
A: Bạn chuyển lại giúp mình vào STK 3325456183 nhé.`;

interface Props {
  open: boolean;
  hasMessages: boolean;
  onClose: () => void;
  onSubmit: (messages: MessageDraft[], mode: "append" | "replace") => Promise<boolean>;
}

/** Dán văn bản nhiều lượt hoặc JSON -> xem trước, gán/sửa vai -> gửi. Lỗi định dạng báo theo dòng. */
export function PasteDialog({ open, hasMessages, onClose, onSubmit }: Props) {
  const [input, setInput] = useState("");
  const [rows, setRows] = useState<ParsedRow[] | null>(null);
  const [mode, setMode] = useState<"append" | "replace">("replace");
  const [busy, setBusy] = useState(false);
  const parsed = useMemo(() => parseAuto(input), [input]);
  const preview = rows ?? parsed.rows;

  function close() {
    setInput("");
    setRows(null);
    onClose();
  }

  function edit(update: (r: ParsedRow[]) => ParsedRow[]) {
    setRows(update([...(rows ?? parsed.rows)]));
  }

  async function submit() {
    setBusy(true);
    const ok = await onSubmit(preview.map(({ speaker, text }) => ({ speaker, text })), hasMessages ? mode : "replace");
    setBusy(false);
    if (ok) close();
  }

  const blocking = parsed.errors.length > 0 && rows === null;

  return (
    <Dialog
      open={open}
      size="lg"
      title="Dán hội thoại"
      onClose={close}
      footer={
        <>
          {hasMessages && (
            <label className="mr-auto flex items-center gap-2 text-xs text-slate-600">
              <select value={mode} onChange={(e) => setMode(e.target.value as "append" | "replace")} className="field w-auto py-1.5 text-xs">
                <option value="replace">Thay toàn bộ tin hiện có</option>
                <option value="append">Thêm vào cuối hội thoại</option>
              </select>
            </label>
          )}
          <button type="button" className="btn-secondary" onClick={close}>Huỷ</button>
          <button type="button" className="btn-primary" disabled={busy || blocking || preview.length === 0} onClick={() => void submit()}>
            {busy ? "Đang lưu…" : `Lưu ${preview.length} tin nhắn`}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label htmlFor="paste-input" className="text-xs font-semibold text-slate-700">
            Mỗi dòng một tin, dạng <code className="font-mono">Tên: nội dung</code> (A/B, Người liên hệ/Người nhận tiền, Tôi…), hoặc JSON
          </label>
          <textarea
            id="paste-input"
            data-autofocus
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              setRows(null);
            }}
            rows={7}
            placeholder={EXAMPLE}
            className="field mt-1.5 font-mono text-xs"
          />
          <p className="mt-1 text-[11px] text-slate-500">
            Không dán số tài khoản thật. Tên lạ được gán lần lượt: người nói đầu tiên là Người liên hệ.
          </p>
        </div>

        {parsed.errors.length > 0 && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
            <p className="flex items-center gap-1.5 font-semibold"><AlertTriangle className="size-3.5" /> Cần sửa trước khi lưu</p>
            <ul className="mt-1 list-disc pl-5">{parsed.errors.map((e) => <li key={e}>{e}</li>)}</ul>
          </div>
        )}
        {parsed.notes.length > 0 && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <p className="flex items-center gap-1.5 font-semibold"><Info className="size-3.5" /> Kiểm tra vai người nói</p>
            <ul className="mt-1 list-disc pl-5">{parsed.notes.map((n) => <li key={n}>{n}</li>)}</ul>
          </div>
        )}

        {preview.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-700">Xem trước · {preview.length} lượt</p>
            <ol className="mt-2 divide-y divide-slate-100 rounded-lg border border-slate-200">
              {preview.map((r, i) => (
                <li key={i} className="flex items-start gap-2 px-3 py-2 text-xs">
                  <span className="w-6 shrink-0 pt-1 font-mono text-slate-400">{i + 1}</span>
                  <button
                    type="button"
                    onClick={() => edit((all) => { all[i] = { ...all[i], speaker: all[i].speaker === CONTACT ? RECEIVER : CONTACT, guessed: false }; return all; })}
                    title="Bấm để đổi vai"
                    className={`inline-flex w-36 shrink-0 items-center justify-between gap-1 rounded-md border px-2 py-1 font-semibold ${
                      r.speaker === CONTACT ? "border-slate-300 text-slate-700" : "border-accent-line bg-accent-soft text-accent"
                    } ${r.guessed ? "border-dashed" : ""}`}
                  >
                    {r.speaker}
                    <ArrowLeftRight className="size-3" />
                  </button>
                  <span className="min-w-0 flex-1 whitespace-pre-wrap break-words pt-1 text-slate-800">{r.text}</span>
                  <button type="button" className="btn-icon" aria-label={`Bỏ dòng ${i + 1}`}
                    onClick={() => edit((all) => all.filter((_, j) => j !== i))}>
                    <Trash2 className="size-3.5" />
                  </button>
                </li>
              ))}
            </ol>
            <p className="mt-1.5 text-[11px] text-slate-500">Viền nét đứt = vai được đoán. Bấm vào vai để đổi.</p>
          </div>
        )}
      </div>
    </Dialog>
  );
}
