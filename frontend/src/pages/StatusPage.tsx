import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Cpu, Database, Loader2, RefreshCw, Server } from "lucide-react";
import { workspaceApi } from "@/api/workspace";
import type { ModelStatus } from "@/types/workspace";

function Row({ k, v, mono }: { k: string; v: React.ReactNode; mono?: boolean }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-4 gap-y-0.5 py-1.5 text-xs">
      <dt className="text-slate-500">{k}</dt>
      <dd className={`min-w-0 break-all text-right font-medium text-slate-800 ${mono ? "font-mono" : ""}`}>{v ?? "—"}</dd>
    </div>
  );
}

function Ok({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return ok ? (
    <span className="inline-flex items-center gap-1 text-emerald-700"><CheckCircle2 className="size-3.5" /> {yes}</span>
  ) : (
    <span className="inline-flex items-center gap-1 text-amber-700"><AlertTriangle className="size-3.5" /> {no}</span>
  );
}

export function StatusPage() {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setStatus(await workspaceApi.modelStatus());
    } catch (e) {
      setStatus(null);
      setError(e instanceof Error ? e.message : "Không đọc được trạng thái.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="sidebar-label text-accent">Cài đặt và trạng thái</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight">Trạng thái hệ thống</h1>
          <p className="mt-2 text-sm text-slate-500">Backend, mô hình đang dùng, hàng đợi phân tích và nơi lưu dữ liệu.</p>
        </div>
        <button type="button" className="btn-secondary" onClick={() => void load()} disabled={loading}>
          {loading ? <Loader2 className="size-3.5 animate-spin" /> : <RefreshCw className="size-3.5" />} Kiểm tra lại
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <p className="font-semibold">Không kết nối được backend</p>
          <p className="mt-1">{error}</p>
          <p className="mt-2 text-xs">Chạy lại bằng <code className="font-mono">bash run_web.sh</code> rồi bấm “Kiểm tra lại”.</p>
        </div>
      )}

      {status && (
        <div className="grid gap-4 @min-[760px]:grid-cols-3">
          <section className="rounded-xl border border-slate-200 bg-panel p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><Server className="size-4 text-accent" /> Backend</h2>
            <dl className="mt-2 divide-y divide-slate-100">
              <Row k="Trạng thái" v={<Ok ok yes="Đang chạy" no="" />} />
              <Row k="Python" v={status.python} mono />
              <Row k="Hàng đợi" v={`${status.queue.pending}/${status.queue.max} tác vụ`} />
              <Row k="Tác vụ đang chạy" v={status.queue.running ?? "Không"} mono />
            </dl>
          </section>

          <section className="rounded-xl border border-slate-200 bg-panel p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><Cpu className="size-4 text-accent" /> Mô hình</h2>
            <dl className="mt-2 divide-y divide-slate-100">
              <Row k="Gói phân loại" v={<Ok ok={status.model_loaded} yes="Đã nạp" no="Chưa nạp" />} />
              <Row k="Tệp" v={status.model_file} mono />
              <Row k="Mã phiên bản" v={status.model_fingerprint} mono />
              <Row k="Cập nhật" v={status.model_updated_at} />
              <Row k="Thời gian nạp" v={status.load_seconds != null ? `${status.load_seconds}s` : null} />
              <Row k="Encoder E5" v={<Ok ok={status.encoder_ready} yes="Sẵn sàng" no={status.encoder_present ? "Chưa khởi động" : "Thiếu thư mục"} />} />
              <Row k="Mặc định" v={status.default_method} mono />
              <Row k="Phương pháp" v={status.available_methods.join(", ")} mono />
            </dl>
            {(status.load_error || status.encoder_error) && (
              <p className="mt-2 rounded-lg bg-amber-50 p-2 text-[11px] text-amber-900">
                {status.load_error ?? status.encoder_error}. Kết quả lúc này chỉ dùng bộ kiểm tra theo luật và được ghi rõ như vậy.
              </p>
            )}
          </section>

          <section className="rounded-xl border border-slate-200 bg-panel p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold"><Database className="size-4 text-accent" /> Lưu trữ</h2>
            <dl className="mt-2 divide-y divide-slate-100">
              <Row k="Cơ sở dữ liệu" v={`${status.storage.engine} · schema v${status.storage.schema_version}`} />
              <Row k="Vị trí" v={status.storage.path} mono />
              <Row k="Phiên" v={status.storage.conversations} />
              <Row k="Tin nhắn" v={status.storage.messages} />
              <Row k="Lần phân tích" v={status.storage.analyses} />
            </dl>
            <p className="mt-2 text-[11px] text-slate-500">
              Dữ liệu chỉ lưu trên máy chạy ứng dụng và không tự đưa vào tập huấn luyện. Xuất từng phiên bằng nút “Xuất JSON”.
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
