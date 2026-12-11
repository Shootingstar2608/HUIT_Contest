import { useState, type KeyboardEvent, type PointerEvent } from "react";
import {
  Activity,
  ChevronDown,
  CircleHelp,
  House,
  Menu,
  MessagesSquare,
  Moon,
  Play,
  Sun,
  X,
} from "lucide-react";
import type { AnalysisMethod, AppPage } from "@/types/turnguard";

export type Theme = "light" | "dark";

export const SIDEBAR_WIDTH = { min: 220, max: 420, default: 272 };

const clampWidth = (value: number) =>
  Math.round(Math.min(SIDEBAR_WIDTH.max, Math.max(SIDEBAR_WIDTH.min, value)));

const PAGES = {
  home: { label: "Trang chủ", icon: House },
  workspace: { label: "Phân tích hội thoại", icon: MessagesSquare },
  replay: { label: "Tình huống mẫu", icon: Play },
  "how-it-works": { label: "Cách hoạt động", icon: CircleHelp },
  status: { label: "Trạng thái hệ thống", icon: Activity },
} satisfies Record<AppPage, { label: string; icon: typeof House }>;

const PAGE_ORDER: AppPage[] = ["home", "workspace", "replay", "how-it-works", "status"];
const THEMES = [
  { id: "light", label: "Sáng", icon: Sun },
  { id: "dark", label: "Tối", icon: Moon },
] as const;

interface SidebarProps {
  currentPage: AppPage;
  onNavigate: (page: AppPage) => void;
  methods: AnalysisMethod[];
  selectedMethod: string;
  onSelectMethod: (methodId: string) => void;
  theme: Theme;
  onSelectTheme: (theme: Theme) => void;
  width: number;
  onResize: (width: number) => void;
}

