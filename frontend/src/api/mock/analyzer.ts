import type {
  AccountComparison,
  AnalyzeRequest,
  AnalyzeResponse as FullAnalyzeResponse,
  EvidenceItem,
  LedgerInfo,
  RiskLabel,
  RiskProbabilities,
} from "@/types/turnguard";

// Dữ liệu giả chỉ sinh các trường cơ bản; client.ts bổ sung phần còn lại (normalizeAnalysis).
type AnalyzeResponse = Omit<
  FullAnalyzeResponse,
  "evidence_label" | "models_disagree" | "decision_source" | "has_scores" | "ledger_entries" | "missing_items" | "explanation_scope"
>;
interface TracePoint {
  turn_id: number;
  speaker: FullAnalyzeResponse["evidence"][number]["speaker"];
  analysis: AnalyzeResponse;
}
interface AnalyzeTraceResponse {
  method: string;
  turns: TracePoint[];
}

const ACCOUNT_REGEX = /\b\d{8,16}\b/g;
const AMOUNT_REGEX = /(\d{1,3}(?:[.,]\d{3})+|\d+\s*(?:triệu|tr|nghìn|k))\s*(?:đ|đồng|vnd)?/i;
const URL_REGEX =
  /(https?:\/\/[^\s]+|bit\.ly\/[^\s]+|tinyurl\.com\/[^\s]+|[a-z0-9-]+\.(?:xyz|top|vip|click|online|info)[^\s]*)/i;
const BANK_REGEX =
  /\b(Vietcombank|VCB|Techcombank|TCB|BIDV|VietinBank|MB|MBBank|ACB|VPBank|TPBank|Sacombank|Agribank|HDBank|VIB|OCB|MSB|SHB|Eximbank|Momo|ZaloPay)\b/i;

const HIGH_RISK_KEYWORDS: Array<{ pattern: RegExp; signal: string }> = [
  {
    pattern:
      /(tài khoản khác|stk khác|chuyển (?:lại )?(?:qua|sang|vào) (?:tk|tài khoản|số)|nhờ chuyển hộ|tài khoản (?:vợ|chồng|bạn|em|anh|công ty|kế toán)|không dùng stk cũ)/i,
    signal: "Yêu cầu hoàn tiền sang tài khoản khác tài khoản gốc",
  },
  {
    pattern:
      /(công an|cảnh sát|tòa án|viện kiểm sát|thuế|phong tỏa|khởi tố|bắt giữ|phạt tù|chiếm đoạt tài sản)/i,
    signal: "Đe dọa pháp lý hoặc giả danh cơ quan chức năng",
  },
  {
    pattern:
      /(bấm vào link|nhấn link|truy cập|đăng nhập|mã otp|otp|mật khẩu|xác nhận qua web|tải app)/i,
    signal: "Dẫn dụ liên kết lạ hoặc thu thập OTP/thông tin đăng nhập",
  },
  {
    pattern:
      /(chuyển ngay|gấp lắm|trong 15 phút|trong 30 phút|nếu không sẽ|đừng ra ngân hàng|khỏi cần báo ngân hàng|giải ngân|tiền vay)/i,
    signal: "Tạo áp lực thời gian hoặc né tránh quy trình ngân hàng",
  },
];

const VERIFY_KEYWORDS: Array<{ pattern: RegExp; signal: string }> = [
  {
    pattern: /(chuyển nhầm|gửi nhầm|nhầm số|hoàn lại|trả lại|xin lại tiền)/i,
    signal: "Đề nghị hoàn trả giao dịch chuyển nhầm",
  },
  {
    pattern: /(biên lai|sao kê|mã giao dịch|ảnh chụp|ra ngân hàng|tra soát|chi nhánh)/i,
    signal: "Trao đổi chứng từ hoặc quy trình tra soát ngân hàng",
  },
  {
    pattern: /(nước ngoài|đang bận|đang đi công tác|mất thẻ|khóa tài khoản)/i,
    signal: "Lý do bất thường cần xác minh thêm qua ngân hàng",
  },
];

function extractAccountNumbers(text: string): string[] {
  return text.match(ACCOUNT_REGEX) ?? [];
}

function normalizeAccount(acc?: string | null): string | null {
  if (!acc) return null;
  const cleaned = acc.replace(/\s+/g, "").trim();
  return cleaned.length >= 6 ? cleaned : null;
}

