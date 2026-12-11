import {
  AlertCircle,
  BarChart3,
  ChevronDown,
  Equal,
  EqualNot,
  FileSearch,
  GitCompareArrows,
  HelpCircle,
  Info,
  Scale,
  TableProperties,
} from "lucide-react";
import type { AccountComparison, AnalyzeResponse, RiskLabel } from "@/types/turnguard";
import { AccountComparisonBadge, RiskBadge, getRiskStyle } from "@/components/RiskBadge";

interface RiskPanelProps {
  analysis: AnalyzeResponse | null;
  loading?: boolean;
  error?: string | null;
  /** Bấm một tín hiệu -> chuyển tới tin nhắn tương ứng */
  onSelectTurn?: (turnId: number) => void;
  /** Bấm "Bổ sung" ở một mục còn thiếu mà người dùng cung cấp được */
  onProvide?: (code: string) => void;
  /** Kết quả thuộc bản cũ: vẫn hiển thị nhưng không dẫn tới tin nhắn (lượt có thể đã đổi) */
  stale?: boolean;
}

const PROB_ORDER: RiskLabel[] = ["Rủi ro cao", "Cần xác minh thêm", "Chưa đủ bằng chứng"];

const DECISION_NOTE: Record<AnalyzeResponse["decision_source"], string> = {
  learned_model:
    "Quyết định từ mô hình AI. Bộ luật chỉ cung cấp đặc trưng và tín hiệu đối chiếu, không ép mức rủi ro cao.",
  rules: "Quyết định từ bộ kiểm tra tín hiệu theo luật (không dùng mô hình AI).",
  legacy_gate: "Bản cũ: mô hình AI kết hợp luật chặn/ép mức rủi ro cao (chỉ để đối chứng).",
};

const COMPARE_ICON: Record<AccountComparison, typeof Equal> = {
  Trùng: Equal,
  Khác: EqualNot,
  "Chưa rõ": HelpCircle,
};

function Section({
  icon: Icon,
  title,
  right,
  children,
}: {
  icon: typeof Info;
  title: string;
  right?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-panel p-4 shadow-xs">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
          <Icon className="h-4 w-4 text-accent" />
          {title}
        </div>
        {right}
      </div>
      {children}
    </div>
  );
}

