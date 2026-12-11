import {
  Activity,
  ArrowRight,
  Flag,
  GitCompareArrows,
  MessageSquare,
  MessagesSquare,
  ScanSearch,
} from "lucide-react";
import { RiskBadge, getRiskStyle } from "@/components/RiskBadge";
import type { AppPage, RiskLabel } from "@/types/turnguard";

const RISK_LEVELS: { label: RiskLabel; title: string; description: string }[] = [
  {
    label: "Chưa đủ bằng chứng",
    title: "Thông tin còn sơ bộ",
    description:
      "Hội thoại mới bắt đầu hoặc chưa có thông tin cụ thể về giao dịch hay yêu cầu hoàn tiền.",
  },
  {
    label: "Cần xác minh thêm",
    title: "Kiểm tra qua ngân hàng",
    description:
      "Đã có yêu cầu hoàn tiền, nhưng vẫn cần đối chiếu sao kê và xác minh qua kênh chính thức.",
  },
  {
    label: "Rủi ro cao",
    title: "Dấu hiệu đáng ngờ",
    description:
      "Yêu cầu hoàn tiền sang tài khoản khác, thúc ép chuyển ngay hoặc gửi đường dẫn lạ.",
  },
];

const SAMPLE_TURNS = [
  {
    icon: MessageSquare,
    tone: "base",
    title: "Thông báo chuyển nhầm",
    note: "Ghi nhận yêu cầu hoàn tiền",
    turn: "01",
  },
  {
    icon: GitCompareArrows,
    tone: "check",
    title: "Đối chiếu thông tin",
    note: "Kiểm tra tài khoản ban đầu",
    turn: "02",
  },
  {
    icon: Flag,
    tone: "risk",
    title: "Yêu cầu hoàn sang tài khoản khác",
    note: "Phát hiện dấu hiệu rủi ro",
    turn: "03",
  },
] as const;

const SIGNAL_TONES = {
  base: "border-slate-200 bg-slate-100 text-slate-600",
  check: "border-amber-200 bg-amber-50 text-amber-800",
  risk: "border-red-200 bg-red-50 text-red-700",
};

function AnalysisPreview() {
  return (
    <div className="relative w-full self-center rounded-2xl border border-slate-200 bg-panel/90 shadow-[0_12px_36px_#05121f20]">
      <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-4 py-3.5">
        <span className="flex items-center gap-2 text-xs font-semibold text-slate-800">
          <Activity className="size-4 shrink-0 text-accent" aria-hidden="true" />
          Diễn tiến hội thoại
        </span>
        <span className="shrink-0 text-[10px] font-medium text-slate-500">Ví dụ minh họa</span>
      </div>
      <ol className="space-y-3 px-4 py-4">
        {SAMPLE_TURNS.map(({ icon: Icon, tone, title, note, turn }) => (
          <li key={turn} className="flex items-center gap-3">
            <span
              className={`grid size-8 shrink-0 place-items-center rounded-lg border ${SIGNAL_TONES[tone]}`}
            >
              <Icon className="size-4" aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-xs leading-snug font-semibold text-slate-800">{title}</p>
              <p className="mt-0.5 text-[11px] text-slate-500">{note}</p>
            </div>
            <span
              className="font-mono text-[10px] text-slate-400"
              aria-label={`Lượt ${Number(turn)}`}
            >
              {turn}
            </span>
          </li>
        ))}
      </ol>
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-b-2xl border-t border-slate-200 bg-workspace/50 px-4 py-3">
        <span className="text-[11px] font-medium text-slate-500">Đánh giá ở lượt 03</span>
        <RiskBadge label="Rủi ro cao" size="sm" />
      </div>
    </div>
  );
}

export function HomePage({
  onNavigate,
  scenarioCount,
}: {
  onNavigate: (page: AppPage) => void;
  scenarioCount: number;
}) {
  return (
    <div className="space-y-9">
      <section className="overview-hero relative isolate grid gap-8 overflow-hidden rounded-[22px] border border-slate-200 p-5 sm:p-8 @min-[760px]:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] @min-[940px]:gap-11 @min-[940px]:p-10">
        <div
          className="signal-grid pointer-events-none absolute inset-0 -z-10"
          aria-hidden="true"
        />
        <div className="self-center">
          <p className="flex items-center gap-2 text-[10px] leading-relaxed font-semibold tracking-[0.12em] text-accent uppercase sm:text-[11px]">
            <ScanSearch className="size-4 shrink-0" aria-hidden="true" />
            Phân tích hội thoại theo từng lượt
          </p>
          <h1 className="mt-5 text-[clamp(2rem,4.5cqw,3.6rem)] leading-[1.13] font-bold tracking-[-0.045em] text-slate-900">
            Nhận ra dấu hiệu.
            <br />
            <span className="text-accent">Đúng lúc.</span>
          </h1>
          <p className="mt-4 max-w-[48ch] text-sm leading-relaxed text-slate-600 sm:text-[15px]">
            Theo dõi một cuộc hội thoại “chuyển nhầm tiền” qua từng tin nhắn để biết điều gì đã rõ
            và điều gì còn cần xác minh.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => onNavigate("workspace")}
              className="inline-flex items-center gap-2 rounded-lg bg-action px-3.5 py-2.5 text-xs font-semibold text-action-ink transition-colors hover:bg-action-hover sm:text-sm"
            >
              <MessagesSquare className="size-4" aria-hidden="true" />
              Phân tích hội thoại
            </button>
            <button
              type="button"
              onClick={() => onNavigate("replay")}
              className="inline-flex items-center gap-2 rounded-lg px-2 py-2.5 text-xs font-semibold text-slate-600 transition-colors hover:text-accent sm:text-sm"
            >
              {scenarioCount ? `Xem ${scenarioCount} tình huống mẫu` : "Xem tình huống mẫu"}
              <ArrowRight className="size-4 text-accent" aria-hidden="true" />
            </button>
          </div>
        </div>
        <AnalysisPreview />
      </section>

      <section aria-labelledby="risk-levels">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="sidebar-label">Đọc kết quả</p>
            <h2 id="risk-levels" className="mt-1.5 text-xl font-bold tracking-tight sm:text-2xl">
              Ba mức đánh giá rủi ro
            </h2>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-500">
              Mức đánh giá có thể thay đổi khi hội thoại có thêm thông tin.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("how-it-works")}
            className="inline-flex items-center gap-1.5 rounded-md pb-0.5 text-xs font-semibold text-accent hover:underline"
          >
            Cách hoạt động <ArrowRight className="size-3.5" aria-hidden="true" />
          </button>
        </div>

        <div className="mt-4 grid gap-3 @min-[645px]:grid-cols-3">
          {RISK_LEVELS.map(({ label, title, description }, index) => {
            const { Icon, bg, border, text } = getRiskStyle(label);
            return (
              <article
                key={label}
                className="rounded-xl border border-slate-200 bg-panel p-4 sm:p-5"
              >
                <div className="flex items-center justify-between">
                  <span
                    className={`grid size-9 place-items-center rounded-lg border ${bg} ${border} ${text}`}
                  >
                    <Icon className="size-[18px]" aria-hidden="true" />
                  </span>
                  <span className="font-mono text-[11px] text-slate-500">0{index + 1}</span>
                </div>
                <h3 className={`mt-3.5 text-xs font-semibold ${text}`}>{label}</h3>
                <p className="mt-1.5 text-sm font-semibold text-slate-900">{title}</p>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-500">{description}</p>
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}
