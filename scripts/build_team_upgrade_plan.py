"""Write the agreed three-person plan; preserve A/B and replace C with web development."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'docs/TurnGuard_Ke_hoach_nang_cap_team_3_nguoi.docx'
REVIEW = ROOT / 'reports/team_plan_review'
REVIEW.mkdir(parents=True, exist_ok=True)

# The content below keeps the A and B work packages from the chat plan.
A = [
    ('p', 'Đây là phần cần bắt đầu sớm nhất vì quyết định chất lượng công việc của B.'),
    ('h2', 'Đầu việc A1 — Viết hướng dẫn gán nhãn rõ ràng'),
    ('p', 'Tạo hướng dẫn có ví dụ cho ba mức đánh giá, đặc biệt làm rõ:'),
    ('bullets', [
        'Khác tài khoản nhưng chưa có hành vi khác.', 'Ngăn xác minh khi chưa biết tài khoản.',
        'Xin mã bí mật bằng cách nói gián tiếp.', 'Lời kể của người nhận và yêu cầu trực tiếp của người liên hệ.',
        'Phủ định, lời cảnh báo, trích dẫn.', 'Đính chính thông tin và rút lại yêu cầu.',
        'Những trường hợp thực sự chưa thể kết luận.',
    ]),
    ('p', 'Mỗi nhãn nên kèm lượt liên quan và lý do ngắn.'),
    ('p', 'Tiêu chí hoàn thành: hai người đọc cùng một tình huống có thể áp dụng hướng dẫn và giải thích được chỗ bất đồng.'),
    ('h2', 'Đầu việc A2 — Bổ sung khoảng 300 hội thoại có cách diễn đạt đa dạng'),
    ('p', 'Đây là mục tiêu đề xuất cho cả giai đoạn, không cần hoàn thành trước vòng loại.'),
    ('table', (['Phần bổ sung', 'Số lượng đề xuất', 'Cách sử dụng'], [
        ['Train', '120', 'Bổ sung các trường hợp khó để huấn luyện'],
        ['Validation', '80', 'Chọn mô hình, tham số và chính sách cảnh báo'],
        ['Test giữ riêng', '100', 'Đánh giá bản đã chốt'],
    ])),
    ('p', 'Giữ toàn bộ biến thể của một câu gốc hoặc họ tình huống trong cùng một tập. Việc chia theo nhóm giúp tránh đưa những mẫu phụ thuộc nhau vào cả train và test.'),
    ('p', 'Tài liệu về chia tập theo nhóm: https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data'),
    ('p', 'Những nhóm cần ưu tiên:'),
    ('table', (['Nhóm', 'Ví dụ cần tạo'], [
        ['Diễn đạt gián tiếp', 'Gọi OTP là “dãy số vừa hiện”, “mã dùng một lần”'],
        ['Phủ định phức tạp', 'Câu dài có cả lời nhắc bảo mật và yêu cầu khác'],
        ['Vai người nói', 'Người nhận kể lại lời của người liên hệ'],
        ['Ngữ cảnh bình thường dễ nhầm', 'Sốt ruột, gửi đường dẫn thông tin, hỏi về giao dịch'],
        ['Thông tin thay đổi', 'Sửa tài khoản, đổi lời giải thích, đồng ý xác minh sau đó'],
        ['Hội thoại dài', 'Chèn nhiều lượt trao đổi trước yêu cầu đáng ngờ'],
        ['Cách viết tự nhiên', 'Không dấu, viết tắt, lỗi gõ, câu ngắn rời rạc'],
    ])),
    ('p', 'Có thể tiếp tục dùng synthetic để mở rộng train. Phần test mới nên ưu tiên người viết độc lập với thư viện hiện tại.'),
    ('h2', 'Đầu việc A3 — Gán nhãn chéo và giữ test riêng'),
    ('bullets', [
        'Hai người gán nhãn độc lập cho phần đánh giá.',
        'Lưu các trường hợp bất đồng và cách thống nhất.',
        'Người B không xem nội dung hoặc lỗi của tập test giữ riêng khi đang chọn mô hình.',
        'Demo và quá trình sửa lỗi sử dụng train/validation cùng bộ kiểm thử kỹ thuật riêng.',
    ]),
    ('h2', 'Đầu việc A4 — Nâng báo cáo thực nghiệm'),
    ('p', 'Mỗi lần chạy cần có:'),
    ('bullets', [
        'Macro-F1 theo lượt và kết quả từng lớp.', 'Báo nhầm, bỏ sót ở mức hội thoại.',
        'Cảnh báo trước bằng chứng và độ trễ.', 'Kết quả riêng cho từng nhóm khó.',
        'Khoảng bất định của kết quả nếu số lượng đủ để ước lượng.',
        'Phiên bản dữ liệu, mô hình, ngưỡng và cấu hình.',
    ]),
    ('p', 'Các cuộc có kết quả chưa xác định cần được xử lý riêng, tránh tự coi là hội thoại bình thường khi tính chỉ số.'),
]

B = [
    ('p', 'Mình không đề xuất thay toàn bộ mô hình ngay. Hãy giữ v0.2 làm đối chứng và thử tối đa hai ứng viên chính.'),
    ('h2', 'Bước B1 — Cải thiện mô hình hiện tại'),
    ('p', 'Ưu tiên các thay đổi ít rủi ro:'),
    ('bullets', [
        'Bổ sung biểu diễn của vài lượt gần nhất.',
        'Phân biệt rõ yêu cầu đang có hiệu lực, yêu cầu đã được đính chính và lời kể lại.',
        'Chọn tỷ lệ các nhánh bằng validation thay vì giữ cố định 1:3:2.',
        'Điều chỉnh regularization và ngưỡng cảnh báo.',
        'Phân tích những trường hợp AI và bộ trích xuất đánh giá khác nhau.',
    ]),
    ('p', 'Sản phẩm: một bản hybrid cải tiến, vẫn chạy CPU và có thể so sánh trực tiếp với v0.2.'),
    ('h2', 'Bước B2 — Thử mô hình học thứ tự hội thoại'),
    ('p', 'Hướng đề xuất:'),
    ('p', 'Embedding E5 của từng tin + Vai người nói và vị trí lượt → GRU nhỏ xử lý theo thứ tự + Trạng thái tài khoản và hành vi → Bộ phân loại ba mức'),
    ('p', 'Ví dụ mục tiêu cần phân biệt:'),
    ('p', 'Đồng ý xác minh → Sau đó ngăn xác minh'),
    ('p', 'với:'),
    ('p', 'Ngăn xác minh → Sau đó đồng ý xác minh'),
    ('p', 'Hai chuỗi có nhiều từ giống nhau nhưng trạng thái hiện tại khác nhau. Đây là câu hỏi thực nghiệm phù hợp với điểm mạnh “theo diễn tiến” của đề tài.'),
    ('p', 'Encoder E5 vẫn có thể giữ nguyên trọng số trong giai đoạn này để giới hạn khối lượng công việc.'),
    ('p', 'Điều kiện đưa mô hình mới vào demo: tốt hơn trên validation theo tiêu chí đã chốt, đáp ứng tốc độ và không làm hỏng các tình huống quan trọng. Nếu chưa đạt, giữ mô hình hybrid cải tiến và trình bày kết quả thử nghiệm.'),
    ('h2', 'Bước B3 — Kiểm tra độ tin cậy của điểm mô hình'),
    ('p', 'Đánh giá xem điểm cao có tương ứng với tỷ lệ đúng cao hay không, rồi mới thử hiệu chỉnh. Dữ liệu dùng để hiệu chỉnh cần tách khỏi dữ liệu fit bộ phân loại; không dùng test giữ riêng.'),
    ('p', 'Tài liệu về hiệu chỉnh xác suất: https://scikit-learn.org/stable/modules/calibration.html'),
    ('p', 'Phần này nhằm hỗ trợ lựa chọn ngưỡng và nhận diện dự đoán cần xem xét thêm. Nó không tự bảo đảm tăng khả năng phân loại.'),
    ('h2', 'Bước B4 — Tối ưu tốc độ'),
    ('bullets', [
        'Tái sử dụng embedding của tin cũ.',
        'Tránh tính lại cùng một đặc trưng nhiều lần trong một lần cập nhật.',
        'Đo riêng lần đầu nạp mô hình và các lần dự đoán sau.',
        'Đo trên hội thoại ngắn, vừa và dài.',
        'Kiểm tra cache gắn đúng phiên bản encoder.',
    ]),
]

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)
sec.left_margin, sec.right_margin = Cm(2), Cm(2)
normal = doc.styles['Normal']
normal.font.name, normal.font.size = 'Arial', Pt(10.5)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
for name, size in [('Title', 24), ('Heading 1', 15), ('Heading 2', 12)]:
    style = doc.styles[name]
    style.font.name, style.font.size = 'Arial', Pt(size)
    style.font.color.rgb = RGBColor.from_string('075985')
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.space_before = Pt(12)
for name in ['List Bullet','List Number']:
    doc.styles[name].paragraph_format.space_after = Pt(4)


def p(value): return doc.add_paragraph(value)
def h(value, level=1): return doc.add_heading(value, level)
def bullets(values):
    for value in values: doc.add_paragraph(value, style='List Bullet')


def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, label in zip(t.rows[0].cells, headers):
        cell.text = label
        for run in cell.paragraphs[0].runs: run.bold = True
        shade = OxmlElement('w:shd'); shade.set(qn('w:fill'),'E0F2FE'); cell._tc.get_or_add_tcPr().append(shade)
    repeat = OxmlElement('w:tblHeader'); t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for values in rows:
        for cell, value in zip(t.add_row().cells, values): cell.text = str(value)
    for row in t.rows:
        no_split = OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(no_split)
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(4)
                paragraph.paragraph_format.space_before = Pt(3)
                for run in paragraph.runs: run.font.size = Pt(9)
    p('')
    return t


def render(blocks):
    for kind,value in blocks:
        if kind == 'p': p(value)
        elif kind == 'h2': h(value,2)
        elif kind == 'bullets': bullets(value)
        elif kind == 'table': table(*value)


footer = sec.footer.paragraphs[0]
footer.alignment = 2
footer.add_run('TurnGuard · Kế hoạch nhóm 3 người · ')
field = OxmlElement('w:fldSimple'); field.set(qn('w:instr'),'PAGE'); footer._p.append(field)

doc.add_heading('TURNGUARD',0)
h('Kế hoạch nâng cấp toàn diện cho nhóm 3 người')
p('Bản điều chỉnh ngày 09/12/2026 · Giữ nguyên phần A và B · Thay phần C bằng phát triển ứng dụng web đầy đủ')
p('Định hướng: nâng đồng thời dữ liệu và đánh giá, mô hình AI, và một ứng dụng web có quy trình sử dụng thực tế. Người dùng đưa hội thoại của mình vào, xem kết quả, bổ sung thông tin, lưu và tiếp tục xử lý ở lần sau.')
p('Khung thời gian lấy ngày 09/12 làm điểm bắt đầu, bám các mốc 12/12 và 08/01 trong tài liệu cuộc thi của project. Giả định mỗi người khoảng 3 giờ/ngày, 5 ngày/tuần. Các số lượng và thời lượng dưới đây là mục tiêu kế hoạch, cần điều chỉnh theo năng lực thực tế.')

h('1. Mục tiêu và phân công tổng thể')
table(['Vai trò','Phụ trách chính','Đầu ra'],[
    ['A — Dữ liệu và đánh giá','Thiết kế tình huống, nhãn, chia tập, phân tích lỗi và thực nghiệm','Dữ liệu có nguồn gốc, test giữ riêng, bảng đánh giá'],
    ['B — Mô hình AI','Cải thiện hybrid, thử mô hình theo lượt, ngưỡng và hiệu năng','Mô hình ứng viên, kết quả đối chứng, gói mô hình'],
    ['C — Phát triển ứng dụng web','Frontend, backend API, lưu trữ, tích hợp AI, kiểm thử và đóng gói web','Ứng dụng web sử dụng được từ đầu đến cuối'],
])
p('Phạm vi A và B được giữ nguyên như kế hoạch đã trao đổi. C chịu trách nhiệm phát triển web ở cả phía giao diện và máy chủ; dùng mô hình do B bàn giao và schema thống nhất cùng A. Không chuyển thêm phần xây API, cơ sở dữ liệu hoặc giao diện sang A/B.')
table(['Điểm xuất phát v0.2','Mục tiêu nâng cấp'],[
    ['Macro-F1 tổng 0,9924; riêng hội thoại ngắn 0,9163','Đánh giá riêng nhóm khó và cải thiện cách diễn đạt mới'],
    ['Nhóm hội thoại ngắn báo nhầm 7/82','Bổ sung đối chứng và kiểm tra chi phí báo nhầm'],
    ['Gộp embedding theo vai và tin gần nhất','Thử mô hình dùng thứ tự các lượt'],
    ['Streamlit phát lại và nhập từng tin','Web có nhập hội thoại, lưu trữ, phân tích, chỉnh sửa và mở lại'],
])

doc.add_page_break()
h('2. Người A: nâng cấp dữ liệu và cách đánh giá — GIỮ NGUYÊN')
render(A)

doc.add_page_break()
h('3. Người B: nâng cấp AI theo hai bước — GIỮ NGUYÊN')
render(B)

doc.add_page_break()
h('4. Người C: phát triển một ứng dụng web hoàn chỉnh')
p('Mục tiêu của C là xây một sản phẩm web cho người dùng tự đưa hội thoại vào và xử lý một nhu cầu cụ thể. Đầu ra có frontend riêng, backend API, cơ sở dữ liệu, tích hợp mô hình thật và kiểm thử luồng sử dụng. Streamlit hiện tại được giữ làm bản đối chứng và dự phòng trong giai đoạn chuyển đổi.')

h('C1. Chốt quy trình sử dụng và phạm vi sản phẩm',2)
p('Luồng chính: vào web → tạo hội thoại → dán hoặc nhập tin nhắn → kiểm tra vai người nói → chạy phân tích → xem cảnh báo và các lượt liên quan → bổ sung/sửa thông tin → cập nhật đánh giá → lưu và mở lại hoặc xuất kết quả.')
p('Một tình huống nghiệm thu xuyên suốt: người dùng dán 8 lượt trao đổi, xác nhận vai, thêm tài khoản gửi, chạy phân tích, bấm vào tín hiệu để xem đúng tin nhắn, trả lời câu hỏi còn thiếu, rồi đóng trang và mở lại đúng phiên đã lưu. Thay đổi một tin cũ phải làm kết quả cũ được đánh dấu cần cập nhật.')
p('Bản bắt buộc chạy ở chế độ cá nhân trên máy nhóm, không yêu cầu cloud. Chức năng tài khoản nhiều người, OCR và âm thanh là phần mở rộng sau khi quy trình chính đã ổn định.')

h('C2. Thiết kế các màn hình có chức năng thực tế',2)
table(['Màn hình','Nội dung và thao tác','Điều kiện hoàn thành'],[
    ['Trang bắt đầu','Tên sản phẩm, mô tả ngắn, nút Phân tích hội thoại; ví dụ đặt ở lối phụ','Người mới tìm được thao tác bắt đầu; không cần xem hết phần giới thiệu'],
    ['Không gian phân tích','Danh sách phiên; vùng hội thoại; bảng đánh giá; thông tin tài khoản và thông tin cần làm rõ','Nhập/sửa tin và phân tích trên cùng một luồng, có trạng thái đang xử lý và lỗi'],
    ['Nhập hội thoại','Dán văn bản nhiều lượt hoặc nhập JSON; bản xem trước để gán/sửa vai','Nội dung sai định dạng được báo cụ thể; người dùng sửa trước khi gửi'],
    ['Chi tiết kết quả','Mức đánh giá hiện tại, diễn tiến theo lượt, đoạn trao đổi, nguồn và phiên bản phân tích','Bấm một tín hiệu sẽ cuộn/đánh dấu đúng tin nhắn trong hội thoại'],
    ['Lịch sử','Danh sách hội thoại đã lưu; đổi tên, tìm theo tên, mở lại, xóa','Dữ liệu còn sau khi tải lại trang; xóa có xác nhận'],
    ['Cài đặt và trạng thái','Trạng thái backend/mô hình, thông tin lưu trữ, xuất dữ liệu','Thiếu mô hình hoặc backend lỗi được thể hiện rõ; có cách thử lại'],
])
p('Màn hình chi tiết và thao tác nhập có thể là các trạng thái của cùng một workspace để giảm thời gian phát triển. Giao diện người dùng mặc định tập trung vào phân tích; các bộ đối chứng và bảng nghiên cứu đặt ở công cụ nội bộ.')

h('C3. Xây frontend riêng',2)
bullets([
    'Dùng React + TypeScript + Vite; tái sử dụng một bộ component nhất quán cho biểu mẫu, hộp thoại, thông báo và điều hướng.',
    'Xây giao diện responsive; dùng màu kèm chữ/biểu tượng để thể hiện ba mức, không truyền đạt đánh giá chỉ bằng màu.',
    'Tách component hội thoại, trình nhập, bảng kết quả, biểu đồ diễn tiến, thông tin tài khoản và danh sách phiên.',
    'Có trạng thái trống, đang nạp mô hình, đang phân tích, thành công, lỗi nhập liệu, lỗi máy chủ và thao tác thử lại.',
    'Giữ bản nháp đang nhập khi phân tích lỗi. Hạn chế gửi trùng khi người dùng bấm nhiều lần.',
    'Kết quả của phiên nào chỉ xuất hiện trong phiên đó; chuyển phiên không được ghép nhầm tin nhắn hoặc đánh giá.',
])
p('Đầu ra: frontend chạy độc lập, có build production và cấu hình URL API. Trong giai đoạn đầu dùng dữ liệu mẫu đúng hợp đồng API để C không phải chờ B hoàn thành mô hình mới.')

h('C4. Xây backend API và lớp tích hợp mô hình',2)
p('Dùng FastAPI trên Python để gọi lại pipeline hiện có. C viết lớp chuyển đổi request/response, kiểm tra đầu vào và quản lý tác vụ; B tiếp tục bàn giao hàm suy luận và gói mô hình theo phạm vi đã giữ nguyên.')
table(['Nhóm API dự kiến','Chức năng'],[
    ['POST /conversations; GET /conversations; GET /conversations/{id}','Tạo, liệt kê, mở một hội thoại'],
    ['POST/PATCH/DELETE tin nhắn của một hội thoại','Thêm, sửa, xóa và cập nhật revision'],
    ['POST /conversations/{id}/facts','Bổ sung thông tin tài khoản kèm nguồn và lượt khả dụng'],
    ['POST /conversations/{id}/analyses','Yêu cầu phân tích một revision; trả mã tác vụ'],
    ['GET /analyses/{id}','Đọc trạng thái và kết quả của tác vụ'],
    ['GET /conversations/{id}/export; DELETE /conversations/{id}','Xuất dữ liệu hoặc xóa phiên'],
    ['GET /health; GET /model/status','Kiểm tra dịch vụ, mô hình và phiên bản đang dùng'],
])
bullets([
    'Nạp encoder và gói phân loại khi dịch vụ sẵn sàng; dùng lại giữa các lần gọi trong cùng tiến trình.',
    'Dùng hàng đợi xử lý nền cục bộ có giới hạn; frontend theo dõi trạng thái qua API. Chưa cần Redis hoặc dịch vụ cloud.',
    'Trạng thái tác vụ gồm queued, running, succeeded, failed và superseded nếu kết quả thuộc revision đã cũ.',
    'Khi người dùng sửa hội thoại trong lúc đang phân tích, kết quả cũ không được ghi đè lên kết quả của bản mới.',
    'Kiểm tra vai, thứ tự lượt, nội dung rỗng, kích thước dữ liệu và cấu trúc JSON. Mã lỗi trả về đủ cụ thể để frontend hướng dẫn sửa.',
    'Khi thiếu hoặc sai gói mô hình, báo trạng thái rõ ràng; không gắn tên TurnGuard cho kết quả thực chất chỉ chạy luật.',
])

h('C5. Lưu trữ hội thoại và phiên bản kết quả',2)
p('Bản đầu sử dụng SQLite. Dữ liệu được lưu ở máy chủ chạy ứng dụng; frontend đọc/ghi qua API. Chọn SQLite để giảm công vận hành trong phạm vi chạy cục bộ.')
table(['Thành phần dữ liệu','Nội dung chính'],[
    ['Conversation','ID, tên phiên, thời gian tạo/cập nhật, revision hiện tại'],
    ['Message','ID, hội thoại, vị trí lượt, vai, nội dung'],
    ['Fact / TransactionEvent','Thông tin tài khoản, nguồn cung cấp, lượt bắt đầu khả dụng'],
    ['AnalysisRun','ID tác vụ, revision, snapshot đầu vào, phiên bản mô hình/ngưỡng, trạng thái, kết quả hoặc lỗi'],
])
bullets([
    'Mỗi lần sửa đầu vào tạo revision mới. Kết quả được gắn với đúng revision và phiên bản mô hình.',
    'Dùng snapshot đầu vào để mở lại và đối chiếu một lần phân tích đã lưu; kết quả cũ vẫn được ghi rõ là phiên bản cũ.',
    'Lưu thay đổi đầu vào và trạng thái kết quả trong transaction phù hợp để tránh tình trạng lưu một nửa.',
    'Có công cụ khởi tạo/migrate database và thư mục dữ liệu runtime được tách khỏi mã nguồn.',
    'Chức năng xóa phải xử lý các bản ghi phụ thuộc liên quan và có kiểm thử. Dữ liệu người dùng không tự đưa vào tập huấn luyện.',
])

h('C6. Tích hợp AI thành một trải nghiệm sử dụng',2)
bullets([
    'Kết quả hiển thị mức đánh giá, lượt đang xét, trạng thái đối chiếu tài khoản, các tín hiệu trích xuất và thông tin còn thiếu.',
    'Bấm một trích đoạn hoặc điểm trên biểu đồ sẽ chuyển đến tin nhắn tương ứng; làm rõ vì sao cần xem lại lượt đó.',
    'Cho phép bổ sung thông tin còn thiếu qua biểu mẫu ngay trong luồng phân tích; nguồn được ghi đúng là người dùng cung cấp.',
    'Mỗi câu hỏi làm rõ xuất phát từ trường thông tin thực sự đang thiếu; có thể dùng mẫu cố định, không cần thêm LLM.',
    'Khi AI và bộ trích xuất khác nhau, hiển thị trung thực. Không sinh lý do giả hoặc gán một đoạn trích làm lời giải thích đầy đủ của mô hình.',
    'Sau khi bổ sung hoặc đính chính, cập nhật revision và phân tích lại; cho phép mức đánh giá thay đổi phù hợp với thông tin mới.',
])
p('Đầu ra: người dùng có thể làm rõ một tình huống qua nhiều bước và quay lại lần sau. Các thao tác dùng mô hình thật; dữ liệu mẫu chỉ phục vụ thiết kế, hướng dẫn và kiểm thử.')

h('C7. Xác định phần bắt buộc và phần mở rộng',2)
table(['Mức','Chức năng','Điều kiện'],[
    ['P0 — bắt buộc','Workspace riêng; nhập từng lượt và dán hội thoại có xem trước/gán vai; CRUD phiên/tin; phân tích thật; lưu/mở lại; bổ sung tài khoản; dẫn đến trích đoạn; xuất JSON','Phải có trong bản web bàn giao'],
    ['P0 — bắt buộc','Trạng thái nạp/lỗi/thử lại; revision chống ghi đè kết quả; database; health/model status; đóng gói; kiểm thử đầu cuối','Hoàn thiện trước khi chốt tính năng'],
    ['P1 — mở rộng','Đăng nhập và lịch sử theo tài khoản; nhập/xuất thêm định dạng; báo cáo in/PDF; trải nghiệm mobile nâng cao','Chỉ làm khi P0 đạt và còn thời gian'],
    ['P2 — giai đoạn sau','OCR ảnh chat, âm thanh, tích hợp nền tảng nhắn tin, cloud hoặc tích hợp ngân hàng','Không nằm trong cam kết bản hiện tại'],
])
p('Nếu chọn triển khai cho nhiều người dùng hoặc công khai trên Internet, đăng nhập và kiểm tra quyền sở hữu từng hội thoại phải hoàn thành trước khi mở truy cập. Với bản cá nhân chạy local, ưu tiên làm trọn quy trình P0 trước.')

h('C8. Kiểm thử và tiêu chí nghiệm thu web',2)
table(['Kịch bản','Kết quả cần đạt'],[
    ['Người mới mở web','Tạo và phân tích hội thoại mà không cần xem mã nguồn hoặc chạy lệnh nội bộ'],
    ['Dán một hội thoại nhiều lượt','Có xem trước, gán vai và báo vị trí dữ liệu sai'],
    ['Tải lại trang / khởi động lại dịch vụ','Mở lại được hội thoại và các kết quả đã lưu'],
    ['Sửa tin cũ','Revision tăng; bản đánh giá cũ được đánh dấu; tính lại đúng từ đầu vào mới'],
    ['Sửa khi tác vụ cũ chưa xong','Kết quả của bản cũ không ghi đè revision hiện tại'],
    ['Bổ sung tài khoản hoặc trả lời câu hỏi','Thông tin có nguồn/lượt và được đưa vào lần phân tích mới'],
    ['Bấm tín hiệu hoặc mốc trên biểu đồ','Cuộn và đánh dấu đúng tin nhắn'],
    ['Mô hình hoặc API lỗi','Hiển thị đúng trạng thái, giữ đầu vào và cho thử lại'],
    ['Chuyển giữa hai phiên','Không lẫn tin nhắn, tài khoản hoặc kết quả'],
    ['Xuất JSON / xóa phiên','Xuất đúng revision, nhập kiểm tra được; xóa xử lý đúng các dữ liệu liên quan'],
])
p('Kiểm tra API, lưu trữ và revision bằng kiểm thử backend; kiểm tra các luồng sử dụng trên Chrome bằng Playwright. Kiểm tra responsive ở ít nhất một kích thước desktop và một kích thước mobile. Đo riêng thời gian nạp đầu và độ trễ sau khi mô hình sẵn sàng; giữ mục tiêu P95 dưới 2 giây cho tối đa 30 lượt trên máy demo đã chốt, nếu kết quả đo cho phép.')
p('Tổ chức cho khoảng 5 người ngoài nhóm thử tạo, phân tích, tìm lại phiên và đọc các tín hiệu. Ghi tỷ lệ hoàn thành, chỗ cần trợ giúp và điểm người dùng hiểu nhầm; sửa các vấn đề ảnh hưởng luồng chính trước khi thêm P1.')

h('C9. Ước lượng công việc và đầu ra bàn giao',2)
table(['Gói việc P0','Giờ dự kiến','Đầu ra'],[
    ['Luồng sản phẩm, bố cục, scaffold và hợp đồng API','8','Khung React/TypeScript; giao diện mẫu; API contract'],
    ['API và lưu trữ hội thoại','8','CRUD và SQLite hoạt động'],
    ['Tích hợp mô hình, tác vụ và revision','8','Suy luận thật, trạng thái tác vụ, chống kết quả cũ'],
    ['Workspace, nhập hội thoại, sửa tin và lịch sử','12','Luồng sử dụng chính nối frontend/backend'],
    ['Thông tin thiếu, dẫn đến trích đoạn và xuất JSON','6','Vòng tương tác bổ sung và xuất kết quả'],
    ['Kiểm thử, responsive, hiệu năng và sửa lỗi','8','Kết quả kiểm thử và các lỗi chính được sửa'],
    ['Đóng gói, hướng dẫn và video web mới','6','Bản web chạy được trên máy thứ hai'],
])
p('Tổng ước lượng P0: khoảng 56 giờ phát triển, chưa tính P1. Giả định C đã có nền tảng React và Python; rà soát lại ước lượng sau hai ngày đầu. Nếu thiếu thời gian, giảm phần trình bày phụ và P1, giữ luồng nhập → phân tích → lưu → mở lại ổn định.')
p('C bàn giao: frontend build được; backend chạy được; cấu hình môi trường mẫu; schema và công cụ database; lớp tích hợp mô hình; bộ test API và trình duyệt; hướng dẫn cài/chạy; bản đóng gói và video luồng sản phẩm. Bản chạy được kiểm tra trên máy thứ hai, ghi rõ cách lấy trọng số và thư viện cần thiết.')

doc.add_page_break()
h('5. Kiến trúc và hợp đồng tích hợp')
p('Trình duyệt React/TypeScript → FastAPI → lớp dịch vụ gọi mô hình TurnGuard và SQLite. Trong bản local, tất cả có thể chạy trên một máy. Frontend production có thể được phục vụ cùng nguồn với backend để đơn giản hóa cấu hình.')
table(['Bên bàn giao','Hợp đồng tối thiểu','Bên sử dụng'],[
    ['A','Schema hội thoại, vai, sự kiện giao dịch, quy tắc prefix và bộ ca train/dev','B và C'],
    ['B','Hàm suy luận, model manifest, phiên bản, cấu hình ngưỡng, yêu cầu môi trường và lỗi có thể xảy ra','C'],
    ['C','API schema, mapping lỗi, trạng thái mô hình và gói kết quả có revision/model_version','Frontend và bộ kiểm thử'],
])
p('Đầu vào của mô hình vẫn là history và transaction_events đã xuất hiện. Backend bổ sung conversation_id và revision để quản lý ứng dụng; các trường quản lý không được tự trở thành đặc trưng học máy.')
p('Đầu ra web cần có analysis_id, input_revision, status, model_version, threshold_version và phần kết quả. Kết quả gồm nhãn, điểm mô hình nếu có, tín hiệu/trích đoạn, lượt nguồn, đối chiếu tài khoản và thông tin thiếu. Tên trường chính thức được chốt cùng schema trước khi phát triển song song.')
p('Thư mục đề xuất: web/frontend/ cho React; web/backend/ cho FastAPI, database và tác vụ; turnguard/ giữ lõi mô hình; tests/ hoặc web/tests/ cho kiểm thử; thư mục runtime riêng cho database và dữ liệu người dùng. app.py hiện tại vẫn là bản Streamlit dự phòng trong quá trình chuyển đổi.')

h('6. Lịch triển khai cập nhật cho ba người')
p('Cột A và B giữ nội dung kế hoạch trước. Cột C được thay bằng các mốc phát triển web. Trước vòng loại, giữ bản trình diễn ổn định; web mới được phát triển ở nhánh riêng để hạn chế ảnh hưởng việc trình bày.')
table(['Thời gian','A — Dữ liệu','B — AI','C — Web và mốc bàn giao'],[
    ['09–11/12','Viết hướng dẫn nhãn; tạo 40–60 ca phát triển mới','Phân tích lỗi v0.2; sửa lỗi có phạm vi rõ','Giữ bản vòng loại ổn định; chốt luồng web, API contract và scaffold riêng'],
    ['12/12','Ghi câu hỏi về dữ liệu','Ghi phản biện về mô hình','Ghi phản biện về trải nghiệm và nhu cầu sản phẩm'],
    ['13–19/12','Hoàn thiện bộ bổ sung và chia tập; giữ riêng test','Làm hybrid cải tiến và công cụ so sánh','Frontend/backend/SQLite; tạo, nhập, lưu và mở lại phiên; tích hợp v0.2 thật'],
    ['20–26/12','Gán nhãn chéo, phân tích lỗi validation','Thử mô hình theo lượt; so sánh trên cùng validation','Hoàn thiện workspace, sửa tin, revision, dẫn đến trích đoạn và vòng bổ sung thông tin'],
    ['27/12–02/01','Hoàn thiện đánh giá và kiểm tra nhãn','Kiểm tra độ tin cậy, ngưỡng và hiệu năng','Kiểm thử API/trình duyệt; thử với người dùng; sửa lỗi; chốt mô hình ứng viên vào web'],
    ['03–05/01','Chạy đánh giá cuối trên test giữ riêng','Đóng băng mô hình và cấu hình','Đóng băng tính năng, đóng gói và chạy thử máy thứ hai; bản web chung kết'],
    ['06–07/01','Hoàn thiện bảng và báo cáo','Chuẩn bị trả lời phản biện AI','Quay video quy trình web mới; demo dự phòng; đồng bộ phiên bản với slide và báo cáo'],
])

h('7. Tiêu chí chốt bản phát hành')
p('Các tiêu chí này là mục tiêu đề xuất, chưa phải kết quả đã đạt. So sánh mô hình cũ và mới trên cùng dữ liệu; không dùng điểm 0,9924 của tập cũ làm yêu cầu bắt buộc cho một tập mới khó hơn.')
table(['Hạng mục','Điều kiện chốt'],[
    ['A — dữ liệu','Có hướng dẫn nhãn, nguồn gốc, cách chia tập và test giữ riêng'],
    ['B — mô hình','Chọn bằng validation; có đối chứng; không ép/chặn nhãn cao bằng luật; có số đo nhóm khó và hiệu năng'],
    ['C — quy trình web','Người dùng tự nhập → phân tích thật → xem thông tin → bổ sung/sửa → lưu → mở lại → xuất'],
    ['C — tính nhất quán','Kết quả gắn đúng phiên/revision/model; dữ liệu còn khi tải lại; lỗi có thể xử lý'],
    ['C — bàn giao','Frontend build được, backend và database chạy được, có hướng dẫn, kiểm thử và xác nhận trên máy thứ hai'],
    ['Toàn nhóm','Video, slide, báo cáo và web dùng cùng phiên bản; có bản dự phòng cho trình diễn'],
])

h('8. Cách phối hợp và việc bắt đầu ngay')
bullets([
    'Mỗi ngày trao đổi 15 phút về việc đã xong, việc đang bị chặn và thay đổi hợp đồng tích hợp.',
    'Mỗi công việc ghi người phụ trách, đầu ra, hạn và cách kiểm tra; một thành viên khác xem lại trước khi gộp.',
    'A phụ trách schema dữ liệu/đánh giá; B phụ trách lõi suy luận và model manifest; C phụ trách ứng dụng web, API và database. Các thay đổi ở ranh giới phải được thống nhất.',
    'Mỗi tuần có một bản chạy được. Mọi lần thực nghiệm lưu dữ liệu, mô hình, ngưỡng và cấu hình.',
    'Chọn mô hình bằng validation; test cuối đánh giá bản đã chốt. Dữ liệu nhập trên web không tự động đưa vào tập train/test.',
    'Trước quay video hoặc trình bày, đóng băng phiên bản để số liệu và hành vi của web thống nhất.',
])
table(['Người','Việc bắt đầu','Đầu ra cuối buổi'],[
    ['A','Viết hướng dẫn nhãn và 20 ca khó đầu tiên','Bản rubric cùng ví dụ có thể rà soát'],
    ['B','Lập bảng lỗi hiện tại theo nhóm','Danh sách lỗi và cấu hình baseline được giữ lại'],
    ['C','Vẽ luồng sản phẩm, ba vùng workspace, schema API; dựng frontend/backend tối thiểu','Khung web riêng và một API gọi được mô hình v0.2'],
])
p('Ghi chú dữ liệu và phạm vi nghiên cứu tiếp tục lưu trong tài liệu local. Giao diện sản phẩm tập trung vào luồng sử dụng và thông tin hỗ trợ người dùng hiểu kết quả. Tài liệu này là kế hoạch triển khai; chưa xác nhận các chức năng web mới đã được xây dựng.')

h('9. Tài liệu kỹ thuật tham khảo')
for item in [
    'Chia dữ liệu theo nhóm: https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data',
    'Hiệu chỉnh xác suất: https://scikit-learn.org/stable/modules/calibration.html',
    'React — Quick Start: https://react.dev/learn',
    'Vite — Getting Started: https://vite.dev/guide/',
    'FastAPI — SQL databases: https://fastapi.tiangolo.com/tutorial/sql-databases/',
]: p(item)

doc.core_properties.title = 'TurnGuard — Kế hoạch nâng cấp nhóm 3 người'
doc.core_properties.subject = 'Giữ nguyên A/B; C phát triển ứng dụng web frontend, backend và lưu trữ'
doc.save(DEST)

# Verify that every A/B text item survives writing into the Word document.
saved = Document(DEST)
all_text = '\n'.join([x.text for x in saved.paragraphs] + [c.text for t in saved.tables for row in t.rows for c in row.cells])
for blocks in [A,B]:
    for kind,value in blocks:
        values = [value] if kind in ('p','h2') else value if kind=='bullets' else [s for row in [value[0],*value[1]] for s in row]
        for item in values: assert item in all_text, ('A/B missing',item)
for required in ['C4. Xây backend API và lớp tích hợp mô hình','C5. Lưu trữ hội thoại và phiên bản kết quả','C9. Ước lượng công việc và đầu ra bàn giao']:
    assert required in all_text
audit = {'file': str(DEST),'date':'2026-12-09','A_content_preserved':True,'B_content_preserved':True,'C_scope':'Full web application: frontend, backend API, database, AI integration, testing, packaging','paragraphs':len(saved.paragraphs),'tables':len(saved.tables),'sha256':hashlib.sha256(DEST.read_bytes()).hexdigest()}
(REVIEW/'checks.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2))
