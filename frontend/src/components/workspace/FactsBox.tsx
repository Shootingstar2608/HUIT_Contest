import { forwardRef, useEffect, useState, type FormEvent } from "react";
import { Landmark, Trash2 } from "lucide-react";
import type { WsFact } from "@/types/workspace";

interface Props {
  fact: WsFact | undefined;
  messageCount: number;
  disabled: boolean;
  attention: boolean;
  onSave: (value: string, turn: number) => Promise<boolean>;
  onDelete: (fid: string) => void;
}

/** Thông tin giao dịch do người dùng cung cấp (nguồn ghi rõ, kèm lượt bắt đầu khả dụng). */
export const FactsBox = forwardRef<HTMLInputElement, Props>(function FactsBox(
  { fact, messageCount, disabled, attention, onSave, onDelete },
  inputRef,
) {
  const [value, setValue] = useState("");
  const [turn, setTurn] = useState(1);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setValue(fact?.value ?? "");
    setTurn(fact?.available_at_turn ?? Math.max(1, messageCount));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fact?.id]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!value.trim()) return;
    setSaving(true);
    await onSave(value.trim(), turn);
    setSaving(false);
  }

  const maxTurn = Math.max(1, messageCount);
  return (
    <section
      aria-label="Thông tin giao dịch"
      className={`border-b border-slate-200 px-4 py-3 transition-colors ${attention ? "bg-amber-50" : ""}`}
    >
      <div className="flex flex-wrap items-center gap-2 text-sm font-semibold text-slate-800">
        <Landmark className="size-4 text-accent" /> Thông tin giao dịch
        {fact ? (
          <span className="ml-auto text-xs font-normal text-slate-500">
            {fact.source_label} · từ lượt {fact.available_at_turn}
          </span>
        ) : (
          <span className="ml-auto text-xs font-normal text-slate-500">Chưa có</span>
        )}
      </div>
      <form onSubmit={submit} className="mt-2 flex flex-wrap items-end gap-2">
        <label className="min-w-[160px] flex-1 text-xs text-slate-600">
          Tài khoản gửi ban đầu (trong biến động số dư)
          <input
            ref={inputRef}
            inputMode="numeric"
            maxLength={40}
            value={value}
            disabled={disabled}
            onChange={(e) => setValue(e.target.value)}
            placeholder="VD: 2325389578 · không dùng số thật"
            className="field mt-1 font-mono"
          />
        </label>
        <label className="text-xs text-slate-600">
          Biết từ lượt
          <select value={Math.min(turn, maxTurn)} onChange={(e) => setTurn(Number(e.target.value))} disabled={disabled}
            className="field mt-1 w-20 py-2">
            {Array.from({ length: maxTurn }, (_, i) => (
              <option key={i + 1} value={i + 1}>{i + 1}</option>
            ))}
          </select>
        </label>
        <button type="submit" className="btn-primary" disabled={disabled || saving || !value.trim() ||
          (fact?.value === value.trim() && fact?.available_at_turn === turn)}>
          {saving ? "Đang lưu…" : fact ? "Cập nhật" : "Ghi nhận"}
        </button>
        {fact && (
          <button type="button" className="btn-icon" aria-label="Xoá thông tin tài khoản gửi" disabled={disabled}
            onClick={() => onDelete(fact.id)}>
            <Trash2 className="size-3.5" />
          </button>
        )}
      </form>
      <p className="mt-1.5 text-[11px] text-slate-500">
        Ghi nhận là người dùng cung cấp; hệ thống không xác minh với ngân hàng. Lưu xong sẽ tự phân tích lại.
      </p>
    </section>
  );
});
