import { useEffect, useRef } from "react";
import { Flag, User, UserCheck } from "lucide-react";
import type { EvidenceItem, TurnMessage } from "@/types/turnguard";

interface ChatBubbleProps {
  turn: TurnMessage;
  evidence?: EvidenceItem[];
  /** Được chọn từ danh sách tín hiệu/biểu đồ: cuộn tới và đánh dấu */
  highlighted?: boolean;
}

export function ChatBubble({ turn, evidence = [], highlighted = false }: ChatBubbleProps) {
  const ref = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (highlighted) ref.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlighted]);
  const isContact = turn.speaker === "Người liên hệ";
  const hasEvidence = evidence.length > 0;
  const hasHighRisk = evidence.some((e) => e.severity === "high");

  return (
    <div
      ref={ref}
      id={`turn-${turn.turn_id}`}
      className={`flex flex-col rounded-xl ${isContact ? "items-start" : "items-end"} ${
        highlighted ? "ring-2 ring-accent ring-offset-4 ring-offset-[var(--workspace)]" : ""
      }`}
    >
      <div className="mb-1 flex items-center gap-2 text-xs text-slate-500">
        <span className="inline-flex items-center gap-1 font-medium text-slate-700">
          {isContact ? (
            <User className="h-3.5 w-3.5 text-slate-500" />
          ) : (
            <UserCheck className="h-3.5 w-3.5 text-accent" />
          )}
          {turn.speaker}
        </span>
        <span className="font-mono text-[11px] text-slate-400">Lượt {turn.turn_id}</span>
        {hasEvidence && (
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
              hasHighRisk ? "bg-red-100 text-red-700" : "bg-amber-100 text-amber-800"
            }`}
          >
            <Flag className="h-2.5 w-2.5" />
            Có bằng chứng
          </span>
        )}
      </div>

      <div
        className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed shadow-xs ${
          isContact
            ? hasEvidence
              ? hasHighRisk
                ? "rounded-tl-sm border-2 border-red-300 bg-red-50/70 text-slate-900"
                : "rounded-tl-sm border-2 border-amber-300 bg-amber-50/70 text-slate-900"
              : "rounded-tl-sm border border-slate-200 bg-panel text-slate-800"
            : hasEvidence
              ? "rounded-tr-sm border-2 border-amber-300 bg-accent-soft text-slate-900"
              : "rounded-tr-sm border border-accent-line bg-accent-soft text-slate-900"
        }`}
      >
        <p className="whitespace-pre-wrap break-words">{turn.text}</p>
        {hasEvidence && (
          <div
            className={`mt-2 border-t pt-1.5 text-[11px] ${
              isContact
                ? hasHighRisk
                  ? "border-red-200 text-red-700"
                  : "border-amber-200 text-amber-800"
                : "border-accent-line text-accent"
            }`}
          >
            {evidence.map((ev, idx) => (
              <div key={idx} className="font-medium">
                • {ev.signal || "Tín hiệu được ghi nhận"}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