export function RiskPanel({ analysis, loading, error, onSelectTurn, onProvide, stale }: RiskPanelProps) {
  if (error) {
    return (
      <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        <div className="flex items-center gap-2 font-semibold">
          <AlertCircle className="h-4 w-4" />
          Không phân tích được
        </div>
        <p className="mt-1 text-red-600">{error}</p>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="flex h-full min-h-[360px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-panel p-8 text-center">
        <FileSearch className="h-10 w-10 text-slate-300" />
        <p className="mt-3 text-sm font-medium text-slate-700">
          {loading ? "Đang phân tích..." : "Chưa có dữ liệu đánh giá"}
        </p>
        <p className="mt-1 max-w-xs text-xs text-slate-500">Kết quả sẽ hiện khi có tin nhắn.</p>
      </div>
    );
  }

  const style = getRiskStyle(analysis.label);
  const CompareIcon = COMPARE_ICON[analysis.account_comparison];

  return (
    <div className="space-y-4">
      {/* 1. Mức đánh giá + lý do */}
      <div className={`rounded-xl border p-4 shadow-xs ${style.bg} ${style.border}`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Đánh giá ở thời điểm này
          </span>
          {loading && <span className="text-xs font-medium text-slate-500">Đang cập nhật...</span>}
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <RiskBadge label={analysis.label} size="lg" />
          {analysis.label === "Chưa đủ bằng chứng" && (
            <span className="text-xs font-medium text-slate-600">Không đồng nghĩa an toàn</span>
          )}
        </div>

        {analysis.models_disagree ? (
          <div className="mt-3 flex gap-2 rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-xs text-amber-900">
            <Scale className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-semibold">
                {analysis.decision_source === "rules"
                  ? "Phương pháp đang chọn và bộ kiểm tra tín hiệu đánh giá khác nhau."
                  : "Mô hình AI và bộ kiểm tra tín hiệu đánh giá khác nhau."}{" "}
                Cần xem bằng chứng và xác minh thêm.
              </p>
              <p className="mt-1">
                Bộ kiểm tra tín hiệu: <strong>{analysis.evidence_label}</strong>
                {analysis.reason && <> · {analysis.reason}</>}
              </p>
            </div>
          </div>
        ) : (
          analysis.reason && (
            <p className="mt-3 text-sm leading-relaxed text-slate-800">{analysis.reason}</p>
          )
        )}
        <p className="mt-3 text-[11px] leading-relaxed text-slate-500">
          {DECISION_NOTE[analysis.decision_source]}
        </p>
      </div>

      {/* 2. Đối chiếu tài khoản */}
      <Section
        icon={GitCompareArrows}
        title="Đối chiếu tài khoản"
        right={<AccountComparisonBadge status={analysis.account_comparison} />}
      >
        <div className="mt-3 grid grid-cols-[1fr_auto_1fr] items-center gap-2 rounded-lg bg-slate-50 p-2.5 text-xs">
          <div className="min-w-0">
            <div className="text-slate-500">Tài khoản gửi ban đầu</div>
            <div className="mt-0.5 break-all font-mono font-semibold text-slate-800">
              {analysis.ledger.sender_account || "—"}
            </div>
          </div>
          <CompareIcon className="h-5 w-5 text-slate-400" aria-label={analysis.account_comparison} />
          <div className="min-w-0 text-right">
            <div className="text-slate-500">Tài khoản yêu cầu nhận lại</div>
            <div className="mt-0.5 break-all font-mono font-semibold text-slate-800">
              {analysis.ledger.requested_return_account || "—"}
            </div>
          </div>
        </div>
        <p className="mt-2 text-[11px] text-slate-500">
          So sánh dữ liệu được cung cấp; không xác minh ngân hàng. Số bị che không được suy đoán.
        </p>
      </Section>

      {/* 3. Tín hiệu tìm thấy */}
      <Section
        icon={FileSearch}
        title="Tín hiệu tìm thấy"
        right={
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
            {analysis.evidence.length}
          </span>
        }
      >
        {analysis.evidence.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            Chưa có đoạn bằng chứng đủ mạnh trong bộ tín hiệu hiện tại.
          </p>
        ) : (
          <ol className="mt-3 space-y-2 border-l-2 border-slate-200 pl-3">
            {analysis.evidence.map((ev, idx) => {
              const clickable = Boolean(onSelectTurn) && !stale;
              const Tag = clickable ? "button" : "div";
              return (
              <li key={`${ev.turn_id}-${idx}`} className="text-xs">
                <Tag
                  {...(clickable
                    ? {
                        type: "button" as const,
                        onClick: () => onSelectTurn?.(ev.turn_id),
                        title: "Xem tin nhắn này trong hội thoại",
                      }
                    : {})}
                  className={`block w-full rounded-md text-left ${clickable ? "-m-1 p-1 hover:bg-slate-50" : ""}`}
                >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono font-semibold text-accent">
                    Lượt {ev.turn_id} · {ev.speaker}
                  </span>
                  {ev.signal && (
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        ev.severity === "high"
                          ? "bg-red-100 text-red-700"
                          : ev.severity === "medium"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-accent-soft text-accent"
                      }`}
                    >
                      {ev.signal}
                    </span>
                  )}
                </div>
                <blockquote className="mt-1 rounded-md bg-slate-50 px-2.5 py-1.5 italic text-slate-700">
                  “{ev.quote}”
                </blockquote>
                </Tag>
              </li>
              );
            })}
          </ol>
        )}
      </Section>

      {/* 4. Cần làm rõ */}
      <Section icon={HelpCircle} title="Cần làm rõ">
        {analysis.missing_items.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            Bộ kiểm tra hiện tại không ghi nhận mục nào còn thiếu.
          </p>
        ) : (
          <ul className="mt-2.5 space-y-2 text-xs text-slate-700">
            {analysis.missing_items.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-slate-800">{item.text}</p>
                  {item.question !== item.text && (
                    <p className="mt-0.5 text-slate-500">{item.question}</p>
                  )}
                </div>
                {item.can_provide && onProvide && (
                  <button type="button" onClick={() => onProvide(item.code)} className="btn-secondary shrink-0 px-2 py-1 text-[11px]">
                    Bổ sung
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>

      {/* 5. Thông tin đã ghi nhận và nguồn */}
      <details className="group rounded-xl border border-slate-200 bg-panel p-4 shadow-xs">
        <summary className="flex cursor-pointer list-none items-center gap-2 text-sm font-semibold text-slate-800 [&::-webkit-details-marker]:hidden">
          <TableProperties className="h-4 w-4 text-accent" />
          Thông tin đã ghi nhận và nguồn
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
            {analysis.ledger_entries.length}
          </span>
          <ChevronDown className="ml-auto size-4 text-slate-400 transition-transform group-open:rotate-180" />
        </summary>
        {analysis.ledger_entries.length === 0 ? (
          <p className="mt-2.5 text-xs text-slate-500">Chưa có thông tin tài khoản để lưu.</p>
        ) : (
          <div className="mt-2.5 overflow-hidden rounded-lg border border-slate-100">
            <table className="w-full table-fixed text-left text-xs">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="w-[38%] px-2.5 py-2 font-medium">Thông tin</th>
                  <th className="w-[30%] px-2.5 py-2 font-medium">Giá trị</th>
                  <th className="px-2.5 py-2 font-medium">Nguồn · Lượt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analysis.ledger_entries.map((row, idx) => (
                  <tr key={idx} className="bg-panel align-top">
                    <td className="px-2.5 py-2 text-slate-700">
                      {row.label}
                      <div className="mt-0.5 text-[10px] leading-snug text-slate-400">{row.status}</div>
                    </td>
                    <td className="truncate px-2.5 py-2 font-mono font-medium text-slate-800" title={row.value ?? ""}>
                      {row.value ?? "—"}
                    </td>
                    <td className="px-2.5 py-2 text-slate-600">
                      {row.source_label}
                      {row.turn != null && (
                        <div className="mt-0.5 font-mono text-[10px] text-slate-400">Lượt {row.turn}</div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </details>

      {/* 6. Chi tiết mô hình */}
      <details className="group rounded-xl border border-slate-200 bg-panel p-4 shadow-xs">
        <summary className="flex cursor-pointer list-none items-center gap-2 text-sm font-semibold text-slate-800 [&::-webkit-details-marker]:hidden">
          <BarChart3 className="h-4 w-4 text-accent" />
          Chi tiết mô hình
          <ChevronDown className="ml-auto size-4 text-slate-400 transition-transform group-open:rotate-180" />
        </summary>
        {analysis.has_scores ? (
          <>
            <div className="mt-3 space-y-2.5">
              {PROB_ORDER.map((lbl) => {
                const score = analysis.probabilities[lbl] ?? 0;
                const barStyle = getRiskStyle(lbl);
                return (
                  <div key={lbl}>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700">{lbl}</span>
                      <span className="font-mono font-semibold text-slate-800">
                        {score.toFixed(2)}
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${barStyle.bar}`}
                        style={{ width: `${Math.round(score * 100)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
            <p className="mt-3 text-[11px] text-slate-500">
              Điểm phân loại chưa được hiệu chỉnh thành xác suất lừa đảo ngoài thực tế.
            </p>
          </>
        ) : (
          <p className="mt-2.5 text-xs text-slate-500">
            Phương pháp đang chọn dựa trên luật nên không có điểm mô hình. Chọn “TurnGuard” để xem
            điểm.
          </p>
        )}
        {analysis.explanation_scope && (
          <p className="mt-2 text-[11px] text-slate-500">{analysis.explanation_scope}</p>
        )}
      </details>
    </div>
  );
}
