import type { AnalysisMethod } from "@/types/turnguard";

export const MOCK_METHODS: AnalysisMethod[] = [
  {
    id: "hybrid_turnguard",
    name: "TurnGuard Hybrid (Quy tắc + Ngữ cảnh)",
    description:
      "Kết hợp đối chiếu sổ cái tài khoản, phát hiện tín hiệu lừa đảo theo lượt và mô hình xác suất ngữ cảnh.",
    badge: "Khuyên dùng",
  },
  {
    id: "rule_ledger",
    name: "Rule-Based Ledger Guard",
    description:
      "Ưu tiên kiểm tra cứng đối chiếu số tài khoản gửi/nhận, liên kết lạ và mẫu câu đe dọa.",
    badge: "Nhanh",
  },
  {
    id: "semantic_sequence",
    name: "Semantic Sequence Scorer",
    description:
      "Đánh giá chuỗi hội thoại theo tiến trình thao túng tâm lý và mức độ nhất quán thông tin qua từng lượt.",
    badge: "Chuyên sâu",
  },
];
