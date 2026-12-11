import { useEffect, useMemo, useRef, useState } from "react";
import { Download, Pause, Play, RotateCcw, SkipBack, SkipForward } from "lucide-react";
import { turnGuardApi } from "@/api/client";
import { ChatBubble } from "@/components/ChatBubble";
import { RiskPanel } from "@/components/RiskPanel";
import { TraceChart } from "@/components/TraceChart";
import type {
  AnalyzeResponse,
  ScenarioDetail,
  ScenarioSummary,
  TracePoint,
} from "@/types/turnguard";

interface ReplayPageProps {
  scenarios: ScenarioSummary[];
  selectedMethod: string;
}

export function ReplayPage({ scenarios, selectedMethod }: ReplayPageProps) {
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>(scenarios[0]?.id ?? "");
  const [scenario, setScenario] = useState<ScenarioDetail | null>(null);
  const [visibleCount, setVisibleCount] = useState<number>(1);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  const [trace, setTrace] = useState<TracePoint[]>([]);
  const [firstHighTurn, setFirstHighTurn] = useState<number | null>(null);
  const [highlightTurn, setHighlightTurn] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const chatContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!selectedScenarioId && scenarios.length > 0) {
      setSelectedScenarioId(scenarios[0].id);
    }
  }, [scenarios, selectedScenarioId]);

  useEffect(() => {
    if (!selectedScenarioId) return;
    let cancelled = false;

    async function loadScenarioAndTrace() {
      setLoading(true);
      setError(null);
      setIsPlaying(false);
      setTrace([]);
      setFirstHighTurn(null);
      setHighlightTurn(null);
      try {
        const detail = await turnGuardApi.getScenarioById(selectedScenarioId);
        if (cancelled) return;
        setScenario(detail);
        setVisibleCount(Math.min(1, detail.history.length));

        const traceRes = await turnGuardApi.analyzeTrace({
          history: detail.history,
          transaction_events: detail.transaction_events,
          method: selectedMethod,
        });
        if (cancelled) return;
        setTrace(traceRes.turns);
        setFirstHighTurn(traceRes.first_high_turn);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Không thể tải tình huống");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadScenarioAndTrace();
    return () => {
      cancelled = true;
    };
  }, [selectedScenarioId, selectedMethod]);

  // The trace already contains the full analysis for every turn.
  const currentAnalysis = trace[visibleCount - 1]?.analysis ?? null;

  useEffect(() => {
    if (!isPlaying || !scenario) return;
    if (visibleCount >= scenario.history.length) {
      setIsPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => setVisibleCount((prev) => prev + 1), 1500);
    return () => window.clearTimeout(timer);
  }, [isPlaying, scenario, visibleCount]);

  useEffect(() => {
    const el = chatContainerRef.current;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  }, [visibleCount]);

  const totalTurns = scenario?.history.length ?? 0;
  const visibleTurns = useMemo(
    () => (scenario ? scenario.history.slice(0, visibleCount) : []),
    [scenario, visibleCount],
  );

  const evidenceByTurn = useMemo(() => {
    const map = new Map<number, NonNullable<AnalyzeResponse["evidence"]>>();
    if (!currentAnalysis) return map;
    for (const item of currentAnalysis.evidence) {
      const existing = map.get(item.turn_id) ?? [];
      existing.push(item);
      map.set(item.turn_id, existing);
    }
    return map;
  }, [currentAnalysis]);

  const progressPct = totalTurns > 0 ? Math.round((visibleCount / totalTurns) * 100) : 0;

  const handleDownloadJson = () => {
    if (!scenario) return;
    const payload = {
      scenario_id: scenario.id,
      scenario_title: scenario.title,
      method: selectedMethod,
      current_turn: visibleCount,
      total_turns: totalTurns,
      visible_history: visibleTurns,
      current_analysis: currentAnalysis,
      first_high_turn: firstHighTurn,
      trace,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `turnguard-${scenario.id}-luot-${visibleCount}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="sidebar-label text-accent">Khám phá tình huống</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">Phát lại tình huống</h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-500">
          Xem từng tin nhắn và theo dõi cách đánh giá thay đổi khi có thông tin mới.
        </p>
      </div>
      <div className="rounded-xl border border-slate-200 bg-panel p-4 shadow-xs sm:p-5">
        <div className="flex flex-col gap-4 @min-[950px]:flex-row @min-[950px]:items-center @min-[950px]:justify-between">
          <div className="min-w-0 flex-1 space-y-1">
            <label
              htmlFor="scenario-select"
              className="block text-xs font-semibold uppercase tracking-wider text-slate-500"
            >
              Chọn tình huống{scenarios.length ? ` (${scenarios.length} kịch bản)` : ""}
            </label>
            <select
              id="scenario-select"
              value={selectedScenarioId}
              onChange={(e) => setSelectedScenarioId(e.target.value)}
              className="w-full truncate rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm font-semibold text-slate-800 focus:border-accent focus:bg-panel focus:outline-none"
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
            {scenario && (
              <p className="text-xs text-slate-500">
                {scenario.category} · {scenario.total_turns} lượt
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setVisibleCount(totalTurns > 0 ? 1 : 0);
              }}
              disabled={loading || totalTurns === 0}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-panel px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Bắt đầu lại
            </button>
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setVisibleCount((c) => Math.max(1, c - 1));
              }}
              disabled={loading || visibleCount <= 1}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-panel px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <SkipBack className="h-3.5 w-3.5" />
              Lượt trước
            </button>
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setVisibleCount((c) => Math.min(totalTurns, c + 1));
              }}
              disabled={loading || visibleCount >= totalTurns}
              className="inline-flex items-center gap-1.5 rounded-lg bg-action px-3.5 py-2 text-xs font-semibold text-action-ink hover:bg-action-hover disabled:opacity-40"
            >
              Tin nhắn tiếp theo
              <SkipForward className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                if (visibleCount >= totalTurns) {
                  setVisibleCount(1);
                }
                setIsPlaying((p) => !p);
              }}
              disabled={loading || totalTurns <= 1}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3.5 py-2 text-xs font-semibold transition-colors disabled:opacity-40 ${
                isPlaying
                  ? "border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100"
                  : "border-slate-200 bg-panel text-slate-800 hover:bg-slate-100"
              }`}
            >
              {isPlaying ? (
                <>
                  <Pause className="h-3.5 w-3.5" />
                  Tạm dừng
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  Tự động phát
                </>
              )}
            </button>
          </div>
        </div>

        <div className="mt-4 flex items-center gap-3">
          {/* Mỗi đoạn = 1 lượt, tô màu theo mức đánh giá tại lượt đó */}
          <div className="flex h-2 flex-1 gap-1" aria-label={`Tiến độ ${progressPct}%`}>
            {Array.from({ length: totalTurns }, (_, i) => {
              const label = trace[i]?.analysis.label;
              const shown = i < visibleCount;
              const color = !shown
                ? "bg-slate-100"
                : label === "Rủi ro cao"
                  ? "bg-red-500"
                  : label === "Cần xác minh thêm"
                    ? "bg-amber-500"
                    : "bg-slate-400";
              return (
                <button
                  key={i}
                  type="button"
                  title={`Lượt ${i + 1}${label && shown ? `: ${label}` : ""}`}
                  onClick={() => {
                    setIsPlaying(false);
                    setVisibleCount(i + 1);
                  }}
                  className={`h-full flex-1 rounded-full transition-colors duration-300 ${color}`}
                />
              );
            })}
          </div>
          <span className="font-mono text-xs font-semibold text-slate-700">
            {visibleCount}/{totalTurns}
          </span>
        </div>
      </div>

      <div className="grid gap-6 @min-[760px]:grid-cols-12">
        <div className="flex min-w-0 flex-col rounded-xl border border-slate-200 bg-panel shadow-xs @min-[760px]:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Hội thoại 2 vai</h2>
              <p className="text-xs text-slate-500">
                Người liên hệ (trái) • Người nhận tiền (phải)
              </p>
            </div>
            {scenario?.initial_sender_account && (
              <div className="rounded-md bg-slate-100 px-2.5 py-1 text-xs text-slate-600">
                TK gửi ban đầu:{" "}
                <span className="font-mono font-semibold text-slate-900">
                  {scenario.initial_sender_account}
                </span>
              </div>
            )}
          </div>

          <div
            ref={chatContainerRef}
            className="flex-1 space-y-4 overflow-y-auto bg-slate-50/50 p-4"
            style={{ minHeight: "420px", maxHeight: "620px" }}
          >
            {visibleTurns.map((turn) => (
              <ChatBubble
                key={turn.turn_id}
                turn={turn}
                evidence={evidenceByTurn.get(turn.turn_id) ?? []}
                highlighted={highlightTurn === turn.turn_id}
              />
            ))}
          </div>
        </div>

        <div className="min-w-0 @min-[760px]:col-span-5">
          <RiskPanel
            analysis={currentAnalysis}
            loading={loading}
            error={error}
            onSelectTurn={(t) => {
              setHighlightTurn(null);
              window.requestAnimationFrame(() => setHighlightTurn(t));
            }}
          />
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-panel p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Biểu đồ diễn tiến theo lượt</h2>
            <p className="text-xs text-slate-500">
              {trace.length === 0
                ? "Mức đánh giá thay đổi qua từng tin nhắn"
                : firstHighTurn
                  ? `Lần đầu phát cảnh báo cao: lượt ${firstHighTurn}. Mốc này được giữ khi đánh giá báo nhầm và độ trễ.`
                  : "Chưa phát cảnh báo cao trong tình huống này."}
            </p>
          </div>
          <button
            type="button"
            onClick={handleDownloadJson}
            disabled={!scenario}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-panel px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            Tải JSON
          </button>
        </div>

        <TraceChart
          turns={trace}
          activeTurnCount={visibleCount}
          firstHighTurn={firstHighTurn}
          onSelectTurn={(turnIdx) => {
            setIsPlaying(false);
            setVisibleCount(turnIdx);
          }}
        />
      </div>
    </div>
  );
}
