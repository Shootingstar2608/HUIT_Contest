import { Cpu, GitCompareArrows, Info, Layers, MessageSquareCode, ShieldAlert } from "lucide-react";
import type { AnalysisMethod } from "@/types/turnguard";

interface HowItWorksPageProps {
  methods: AnalysisMethod[];
}

export function HowItWorksPage({ methods }: HowItWorksPageProps) {
  return (
    <div className="space-y-8">
      <section>
        <p className="sidebar-label text-accent">Quy trình phân tích</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">
          Cách TurnGuard hoạt động
        </h1>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-600">
          Thay vì chỉ chấm điểm một tin nhắn đơn lẻ, TurnGuard phân tích toàn bộ chuỗi hội thoại
          tính đến lượt hiện tại kết hợp với sự kiện giao dịch ban đầu để phát hiện các mẫu lừa đảo
          chuyển nhầm tiền leo thang theo thời gian.
        </p>
      </section>

      <section className="grid gap-4 @min-[500px]:grid-cols-2 @min-[840px]:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-panel p-5 shadow-xs">
          <MessageSquareCode className="h-6 w-6 text-accent" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900">
            1. Thu thập ngữ cảnh theo lượt
          </h2>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
            Mỗi lượt tin nhắn gồm <code className="font-mono">turn_id</code>,{" "}
            <code className="font-mono">speaker</code> và nội dung{" "}
            <code className="font-mono">text</code> được ghép vào lịch sử hội thoại.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-panel p-5 shadow-xs">
          <GitCompareArrows className="h-6 w-6 text-accent" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900">
            2. Đối chiếu sổ cái tài khoản
          </h2>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
            So sánh tài khoản gửi ban đầu trong{" "}
            <code className="font-mono">transaction_events</code> với tài khoản được yêu cầu hoàn
            trả để kết luận <strong>Trùng</strong>, <strong>Khác</strong> hoặc{" "}
            <strong>Chưa rõ</strong>.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-panel p-5 shadow-xs">
          <Layers className="h-6 w-6 text-accent" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900">
            3. Trích xuất bằng chứng & thiếu sót
          </h2>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
            Ghi nhận trích dẫn chính xác theo từng lượt (link lạ, đe dọa pháp lý, ép chuyển gấp) và
            liệt kê thông tin còn thiếu cần làm rõ.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-panel p-5 shadow-xs">
          <ShieldAlert className="h-6 w-6 text-accent" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900">4. Phân loại 3 mức rủi ro</h2>
          <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
            Trả về nhãn cuối cùng, lý do dễ hiểu và điểm mô hình cho 3 mức (khi dùng mô hình AI) để vẽ biểu đồ diễn
            tiến qua từng lượt.
          </p>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-panel p-6 shadow-xs">
        <div className="flex items-center gap-2">
          <Cpu className="h-5 w-5 text-accent" />
          <h2 className="text-base font-semibold text-slate-900">
            Các phương pháp phân tích hỗ trợ
          </h2>
        </div>
        <div className="mt-4 grid gap-4 @min-[690px]:grid-cols-3">
          {methods.map((m) => (
            <div key={m.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-accent">{m.id}</span>
                {m.badge && (
                  <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[10px] font-semibold text-accent">
                    {m.badge}
                  </span>
                )}
              </div>
              <h3 className="mt-2 text-sm font-semibold text-slate-900">{m.name}</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">{m.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-panel p-6 shadow-xs">
        <div className="flex items-center gap-2">
          <Info className="h-5 w-5 text-accent" />
          <h2 className="text-base font-semibold text-slate-900">Đánh giá có thể thay đổi và giới hạn</h2>
        </div>
        <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-600">
          <li>
            Một lời yêu cầu hoàn tiền được đọc cùng thông tin tài khoản và các trao đổi trước đó. Lời
            đính chính có thể làm mức đánh giá hiện tại giảm, nhưng mốc cảnh báo cao đầu tiên vẫn được
            giữ để đo báo nhầm và độ trễ.
          </li>
          <li>
            Mô hình TurnGuard kết hợp TF-IDF, ngữ nghĩa từ encoder E5 đa ngôn ngữ (chạy cục bộ) và 14 đặc
            trưng bằng chứng; Logistic Regression quyết định cả ba mức, luật không ghi đè.
          </li>
          <li>
            Dữ liệu huấn luyện và tình huống mẫu là dữ liệu mô phỏng (synthetic). Hệ thống không xác minh
            danh tính, số dư hay giao dịch với ngân hàng và không kết luận pháp lý.
          </li>
        </ul>
      </section>
    </div>
  );
}
