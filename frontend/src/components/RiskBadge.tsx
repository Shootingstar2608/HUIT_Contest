import { AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert, ShieldQuestion } from "lucide-react";
import type { AccountComparison, RiskLabel } from "@/types/turnguard";

export function getRiskStyle(label: RiskLabel) {
  switch (label) {
    case "Rủi ro cao":
      return {
        bg: "bg-red-50",
        text: "text-red-700",
        border: "border-red-200",
        bar: "bg-red-500",
        Icon: ShieldAlert,
      };
    case "Cần xác minh thêm":
      return {
        bg: "bg-amber-50",
        text: "text-amber-800",
        border: "border-amber-200",
        bar: "bg-amber-500",
        Icon: AlertTriangle,
      };
    case "Chưa đủ bằng chứng":
    default:
      return {
        bg: "bg-slate-100",
        text: "text-slate-700",
        border: "border-slate-200",
        bar: "bg-slate-500",
        Icon: ShieldQuestion,
      };
  }
}

export function RiskBadge({ label, size }: { label: RiskLabel; size: "sm" | "lg" }) {
  const style = getRiskStyle(label);
  const Icon = style.Icon;
  const sizeClasses =
    size === "sm" ? "px-2 py-0.5 text-xs gap-1" : "px-3.5 py-1.5 text-sm font-semibold gap-2";

  return (
    <span
      className={`inline-flex items-center rounded-full border font-medium ${style.bg} ${style.text} ${style.border} ${sizeClasses}`}
    >
      <Icon className={size === "lg" ? "h-4 w-4" : "h-3.5 w-3.5"} />
      <span>{label}</span>
    </span>
  );
}

export function AccountComparisonBadge({ status }: { status: AccountComparison }) {
  if (status === "Trùng") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
        <CheckCircle2 className="h-3.5 w-3.5" />
        Trùng
      </span>
    );
  }
  if (status === "Khác") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700">
        <AlertTriangle className="h-3.5 w-3.5" />
        Khác
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600">
      <HelpCircle className="h-3.5 w-3.5" />
      Chưa rõ
    </span>
  );
}
