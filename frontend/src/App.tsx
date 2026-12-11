import { useEffect, useState, type CSSProperties } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import { turnGuardApi } from "@/api/client";
import { Sidebar, SIDEBAR_WIDTH, type Theme } from "@/components/Sidebar";
import { ToastProvider } from "@/components/ui/Toast";
import { navigateTo, useRoute } from "@/lib/router";
import { HomePage } from "@/pages/HomePage";
import { HowItWorksPage } from "@/pages/HowItWorksPage";
import { ReplayPage } from "@/pages/ReplayPage";
import { StatusPage } from "@/pages/StatusPage";
import { WorkspacePage } from "@/pages/WorkspacePage";
import type { AnalysisMethod, AppPage, ScenarioSummary } from "@/types/turnguard";

export default function App() {
  const route = useRoute();
  const currentPage = route.page;
  const [theme, setTheme] = useState<Theme>(() =>
    localStorage.getItem("turnguard.theme") === "light" ? "light" : "dark",
  );
  const [attempt, setAttempt] = useState(0);
  const [connecting, setConnecting] = useState(true);
  const [methods, setMethods] = useState<AnalysisMethod[]>([]);
  const [selectedMethod, setSelectedMethod] = useState<string>("turnguard");
  const [scenarios, setScenarios] = useState<ScenarioSummary[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sidebarWidth, setSidebarWidth] = useState(() => {
    const saved = Number(localStorage.getItem("turnguard.sidebarWidth"));
    return saved >= SIDEBAR_WIDTH.min && saved <= SIDEBAR_WIDTH.max ? saved : SIDEBAR_WIDTH.default;
  });

  useEffect(() => {
    localStorage.setItem("turnguard.sidebarWidth", String(sidebarWidth));
  }, [sidebarWidth]);

  useEffect(() => {
    try {
      localStorage.setItem("turnguard.theme", theme);
    } catch {
      /* bỏ qua */
    }
  }, [theme]);

  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      setConnecting(true);
      try {
        const [methodList, scenarioList] = await Promise.all([
          turnGuardApi.getMethods(),
          turnGuardApi.getScenarios(),
        ]);
        if (cancelled) return;
        setMethods(methodList);
        if (methodList.length > 0) {
          // Thiếu mô hình AI -> mặc định bộ kiểm tra bằng chứng, không lặng lẽ chuyển sang "Từ khóa"
          const fallback = methodList.find((m) => m.id === "evidence") ?? methodList[0];
          setSelectedMethod((prev) => (methodList.some((m) => m.id === prev) ? prev : fallback.id));
        }
        setScenarios(scenarioList);
        setLoadError(null);
        setConnecting(false);
      } catch (err) {
        if (cancelled) return;
        setLoadError(err instanceof Error ? err.message : "Không thể khởi tạo dữ liệu TurnGuard");
        // máy chủ có thể đang nạp mô hình: tự thử lại vài lần
        if (attempt < 20) timer = window.setTimeout(() => setAttempt((a) => a + 1), 2000);
        else setConnecting(false);
      }
    }
    let timer = 0;
    void bootstrap();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [attempt]);

  function navigate(page: AppPage) {
    navigateTo({ page });
    window.scrollTo(0, 0);
  }

  return (
    <div
      data-theme={theme}
      style={{ "--sidebar-w": `${sidebarWidth}px` } as CSSProperties}
      className="min-h-dvh bg-workspace text-slate-900 lg:grid lg:grid-cols-[var(--sidebar-w)_minmax(0,1fr)]"
    >
      <ToastProvider>
      <Sidebar
        currentPage={currentPage}
        onNavigate={navigate}
        methods={methods}
        selectedMethod={selectedMethod}
        onSelectMethod={setSelectedMethod}
        theme={theme}
        onSelectTheme={setTheme}
        width={sidebarWidth}
        onResize={setSidebarWidth}
      />

      <div className="flex min-w-0 flex-col">
        <main className="@container mx-auto w-full max-w-[1440px] flex-1 px-4 pt-6 pb-10 sm:px-8 lg:pt-10 xl:px-10">
          {loadError && (
            <div
              role="alert"
              className="mb-4 flex flex-wrap items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            >
              {connecting && <Loader2 className="size-4 animate-spin" />}
              <span>
                {connecting ? "Đang chờ máy chủ (có thể đang nạp mô hình)… " : ""}
                {loadError}
              </span>
              {!connecting && (
                <button type="button" className="btn-secondary ml-auto" onClick={() => setAttempt(0)}>
                  <RefreshCw className="size-3.5" /> Thử lại
                </button>
              )}
            </div>
          )}

          {currentPage === "home" && (
            <HomePage onNavigate={navigate} scenarioCount={scenarios.length} />
          )}
          {currentPage === "replay" && (
            <ReplayPage scenarios={scenarios} selectedMethod={selectedMethod} />
          )}
          {currentPage === "workspace" && (
            <WorkspacePage
              conversationId={route.conversationId}
              method={selectedMethod}
              methods={methods}
            />
          )}
          {currentPage === "how-it-works" && <HowItWorksPage methods={methods} />}
          {currentPage === "status" && <StatusPage />}
        </main>

        <footer className="border-t border-slate-200 text-xs text-slate-500">
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 px-4 py-4 sm:px-8 xl:px-10">
            <span>
              <strong className="font-semibold text-slate-700">TurnGuard</strong> · Phân tích theo
              từng lượt
            </span>
            <span>Kết quả chỉ hỗ trợ tham khảo</span>
          </div>
        </footer>
      </div>
      </ToastProvider>
    </div>
  );
}