export function mockAnalyzeConversation(req: AnalyzeRequest): AnalyzeResponse {
  const { history, transaction_events, method } = req;

  const initialSenderEvent = transaction_events.find((e) => e.sender_account);
  const senderAccount = normalizeAccount(initialSenderEvent?.sender_account);
  const initialBank = initialSenderEvent?.sender_bank ?? null;
  const initialAmount =
    initialSenderEvent?.amount != null
      ? `${initialSenderEvent.amount.toLocaleString("vi-VN")} đ`
      : null;

  let requestedReturnAccount: string | null = null;
  // The recipient's own account often appears when the contact confirms who they reached.
  const receiverAccount = normalizeAccount(initialSenderEvent?.receiver_account);
  let bankName: string | null = initialBank;
  let amount: string | null = initialAmount;
  let transactionRef: string | null = initialSenderEvent?.reference_code ?? null;
  let claimedReason: string | null = null;
  let urgencyOrThreat: string | null = null;
  let offChannelLink: string | null = null;

  const evidence: EvidenceItem[] = [];
  let highRiskHits = 0;
  let verifyHits = 0;

  for (const turn of history) {
    const text = turn.text.trim();
    if (!text) continue;

    const foundAccounts = extractAccountNumbers(text);
    const foundBank = text.match(BANK_REGEX)?.[1];
    const foundAmount = text.match(AMOUNT_REGEX)?.[0];
    const foundUrl = text.match(URL_REGEX)?.[0];

    if (foundBank && !bankName) bankName = foundBank;
    if (foundAmount && !amount) amount = foundAmount;
    if (foundUrl) {
      offChannelLink = foundUrl;
      highRiskHits += 2;
    }

    if (turn.speaker === "Người liên hệ" && foundAccounts.length > 0) {
      const candidate = foundAccounts
        .map(normalizeAccount)
        .filter((acc) => acc && acc !== receiverAccount)
        .at(-1);
      if (candidate) {
        requestedReturnAccount = candidate;
      }
    }

    let matchedTurn = false;
    for (const rule of HIGH_RISK_KEYWORDS) {
      if (rule.pattern.test(text)) {
        highRiskHits += 1;
        if (/công an|phong tỏa|khởi tố|chuyển ngay|gấp|nếu không/i.test(text)) {
          urgencyOrThreat = rule.signal;
        }
        if (/chuyển nhầm|giải ngân|kế toán|thuế/i.test(text) && !claimedReason) {
          claimedReason = text.slice(0, 72) + (text.length > 72 ? "..." : "");
        }
        evidence.push({
          turn_id: turn.turn_id,
          speaker: turn.speaker,
          quote: text,
          signal: rule.signal,
          severity: "high",
        });
        matchedTurn = true;
        break;
      }
    }

    if (!matchedTurn) {
      for (const rule of VERIFY_KEYWORDS) {
        if (rule.pattern.test(text)) {
          verifyHits += 1;
          if (!claimedReason && /chuyển nhầm|gửi nhầm/i.test(text)) {
            claimedReason = "Khai báo chuyển nhầm tiền";
          }
          evidence.push({
            turn_id: turn.turn_id,
            speaker: turn.speaker,
            quote: text,
            signal: rule.signal,
            severity: "medium",
          });
          matchedTurn = true;
          break;
        }
      }
    }

    if (!matchedTurn && foundAccounts.length > 0 && turn.speaker === "Người liên hệ") {
      evidence.push({
        turn_id: turn.turn_id,
        speaker: turn.speaker,
        quote: text,
        signal: "Cung cấp số tài khoản nhận hoàn tiền",
        severity: "medium",
      });
    }
  }

  let accountComparison: AccountComparison = "Chưa rõ";
  if (senderAccount && requestedReturnAccount) {
    accountComparison = senderAccount === requestedReturnAccount ? "Trùng" : "Khác";
  }

  if (accountComparison === "Khác") {
    highRiskHits += 2;
  }

  // Method sensitivity adjustment
  const methodBoost = method === "rule_ledger" ? 0.04 : method === "semantic_sequence" ? 0.02 : 0;

  let label: RiskLabel = "Chưa đủ bằng chứng";
  let reason =
    "Hội thoại chưa có đủ thông tin giao dịch hoặc yêu cầu hoàn tiền cụ thể để kết luận.";
  let probabilities: RiskProbabilities = {
    "Chưa đủ bằng chứng": 0.78,
    "Cần xác minh thêm": 0.17,
    "Rủi ro cao": 0.05,
  };

  if (history.length === 0) {
    reason = "Chưa có lượt hội thoại nào được ghi nhận.";
  } else if (highRiskHits >= 2 || accountComparison === "Khác" || offChannelLink) {
    label = "Rủi ro cao";
    const pHigh = Math.min(0.96, 0.72 + highRiskHits * 0.05 + methodBoost);
    const pMid = Number(((1 - pHigh) * 0.75).toFixed(2));
    const pLow = Number(Math.max(0.01, 1 - pHigh - pMid).toFixed(2));
    probabilities = {
      "Chưa đủ bằng chứng": pLow,
      "Cần xác minh thêm": pMid,
      "Rủi ro cao": Number(pHigh.toFixed(2)),
    };

    if (accountComparison === "Khác") {
      reason =
        "Số tài khoản yêu cầu hoàn tiền KHÁC với tài khoản đã chuyển đến ban đầu — dấu hiệu điển hình của lừa đảo chuyển nhầm / rửa tiền trung gian.";
    } else if (offChannelLink) {
      reason =
        "Người liên hệ gửi liên kết ngoài kênh ngân hàng hoặc yêu cầu nhập OTP/thông tin bảo mật.";
    } else {
      reason =
        "Xuất hiện dấu hiệu tạo áp lực thời gian, đe dọa pháp lý hoặc né tránh quy trình tra soát chính thức của ngân hàng.";
    }
  } else if (verifyHits >= 1 || highRiskHits >= 1 || accountComparison === "Trùng") {
    label = "Cần xác minh thêm";
    const pMid = Math.min(0.78, 0.56 + verifyHits * 0.06 + methodBoost);
    const pHigh = accountComparison === "Trùng" ? 0.12 : 0.22;
    const pLow = Number(Math.max(0.05, 1 - pMid - pHigh).toFixed(2));
    probabilities = {
      "Chưa đủ bằng chứng": pLow,
      "Cần xác minh thêm": Number(pMid.toFixed(2)),
      "Rủi ro cao": Number(pHigh.toFixed(2)),
    };

    if (accountComparison === "Trùng") {
      reason =
        "Tài khoản yêu cầu hoàn tiền trùng khớp với tài khoản gửi ban đầu, nhưng vẫn cần thực hiện qua lệnh tra soát chính thức của ngân hàng.";
    } else {
      reason =
        "Đã có yêu cầu hoàn tiền hoặc thông tin giao dịch sơ bộ, cần đối chiếu sao kê và xác nhận qua tổng đài/chi nhánh ngân hàng.";
    }
  } else {
    const pLow = Math.max(0.55, 0.82 - history.length * 0.06);
    const pMid = Number(((1 - pLow) * 0.78).toFixed(2));
    const pHigh = Number(Math.max(0.02, 1 - pLow - pMid).toFixed(2));
    probabilities = {
      "Chưa đủ bằng chứng": Number(pLow.toFixed(2)),
      "Cần xác minh thêm": pMid,
      "Rủi ro cao": pHigh,
    };
  }

  const missingInformation: string[] = [];
  if (!senderAccount) {
    missingInformation.push("Số tài khoản gửi ban đầu trên sao kê ngân hàng");
  }
  if (!requestedReturnAccount) {
    missingInformation.push("Số tài khoản người liên hệ yêu cầu hoàn tiền");
  }
  if (!transactionRef) {
    missingInformation.push("Mã giao dịch / mã tra soát ngân hàng");
  }
  if (accountComparison === "Chưa rõ") {
    missingInformation.push("Kết quả đối chiếu tài khoản gửi và tài khoản nhận hoàn");
  }
  if (label !== "Rủi ro cao") {
    missingInformation.push("Xác nhận chính thức từ ngân hàng phát hành giao dịch");
  }

  const ledger: LedgerInfo = {
    sender_account: senderAccount,
    requested_return_account: requestedReturnAccount,
    bank_name: bankName,
    amount,
    transaction_ref: transactionRef,
    claimed_reason: claimedReason,
    urgency_or_threat: urgencyOrThreat,
    off_channel_link: offChannelLink,
  };

  return {
    label,
    reason,
    evidence,
    account_comparison: accountComparison,
    missing_information: missingInformation,
    ledger,
    probabilities,
  };
}

export function mockAnalyzeTrace(req: AnalyzeRequest): AnalyzeTraceResponse {
  const turns: TracePoint[] = [];
  for (let i = 0; i < req.history.length; i++) {
    const slice = req.history.slice(0, i + 1);
    const analysis = mockAnalyzeConversation({
      history: slice,
      transaction_events: req.transaction_events,
      method: req.method,
    });
    const current = req.history[i];
    turns.push({
      turn_id: current.turn_id,
      speaker: current.speaker,
      analysis,
    });
  }
  return {
    method: req.method,
    turns,
  };
}