export function Sidebar({
  currentPage,
  onNavigate,
  methods,
  selectedMethod,
  onSelectMethod,
  theme,
  onSelectTheme,
  width,
  onResize,
}: SidebarProps) {
  const [expanded, setExpanded] = useState(false);
  const [resizing, setResizing] = useState(false);

  function navigate(page: AppPage) {
    onNavigate(page);
    setExpanded(false);
  }

  function startResize(event: PointerEvent<HTMLDivElement>) {
    event.preventDefault();
    const handle = event.currentTarget;
    const startX = event.clientX;
    const startWidth = width;
    handle.setPointerCapture(event.pointerId);
    setResizing(true);
    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";

    const onMove = (move: globalThis.PointerEvent) =>
      onResize(clampWidth(startWidth + move.clientX - startX));
    const onEnd = () => {
      setResizing(false);
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
      handle.removeEventListener("pointermove", onMove);
      handle.removeEventListener("pointerup", onEnd);
      handle.removeEventListener("pointercancel", onEnd);
    };
    handle.addEventListener("pointermove", onMove);
    handle.addEventListener("pointerup", onEnd);
    handle.addEventListener("pointercancel", onEnd);
  }

  function resizeWithKeyboard(event: KeyboardEvent<HTMLDivElement>) {
    const next = {
      ArrowLeft: width - 16,
      ArrowRight: width + 16,
      Home: SIDEBAR_WIDTH.min,
      End: SIDEBAR_WIDTH.max,
    }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    onResize(clampWidth(next));
  }

  return (
    <aside
      aria-label="Điều hướng và cài đặt"
      className="z-10 border-b border-slate-200 bg-sidebar lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:border-r lg:border-b-0"
    >
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="Kéo để đổi độ rộng thanh bên"
        aria-valuemin={SIDEBAR_WIDTH.min}
        aria-valuemax={SIDEBAR_WIDTH.max}
        aria-valuenow={width}
        tabIndex={0}
        title="Kéo để đổi độ rộng · Nhấp đúp để đặt lại"
        onPointerDown={startResize}
        onKeyDown={resizeWithKeyboard}
        onDoubleClick={() => onResize(SIDEBAR_WIDTH.default)}
        className="group absolute inset-y-0 -right-1.5 z-20 hidden w-3 cursor-col-resize touch-none lg:block"
      >
        <span
          className={`absolute inset-y-0 left-1/2 w-0.5 -translate-x-1/2 transition-colors ${
            resizing
              ? "bg-accent"
              : "bg-transparent group-hover:bg-accent-line group-focus-visible:bg-accent"
          }`}
        />
      </div>

      <div className="flex h-[68px] shrink-0 items-center justify-between gap-3 px-5 lg:h-[78px] lg:px-6">
        <button
          type="button"
          onClick={() => navigate("home")}
          aria-label="TurnGuard – Trang chủ"
          className="rounded-lg"
        >
          <img
            src={`${import.meta.env.BASE_URL}${theme === "dark" ? "logo-dark.png" : "logo-light.png"}`}
            alt="TurnGuard"
            width={800}
            height={255}
            className="h-11 w-auto lg:h-12"
          />
        </button>
        <button
          type="button"
          onClick={() => setExpanded((open) => !open)}
          aria-controls="sidebar-controls"
          aria-expanded={expanded}
          aria-label={expanded ? "Đóng điều hướng và cài đặt" : "Mở điều hướng và cài đặt"}
          className="grid size-10 place-items-center rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 lg:hidden"
        >
          {expanded ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      <div
        id="sidebar-controls"
        className={`${expanded ? "flex" : "hidden"} flex-1 flex-col border-t border-slate-200 px-5 pt-5 pb-5 lg:flex lg:min-h-0 lg:overflow-y-auto`}
      >
        <nav aria-label="Điều hướng chính">
          <ul className="space-y-1">
            {PAGE_ORDER.map((page) => {
              const { label, icon: Icon } = PAGES[page];
              const active = page === currentPage;
              return (
                <li key={page}>
                  <button
                    type="button"
                    onClick={() => navigate(page)}
                    aria-current={active ? "page" : undefined}
                    className={`flex w-full items-center gap-3 rounded-lg border px-2.5 py-2.5 text-left text-[13px] font-semibold transition-colors ${
                      active
                        ? "border-accent-line bg-accent-soft text-accent"
                        : "border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`}
                  >
                    <Icon className="size-[17px] shrink-0" aria-hidden="true" />
                    {label}
                    {active && (
                      <span className="ml-auto size-1.5 shrink-0 rounded-full bg-accent" />
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <section aria-label="Cài đặt" className="mt-6 border-t border-slate-200 px-1 pt-5">
          <label htmlFor="method-select" className="block text-xs font-semibold text-slate-700">
            Lựa chọn phương pháp phân tích
          </label>
          <div className="relative mt-2">
            <select
              id="method-select"
              value={methods.length ? selectedMethod : ""}
              onChange={(event) => onSelectMethod(event.target.value)}
              disabled={!methods.length}
              className="w-full appearance-none truncate rounded-lg border border-slate-200 bg-workspace py-2.5 pr-8 pl-3 text-xs font-medium text-slate-800 hover:border-slate-300 disabled:opacity-60"
            >
              {!methods.length && <option value="">Chưa có phương pháp</option>}
              {methods.map((method) => (
                <option key={method.id} value={method.id}>
                  {method.name}
                </option>
              ))}
            </select>
            <ChevronDown
              className="pointer-events-none absolute top-1/2 right-2.5 size-4 -translate-y-1/2 text-slate-500"
              aria-hidden="true"
            />
          </div>

          <fieldset className="mt-5">
            <legend className="text-xs font-semibold text-slate-700">Lựa chọn giao diện</legend>
            <div className="mt-2 grid grid-cols-2 gap-1 rounded-lg border border-slate-200 bg-workspace p-1">
              {THEMES.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => onSelectTheme(id)}
                  aria-pressed={theme === id}
                  className={`flex items-center justify-center gap-2 rounded-md px-2 py-2 text-xs font-semibold transition-colors ${
                    theme === id
                      ? "bg-accent-soft text-accent ring-1 ring-accent-line"
                      : "text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                  }`}
                >
                  <Icon className="size-4" aria-hidden="true" />
                  {label}
                </button>
              ))}
            </div>
          </fieldset>
        </section>
      </div>
    </aside>
  );
}
