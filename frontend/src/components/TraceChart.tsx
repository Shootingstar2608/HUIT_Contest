import { useState } from "react";
import type { RiskLabel, TracePoint } from "@/types/turnguard";

interface TraceChartProps {
  turns: TracePoint[];
  activeTurnCount?: number;
  firstHighTurn?: number | null;
  onSelectTurn?: (turnIndex: number) => void;
}

// Thứ bậc mức đánh giá (không phải xác suất)
const LEVELS: Array<{ key: RiskLabel; color: string }> = [
  { key: "Chưa đủ bằng chứng", color: "var(--chart-low)" },
  { key: "Cần xác minh thêm", color: "var(--chart-mid)" },
  { key: "Rủi ro cao", color: "var(--chart-high)" },
];
const LEVEL_INDEX: Record<RiskLabel, number> = {
  "Chưa đủ bằng chứng": 0,
  "Cần xác minh thêm": 1,
  "Rủi ro cao": 2,
};

type Mode = "level" | "score";

export function TraceChart({ turns, activeTurnCount, firstHighTurn, onSelectTurn }: TraceChartProps) {
  const [mode, setMode] = useState<Mode>("level");
  const hasScores = turns.length > 0 && turns.every((t) => t.analysis.has_scores);
  const effectiveMode: Mode = hasScores ? mode : "level";

  if (turns.length === 0) {
    return (
      <div className="flex h-44 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 text-xs text-slate-500">
        Chưa có dữ liệu diễn tiến theo lượt.
      </div>
    );
  }

  const width = 760;
  const height = 230;
  const padLeft = effectiveMode === "level" ? 128 : 44;
  const padRight = 24;
  const padTop = 22;
  const padBottom = 34;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const xFor = (idx: number) =>
    turns.length === 1 ? padLeft + plotW / 2 : padLeft + (idx / (turns.length - 1)) * plotW;
  const yLevel = (level: number) => padTop + (1 - level / 2) * plotH;
  const yScore = (p: number) => padTop + (1 - Math.max(0, Math.min(1, p))) * plotH;

  // Đường bậc thang: giữ mức cũ cho tới lượt sau rồi mới đổi
  const stepPath = turns
    .map((t, idx) => {
      const x = xFor(idx);
      const y = yLevel(LEVEL_INDEX[t.analysis.label]);
      if (idx === 0) return `M${x},${y}`;
      const prevY = yLevel(LEVEL_INDEX[turns[idx - 1].analysis.label]);
      return `L${x},${prevY} L${x},${y}`;
    })
    .join(" ");

  const firstHighIdx = firstHighTurn ? turns.findIndex((t) => t.turn_id === firstHighTurn) : -1;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-4 text-xs">
          {[...LEVELS].reverse().map((s) => (
            <div key={s.key} className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ backgroundColor: s.color }} />
              <span className="font-medium text-slate-700">{s.key}</span>
            </div>
          ))}
        </div>
        {hasScores && (
          <div role="radiogroup" aria-label="Kiểu biểu đồ" className="flex gap-1 rounded-lg bg-slate-100 p-0.5 text-xs">
            {(
              [
                ["level", "Mức đánh giá"],
                ["score", "Điểm mô hình"],
              ] as const
            ).map(([id, text]) => (
              <button
                key={id}
                type="button"
                role="radio"
                aria-checked={effectiveMode === id}
                onClick={() => setMode(id)}
                className={`rounded-md px-2.5 py-1 font-semibold ${
                  effectiveMode === id ? "bg-panel text-slate-900 shadow-xs" : "text-slate-500"
                }`}
              >
                {text}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="w-full overflow-x-auto">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="h-56 w-full min-w-[520px]"
          role="img"
          aria-label={
            effectiveMode === "level"
              ? "Biểu đồ mức đánh giá theo từng lượt"
              : "Biểu đồ điểm mô hình theo từng lượt"
          }
        >
          {/* Lưới trục Y */}
          {effectiveMode === "level"
            ? LEVELS.map((lv, i) => (
                <g key={lv.key}>
                  <line x1={padLeft} y1={yLevel(i)} x2={width - padRight} y2={yLevel(i)}
                    stroke="var(--color-slate-200)" strokeDasharray={i === 0 ? undefined : "4 4"} />
                  <text x={padLeft - 10} y={yLevel(i) + 4} textAnchor="end" className="fill-slate-500 text-[11px] font-medium">
                    {lv.key}
                  </text>
                </g>
              ))
            : [0, 0.25, 0.5, 0.75, 1].map((tick) => (
                <g key={tick}>
                  <line x1={padLeft} y1={yScore(tick)} x2={width - padRight} y2={yScore(tick)}
                    stroke="var(--color-slate-200)" strokeDasharray={tick === 0 ? undefined : "4 4"} />
                  <text x={padLeft - 8} y={yScore(tick) + 4} textAnchor="end" className="fill-slate-400 text-[10px]">
                    {tick.toFixed(2)}
                  </text>
                </g>
              ))}

          {/* Mốc cảnh báo cao lần đầu */}
          {firstHighIdx >= 0 && (
            <g>
              <line x1={xFor(firstHighIdx)} y1={padTop - 8} x2={xFor(firstHighIdx)} y2={height - padBottom}
                stroke="var(--chart-high)" strokeWidth={1} strokeOpacity={0.5} />
              <text x={xFor(firstHighIdx) + 4} y={padTop - 10} className="fill-red-600 text-[10px] font-semibold">
                ⚑ Cảnh báo cao đầu tiên
              </text>
            </g>
          )}

          {/* Lượt đang xem */}
          {activeTurnCount && activeTurnCount >= 1 && activeTurnCount <= turns.length && (
            <line x1={xFor(activeTurnCount - 1)} y1={padTop} x2={xFor(activeTurnCount - 1)} y2={height - padBottom}
              stroke="var(--accent)" strokeWidth={1.5} strokeDasharray="3 3" />
          )}

          {effectiveMode === "level" ? (
            <path d={stepPath} fill="none" stroke="var(--color-slate-400)" strokeWidth={2} strokeLinejoin="round" />
          ) : (
            LEVELS.map((s) => (
              <polyline key={s.key} fill="none" stroke={s.color} strokeWidth={2.25} strokeLinecap="round" strokeLinejoin="round"
                points={turns.map((t, idx) => `${xFor(idx)},${yScore(t.analysis.probabilities[s.key] ?? 0)}`).join(" ")} />
            ))
          )}

          {/* Điểm + nhãn trục X */}
          {turns.map((t, idx) => {
            const x = xFor(idx);
            const isActive = activeTurnCount === idx + 1;
            const level = LEVELS[LEVEL_INDEX[t.analysis.label]];
            return (
              <g key={t.turn_id} className={onSelectTurn ? "cursor-pointer" : undefined} onClick={() => onSelectTurn?.(idx + 1)}>
                <title>{`Lượt ${t.turn_id}: ${t.analysis.label}`}</title>
                {/* vùng bấm rộng */}
                <rect x={x - 12} y={padTop} width={24} height={plotH + padBottom} fill="transparent" />
                {effectiveMode === "level" ? (
                  <circle cx={x} cy={yLevel(LEVEL_INDEX[t.analysis.label])} r={isActive ? 6.5 : 4.5}
                    fill={level.color} stroke="var(--panel)" strokeWidth={2} />
                ) : (
                  LEVELS.map((s) => (
                    <circle key={s.key} cx={x} cy={yScore(t.analysis.probabilities[s.key] ?? 0)} r={isActive ? 5 : 3.5}
                      fill={s.color} stroke="var(--panel)" strokeWidth={1.5} />
                  ))
                )}
                <text x={x} y={height - 10} textAnchor="middle"
                  className={`text-[11px] ${isActive ? "fill-accent font-bold" : "fill-slate-500 font-medium"}`}>
                  L{t.turn_id}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      <p className="text-[11px] text-slate-500">
        {effectiveMode === "level"
          ? "Thứ bậc mức đánh giá ở từng lượt, không phải xác suất. Nhấp vào một lượt để nhảy tới."
          : "Điểm phân loại của mô hình, chưa hiệu chỉnh thành xác suất lừa đảo ngoài thực tế."}
      </p>
    </div>
  );
}
