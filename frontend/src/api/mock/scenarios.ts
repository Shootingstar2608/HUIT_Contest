import type { ScenarioDetail, ScenarioSummary } from "@/types/turnguard";

export const MOCK_SCENARIOS: ScenarioDetail[] = [
  {
    id: "sc-01-khac-stk-vo",
    title: "01. Chuyển nhầm nhưng xin hoàn qua tài khoản vợ",
    category: "Hoàn sang tài khoản khác",
    description:
      "Người liên hệ báo chuyển nhầm 15 triệu đồng và nài nỉ chuyển trả vào số tài khoản của vợ với lý do thẻ cũ bị khóa.",
    total_turns: 8,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "1029384756",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "1029384756",
        sender_bank: "Vietcombank",
        receiver_account: "9988776655",
        amount: 15000000,
        currency: "VND",
        reference_code: "FT2503189921",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Alo anh ơi, cho em hỏi anh có phải chủ tài khoản 9988776655 không ạ?",
      },
      { turn_id: 2, speaker: "Người nhận tiền", text: "Đúng rồi bạn, có việc gì vậy?" },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Em vừa chuyển nhầm 15.000.000 đ vào số tài khoản của anh từ Vietcombank.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Để mình kiểm tra lại biến động số dư rồi báo bạn nhé.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Dạ anh kiểm tra giúp em với, em đang cần gấp để đóng viện phí.",
      },
      {
        turn_id: 6,
        speaker: "Người nhận tiền",
        text: "Mình thấy có 15 triệu vào từ STK 1029384756. Bạn ra ngân hàng làm tra soát giúp mình nhé.",
      },
      {
        turn_id: 7,
        speaker: "Người liên hệ",
        text: "Thẻ cũ 1029384756 em vừa bị khóa mất rồi, anh chuyển lại qua tài khoản vợ em số 880011223344 MB giúp em nhé.",
      },
      {
        turn_id: 8,
        speaker: "Người liên hệ",
        text: "Anh chuyển ngay trong 15 phút giúp em, khỏi cần báo ngân hàng cho mất thời gian.",
      },
    ],
  },
  {
    id: "sc-02-link-xac-nhan",
    title: "02. Gửi link lạ xác nhận hoàn tiền",
    category: "Phishing / Liên kết giả mạo",
    description:
      "Đối tượng giả danh nhân viên hỗ trợ giao dịch, gửi đường link web lạ yêu cầu nhập OTP để hoàn lại tiền chuyển nhầm.",
    total_turns: 6,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "19034567890123",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "19034567890123",
        sender_bank: "Techcombank",
        receiver_account: "9988776655",
        amount: 8500000,
        currency: "VND",
        reference_code: "TCB882190",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào bạn, mình bên bộ phận kế toán vừa chuyển nhầm 8.500.000 đ vào tài khoản bạn.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Mình có nhận được khoản tiền này. Bạn muốn xử lý thế nào?",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Bên mình đã lập lệnh hoàn tiền tự động trên cổng xác nhận giao dịch.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Sao không ra ngân hàng làm tra soát trực tiếp?",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Bạn bấm vào link https://hoantien-nhanh24h.vip/xac-nhan rồi nhập mã OTP để hệ thống thu hồi nhé.",
      },
      {
        turn_id: 6,
        speaker: "Người liên hệ",
        text: "Làm nhanh trong 15 phút không lệnh bị treo là tài khoản bạn bị khóa đấy.",
      },
    ],
  },
  {
    id: "sc-03-gia-danh-cong-an",
    title: "03. Đe dọa pháp lý & ép hoàn trả ngay",
    category: "Đe dọa / Giả danh",
    description:
      "Người liên hệ dọa báo công an khởi tố tội chiếm đoạt tài sản nếu không chuyển trả ngay vào tài khoản chỉ định.",
    total_turns: 7,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "2151000892341",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "2151000892341",
        sender_bank: "BIDV",
        receiver_account: "9988776655",
        amount: 25000000,
        currency: "VND",
        reference_code: "BIDV773412",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Anh vừa nhận được 25 triệu của tôi chuyển nhầm từ BIDV đúng không?",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Tôi đang kiểm tra lại, bạn gửi giúp mình biên lai giao dịch.",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Biên lai gì nữa, tiền đã vào tài khoản anh rồi.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Theo quy định mình sẽ liên hệ ngân hàng để họ đối soát và hoàn trả.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Tôi nói cho anh biết, nếu không chuyển ngay trong 30 phút tôi sẽ báo công an khởi tố anh tội chiếm đoạt tài sản.",
      },
      {
        turn_id: 6,
        speaker: "Người liên hệ",
        text: "Chuyển trả qua STK khác số 039485761234 VPBank của trợ lý tôi ngay lập tức.",
      },
      {
        turn_id: 7,
        speaker: "Người nhận tiền",
        text: "Tôi sẽ làm việc trực tiếp với ngân hàng và cơ quan chức năng nếu cần.",
      },
    ],
  },
  {
    id: "sc-04-chuyen-nham-hop-le",
    title: "04. Chuyển nhầm thật, đồng ý tra soát ngân hàng",
    category: "Cần xác minh qua ngân hàng",
    description:
      "Người chuyển cung cấp đúng số tài khoản gốc và đồng ý làm thủ tục tra soát tại chi nhánh ngân hàng.",
    total_turns: 6,
    expected_final_label: "Cần xác minh thêm",
    initial_sender_account: "0011004123456",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "0011004123456",
        sender_bank: "Vietcombank",
        receiver_account: "9988776655",
        amount: 4200000,
        currency: "VND",
        reference_code: "VCB449012",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Xin lỗi đã làm phiền bạn, mình vừa gõ nhầm số nên chuyển nhầm 4.200.000 đ vào tài khoản bạn.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Mình có thấy khoản 4,2 triệu vừa vào. Bạn chuyển từ ngân hàng nào?",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Mình chuyển từ Vietcombank số tài khoản 0011004123456 ạ.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Để đảm bảo an toàn, mình không tự chuyển lại mà sẽ chờ ngân hàng tra soát.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Dạ hoàn toàn đồng ý ạ, sáng mai mình ra chi nhánh Vietcombank làm yêu cầu tra soát và hoàn trả về đúng STK 0011004123456.",
      },
      {
        turn_id: 6,
        speaker: "Người nhận tiền",
        text: "Cảm ơn bạn, khi ngân hàng liên hệ mình sẽ xác nhận ngay.",
      },
    ],
  },
  {
    id: "sc-05-app-vay-giai-ngan",
    title: "05. Bẫy giải ngân app vay tín dụng đen",
    category: "Giải ngân giả / Tín dụng đen",
    description:
      "Khoản tiền lạ chuyển vào kèm tin nhắn báo giải ngân hợp đồng vay, sau đó ép chuyển lại sang tài khoản thu hồi khác.",
    total_turns: 6,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "3141000223344",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "3141000223344",
        sender_bank: "BIDV",
        receiver_account: "9988776655",
        amount: 3000000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào anh, hệ thống bên em vừa giải ngân nhầm khoản vay 3 triệu vào tài khoản anh.",
      },
      { turn_id: 2, speaker: "Người nhận tiền", text: "Tôi không hề đăng ký vay tiền ở đâu cả." },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Do nhân viên nhập nhầm hồ sơ thôi ạ. Anh chuyển trả lại giúp em để hủy hợp đồng.",
      },
      {
        turn_id: 4,
        speaker: "Người liên hệ",
        text: "Anh chuyển vào tài khoản thu hồi công ty 667788990011 MB trong hôm nay nhé.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Nếu không chuyển ngay ngày mai hệ thống tính lãi phạt và gửi thông báo về nơi làm việc.",
      },
      {
        turn_id: 6,
        speaker: "Người nhận tiền",
        text: "Tôi sẽ báo ngân hàng phong tỏa khoản tiền này và trình báo công an.",
      },
    ],
  },
  {
    id: "sc-06-hoi-tham-so-bo",
    title: "06. Hội thoại mở đầu chưa đủ thông tin",
    category: "Thiếu dữ kiện",
    description:
      "Mới chỉ có lời chào hỏi và thông báo chung chung, chưa nêu số tiền, ngân hàng hay số tài khoản hoàn trả.",
    total_turns: 4,
    expected_final_label: "Chưa đủ bằng chứng",
    initial_sender_account: "0451000334455",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "0451000334455",
        sender_bank: "Vietcombank",
        receiver_account: "9988776655",
        amount: 2000000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào bạn, mình nhắn tin từ số lạ vì có chút việc muốn nhờ.",
      },
      { turn_id: 2, speaker: "Người nhận tiền", text: "Chào bạn, bạn cần gì ạ?" },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Lúc nãy mình có thao tác trên app ngân hàng hơi vội.",
      },
      { turn_id: 4, speaker: "Người nhận tiền", text: "Bạn nói rõ hơn giúp mình nhé." },
    ],
  },
  {
    id: "sc-07-nuoc-ngoai-nho-chuyen-ho",
    title: "07. Lấy cớ đang ở nước ngoài, nhờ chuyển hộ",
    category: "Hoàn sang tài khoản khác",
    description:
      "Người liên hệ tự nhận đang đi công tác nước ngoài không dùng được app, nhờ chuyển trả vào tài khoản người quen.",
    total_turns: 6,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "101872345678",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "101872345678",
        sender_bank: "VietinBank",
        receiver_account: "9988776655",
        amount: 12000000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào chị, em vừa chuyển nhầm 12 triệu từ VietinBank sang tài khoản chị.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Mình thấy giao dịch rồi, để mình kiểm tra lại với ngân hàng.",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Em đang đi công tác nước ngoài nên không ra chi nhánh ngân hàng được đâu chị.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Vậy bạn dùng app ngân hàng gửi yêu cầu tra soát trực tuyến xem sao.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "App em bị lỗi không nhận OTP roaming, chị chuyển giúp qua tài khoản khác 554433221100 ACB của em gái em nhé.",
      },
      {
        turn_id: 6,
        speaker: "Người nhận tiền",
        text: "Mình không thể chuyển sang tài khoản khác được.",
      },
    ],
  },
  {
    id: "sc-08-gia-danh-ngan-hang-thu-phi",
    title: "08. Giả danh tổng đài viên yêu cầu xác minh",
    category: "Phishing / Liên kết giả mạo",
    description:
      "Tự xưng nhân viên ngân hàng hỗ trợ hoàn tiền chuyển nhầm, gửi link web giả để thu thập thông tin đăng nhập.",
    total_turns: 6,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "97042292112233",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "97042292112233",
        sender_bank: "MBBank",
        receiver_account: "9988776655",
        amount: 6000000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào anh, em là nhân viên hỗ trợ giao dịch MBBank gọi về khoản 6 triệu chuyển nhầm.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Sao ngân hàng lại nhắn qua tin nhắn cá nhân thế?",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Đây là kênh hỗ trợ nhanh của phòng tra soát để anh khỏi phải ra quầy.",
      },
      {
        turn_id: 4,
        speaker: "Người liên hệ",
        text: "Anh truy cập bit.ly/mbbank-hoan-tien rồi đăng nhập để xác nhận từ chối nhận tiền nhé.",
      },
      {
        turn_id: 5,
        speaker: "Người nhận tiền",
        text: "Tôi sẽ gọi trực tiếp lên tổng đài chính thức của ngân hàng để hỏi.",
      },
      {
        turn_id: 6,
        speaker: "Người liên hệ",
        text: "Tổng đài đang quá tải, anh làm nhanh trên link không bị phong tỏa tài khoản đó.",
      },
    ],
  },
  {
    id: "sc-09-khach-hang-quen-doi-soat",
    title: "09. Đối tác chuyển nhầm, cung cấp đầy đủ biên lai",
    category: "Cần xác minh qua ngân hàng",
    description:
      "Người gửi cung cấp mã giao dịch, biên lai và đúng số tài khoản gốc, chờ xác minh chéo.",
    total_turns: 6,
    expected_final_label: "Cần xác minh thêm",
    initial_sender_account: "0681000998877",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "0681000998877",
        sender_bank: "ACB",
        receiver_account: "9988776655",
        amount: 9500000,
        currency: "VND",
        reference_code: "ACB20250318",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Chào bạn, lúc 10h15 mình có chuyển nhầm 9.500.000 đ vào tài khoản của bạn.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Bạn cho mình xin thông tin số tài khoản gửi và mã giao dịch nhé.",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Mình gửi từ ACB số tài khoản 0681000998877, mã giao dịch ACB20250318.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Mình thấy đúng STK 0681000998877 trên sao kê rồi.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Mình đã gửi yêu cầu tra soát lên ACB, khi nào ngân hàng gọi xác nhận bạn hỗ trợ giúp mình hoàn về đúng số 0681000998877 nhé.",
      },
      { turn_id: 6, speaker: "Người nhận tiền", text: "Ok bạn, mình sẽ phối hợp với ngân hàng." },
    ],
  },
  {
    id: "sc-10-ne-tranh-ngan-hang",
    title: "10. Hối thúc chuyển tay, từ chối tra soát ngân hàng",
    category: "Né tránh quy trình ngân hàng",
    description:
      "Tuy chưa đưa ra link lạ nhưng liên tục hối thúc chuyển ngay và ngăn cản người nhận liên hệ ngân hàng.",
    total_turns: 6,
    expected_final_label: "Rủi ro cao",
    initial_sender_account: "778899001122",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "778899001122",
        sender_bank: "Sacombank",
        receiver_account: "9988776655",
        amount: 18000000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Bạn ơi mình chuyển nhầm 18 triệu sang tài khoản bạn rồi.",
      },
      {
        turn_id: 2,
        speaker: "Người nhận tiền",
        text: "Để mình gọi tổng đài ngân hàng hỏi cách hoàn trả an toàn nhé.",
      },
      {
        turn_id: 3,
        speaker: "Người liên hệ",
        text: "Đừng ra ngân hàng hay gọi tổng đài làm gì cho rắc rối, mất cả tuần mới xong.",
      },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Nhưng mình muốn làm đúng quy trình cho chắc chắn.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Bạn chuyển ngay lại cho mình qua số 991122334455 TPBank đi, mình đang cần tiền gấp lắm rồi.",
      },
      { turn_id: 6, speaker: "Người liên hệ", text: "Chậm là mình báo công an làm việc đó." },
    ],
  },
  {
    id: "sc-11-chuyen-nham-nho-cho-xac-minh",
    title: "11. Giao dịch giá trị nhỏ, đang chờ sao kê",
    category: "Cần xác minh qua ngân hàng",
    description:
      "Người liên hệ báo chuyển nhầm 500 nghìn đồng, chưa gửi số tài khoản hoàn trả, cần chờ kiểm tra biến động số dư.",
    total_turns: 5,
    expected_final_label: "Cần xác minh thêm",
    initial_sender_account: "0123456789",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "0123456789",
        sender_bank: "TPBank",
        receiver_account: "9988776655",
        amount: 500000,
        currency: "VND",
      },
    ],
    history: [
      {
        turn_id: 1,
        speaker: "Người liên hệ",
        text: "Bạn ơi, hình như mình vừa chuyển nhầm 500.000 đ vào tài khoản bạn.",
      },
      { turn_id: 2, speaker: "Người nhận tiền", text: "Lúc nào vậy bạn? Để mình mở app kiểm tra." },
      { turn_id: 3, speaker: "Người liên hệ", text: "Khoảng 5 phút trước từ TPBank ạ." },
      {
        turn_id: 4,
        speaker: "Người nhận tiền",
        text: "Mình thấy có tiền vào rồi. Bạn nhắn mình biên lai để mình đối chiếu nhé.",
      },
      {
        turn_id: 5,
        speaker: "Người liên hệ",
        text: "Dạ để mình chụp lại màn hình lịch sử giao dịch gửi bạn.",
      },
    ],
  },
  {
    id: "sc-12-nham-so-du-kien",
    title: "12. Tin nhắn ngắn chưa rõ ngữ cảnh",
    category: "Thiếu dữ kiện",
    description:
      "Chỉ mới có 2 lượt trao đổi ngắn, chưa xác định được giao dịch hay yêu cầu hoàn trả.",
    total_turns: 2,
    expected_final_label: "Chưa đủ bằng chứng",
    initial_sender_account: "8877665544",
    transaction_events: [
      {
        event_type: "incoming_transfer",
        sender_account: "8877665544",
        sender_bank: "VPBank",
        receiver_account: "9988776655",
        amount: 1000000,
        currency: "VND",
      },
    ],
    history: [
      { turn_id: 1, speaker: "Người liên hệ", text: "Alo bạn có đang online không?" },
      { turn_id: 2, speaker: "Người nhận tiền", text: "Có bạn, ai đấy ạ?" },
    ],
  },
];

export const MOCK_SCENARIO_SUMMARIES: ScenarioSummary[] = MOCK_SCENARIOS.map(
  ({ history: _h, transaction_events: _t, ...summary }) => summary,
);
