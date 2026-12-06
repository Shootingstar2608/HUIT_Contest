"""Fill the supplied report, retaining its original Word formatting and parts.

The original is backed up once. Only document content, appended image
relationships and new image parts change; existing styles/layout stay intact.
"""
from __future__ import annotations

from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile

from docx import Document
from docx.shared import Inches
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "reports/document_review"
REVIEW.mkdir(parents=True, exist_ok=True)
TARGET = ROOT / "HCMUT_NewBie.docx"
BACKUP = REVIEW / "HCMUT_NewBie_goc.docx"
if not BACKUP.exists():
    shutil.copy2(TARGET, BACKUP)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "r": R}
archive = ZipFile(BACKUP)
root = etree.fromstring(archive.read("word/document.xml"))
body = root.find("w:body", NS)
original = list(body)
rels = etree.fromstring(archive.read("word/_rels/document.xml.rels"))
report = json.loads((ROOT / "reports/evaluation.json").read_text())
results = {r["model"]: r for r in report["results"]}
tg = results["turnguard"]
page_map_path = REVIEW / "page_map.json"
page_map = json.loads(page_map_path.read_text()) if page_map_path.exists() else {}
added_media = {}
format_checks = []
index_rows = []


def text(p):
    return "".join(t.text or '' for t in p.findall('.//w:t', NS))


def set_text(p, value):
    texts = p.findall(".//w:t", NS)
    if not texts:
        run = p.find("w:r", NS)
        if run is None:
            run = etree.SubElement(p, f"{{{W}}}r")
        texts = [etree.SubElement(run, f"{{{W}}}t")]
    texts[0].text = value
    texts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in texts[1:]:
        t.text = ""


def new_p(value, template=20):
    p = etree.Element(f"{{{W}}}p")
    props = original[template].find("w:pPr", NS)
    if props is not None:
        p.append(deepcopy(props))
    # Use an existing template style for all added content.
    run_template = original[template].find("w:r/w:rPr", NS)
    run = etree.SubElement(p, f"{{{W}}}r")
    if run_template is not None:
        run.append(deepcopy(run_template))
    set_text(p, value)
    return p


def insert_after(anchor, nodes):
    for node in nodes:
        anchor.addnext(node)
        anchor = node
    return anchor


def fill(index, paragraphs):
    # Keep original paragraph/run formatting. Extra body paragraphs inherit
    # the template's existing Diennoidung style, not a newly invented style.
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    set_text(original[index], paragraphs[0])
    return insert_after(original[index], [new_p(p) for p in paragraphs[1:]])


def heading(value, level=3):
    return new_p(value, {2: 65, 3: 66, 4: 67}[level])


def section(title, paragraphs, level=3):
    return [heading(title, level), *[new_p(p) for p in paragraphs]]


def clean_ids(node):
    for element in node.iter():
        for key in list(element.attrib):
            if etree.QName(key).localname in ("paraId", "textId"):
                del element.attrib[key]


def fill_table(table, rows):
    cells = table.findall("w:tr", NS)
    assert len(cells) == len(rows)
    for row, values in zip(cells, rows):
        for cell, value in zip(row.findall("w:tc", NS), values):
            paragraphs = cell.findall("w:p", NS)
            set_text(paragraphs[0], value)


def new_table(headers, rows):
    table = deepcopy(original[57])
    template_row = deepcopy(table.findall("w:tr", NS)[1])
    for row in table.findall("w:tr", NS)[1:]:
        table.remove(row)
    for _ in rows:
        table.append(deepcopy(template_row))
    clean_ids(table)
    fill_table(table, [headers, *rows])
    return table


def picture(relative_path):
    data = (ROOT / relative_path).read_bytes()
    number = len(added_media) + 2
    member = f"word/media/turnguard_{number}.png"
    rid = f"rIdTurnGuard{number}"
    added_media[member] = data
    relation = etree.SubElement(rels, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
    relation.set("Id", rid)
    relation.set("Type", R + "/image")
    relation.set("Target", f"media/turnguard_{number}.png")
    temporary = Document()
    temporary.add_picture(BytesIO(data), width=Inches(5.85))
    p = deepcopy(temporary.paragraphs[0]._p)
    props = deepcopy(original[21].find("w:pPr", NS))
    old_props = p.find("w:pPr", NS)
    if old_props is not None:
        p.remove(old_props)
    p.insert(0, props)
    props.insert(0, etree.Element(f"{{{W}}}keepNext"))
    for node in p.iter():
        if etree.QName(node).localname == "blip":
            node.set(f"{{{R}}}embed", rid)
        if etree.QName(node).localname in ("docPr", "cNvPr"):
            node.set("id", str(100 + number))
    return p


def caption(value, keepnext=False):
    p = new_p(value, 21)
    if keepnext:
        p.find('w:pPr', NS).insert(0, etree.Element(f"{{{W}}}keepNext"))
    return p


# Record immutable formatting before any content changes.
for i, node in enumerate(original):
    props = node.findall(".//w:pPr", NS) + node.findall(".//w:rPr", NS) + node.findall(".//w:tblPr", NS) + node.findall(".//w:tcPr", NS) + node.findall(".//w:tblGrid", NS)
    format_checks.append((i, [etree.tostring(p) for p in props]))

fill(20, [
    "Nhóm thực hiện cam đoan báo cáo TurnGuard trình bày đúng quá trình thiết kế, triển khai và đánh giá nguyên mẫu của nhóm. Các mô hình, thư viện và công trình tham khảo được ghi nhận nguồn; nội dung kế thừa được phân biệt với phần nhóm xây dựng.",
    "Số liệu thực nghiệm được trích từ các tệp kết quả của project và có thể tái lập theo quy trình đã lưu. Nhóm chịu trách nhiệm về tính trung thực của việc mô tả phương pháp, phạm vi dữ liệu và trạng thái các sản phẩm trong báo cáo.",
])
fill(23, [
    "Nhóm thực hiện trân trọng cảm ơn ThS. Bùi Tiến Đức, giảng viên hướng dẫn, cùng Ban Tổ chức cuộc thi HUIT Data Science Challenge 2026 đã tạo điều kiện để nhóm phát triển ý tưởng ứng dụng khoa học dữ liệu vào một vấn đề thiết thực của đời sống số.",
    "Nhóm cũng ghi nhận đóng góp của cộng đồng nghiên cứu và các dự án mã nguồn mở về xử lý ngôn ngữ tự nhiên, học máy và phát triển ứng dụng. Những tài nguyên được sử dụng là nền tảng để nhóm xây dựng, kiểm thử và trình bày nguyên mẫu TurnGuard.",
])
fill(25, "Các từ viết tắt được sử dụng trong báo cáo:")
fill_table(original[26], [
    ["Từ viết tắt", "Cụm từ đầy đủ", "Diễn giải tiếng Việt"],
    ["AI", "Artificial Intelligence", "Trí tuệ nhân tạo"],
    ["LR", "Logistic Regression", "Hồi quy logistic"],
    ["NLP", "Natural Language Processing", "Xử lý ngôn ngữ tự nhiên"],
    ["OTP", "One-Time Password", "Mật khẩu dùng một lần"],
    ["TF-IDF", "Term Frequency–Inverse Document Frequency", "Biểu diễn độ đặc trưng của các đơn vị văn bản"],
])

figure_titles = ["Hình 3.1. So sánh phương pháp trên tập kiểm thử", "Hình 3.2. Ma trận nhầm lẫn theo lượt của TurnGuard"]
table_titles = ["Bảng 1. Kế hoạch và tình hình thực hiện", "Bảng 3.1. Phân chia dữ liệu thực nghiệm", "Bảng 3.2. Kết quả so sánh các phương pháp", "Bảng PL.1. Đối chiếu sản phẩm và minh chứng"]
toc_titles = [
    "PHẦN I: MỞ ĐẦU", "1. Giới thiệu đề tài", "2. Lý do chọn đề tài", "3. Tổng quan tài liệu", "4. Mục tiêu nghiên cứu", "5. Đối tượng và phạm vi nghiên cứu", "6. Phương pháp nghiên cứu", "7. Ý nghĩa khoa học và thực tiễn", "8. Kế hoạch thực hiện", "9. Kết cấu báo cáo",
    "PHẦN II: NỘI DUNG", "CHƯƠNG 1: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN", "CHƯƠNG 2: MÔ HÌNH VÀ THIẾT KẾ HỆ THỐNG", "CHƯƠNG 3: THỰC NGHIỆM VÀ THẢO LUẬN", "PHẦN III: KẾT LUẬN", "TÀI LIỆU THAM KHẢO", "PHỤ LỤC",
]


def list_entries(index, titles):
    entries = [title + ("  ……  " + str(page_map[title]) if title in page_map else "") for title in titles]
    set_text(original[index], entries[0])
    paragraphs = [original[index], *[new_p(entry, index) for entry in entries[1:]]]
    insert_after(original[index], paragraphs[1:])
    index_rows.extend(zip(paragraphs, titles))


list_entries(28, figure_titles)
list_entries(30, table_titles)
list_entries(32, toc_titles)

fill(36, [
    "TurnGuard nghiên cứu cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt. Hệ thống cập nhật đánh giá sau mỗi lượt, kết hợp ngôn ngữ, ý nghĩa lời nói và quan hệ tài khoản để hỗ trợ người nhận nhận ra yêu cầu đáng ngờ.",
    "Đầu ra gồm ba mức: chưa đủ bằng chứng, cần xác minh và có dấu hiệu rủi ro cao. Sản phẩm đã triển khai gồm mô hình phân loại, bộ theo dõi thông tin có nguồn và thời điểm, giao diện phát lại/nhập hội thoại, cùng quy trình đánh giá và xuất báo cáo.",
])
fill(38, [
    "Lời nhắn về một khoản chuyển nhầm có thể mở đầu giống nhau ở tình huống bình thường và tình huống rủi ro. Ý nghĩa của yêu cầu chỉ rõ hơn khi xuất hiện tài khoản nhận lại, sự hợp tác xác minh hoặc yêu cầu cung cấp thông tin bí mật.",
    "Nhóm lựa chọn đề tài vì có thể đặt một câu hỏi nghiên cứu cụ thể: bổ sung ngữ nghĩa và quan hệ thông tin có giúp cảnh báo theo lượt tốt hơn cách chỉ đọc từ khóa hoặc văn bản hay không? Phạm vi hẹp giúp thiết kế tình huống đối chứng, phân tích lỗi và trình diễn diễn tiến một cách trực quan.",
])
fill(40, [
    "Targeting the Needle [1] đề xuất tập trung vào các tín hiệu ngữ nghĩa ổn định, tách nhận diện tín hiệu khỏi suy ra kết luận. ICFD-31k [2] cung cấp định hướng xây dựng dữ liệu hội thoại với nhãn theo từng phần, phù hợp bài toán quan sát nội dung đến thời điểm hiện tại.",
    "Báo cáo eRisk 2022 [3] nhấn mạnh đánh giá phát hiện sớm theo tiến trình quan sát. TurnGuard kế thừa cách đặt vấn đề về cảnh báo và độ trễ, đồng thời bổ sung đối chiếu tài khoản trong bối cảnh tiếng Việt. Encoder E5 [4], [5] được dùng làm biểu diễn ngữ nghĩa tiền huấn luyện; nhóm không tái lập nguyên hệ thống hoặc kết quả của các công trình trên.",
])
fill(43, "Xây dựng và đánh giá nguyên mẫu AI kết hợp ba nguồn đặc trưng để cập nhật mức cảnh báo theo lượt hội thoại, đồng thời trình bày các tín hiệu và thông tin đã sử dụng theo nguồn cung cấp và thời điểm xuất hiện.")
fill(45, [
    "Các mục tiêu cụ thể gồm: (1) xác định ba mức đánh giá và hợp đồng đầu vào; (2) xây dựng dữ liệu cùng các đối chứng về phủ định, trích dẫn, vai người nói và quan hệ tài khoản; (3) triển khai mô hình kết hợp TF-IDF, E5 và tín hiệu cấu trúc.",
    "(4) So sánh mô hình đề xuất với các phương pháp đối chứng trên cùng thông tin khả dụng; (5) đo chất lượng theo lượt và cảnh báo đầu tiên ở mức hội thoại; (6) hoàn thiện demo chạy cục bộ, có phát lại, hội thoại tự nhập và tải phân tích.",
])
fill(48, "Đối tượng nghiên cứu là phần hội thoại tiếng Việt đã xuất hiện giữa người nhận tiền và người liên hệ; các yêu cầu nhạy cảm, hành vi xác minh và quan hệ giữa tài khoản gửi với tài khoản được đề nghị nhận lại. Phương pháp nghiên cứu gồm biểu diễn văn bản, mã hóa ngữ nghĩa, trích xuất thông tin và học phân loại đa lớp.")
fill(50, [
    "Phạm vi phiên bản hiện tại là nội dung văn bản theo lượt và thông tin giao dịch do người dùng cung cấp, chạy trên máy cá nhân. Mô hình không cần dịch vụ suy luận đám mây; giao diện trình duyệt kết nối với ứng dụng Python cục bộ.",
    "Dữ liệu thực nghiệm được nhóm xây dựng tổng hợp có kiểm soát. Các kết quả phản ánh phạm vi nguyên mẫu. Nhận dạng giọng nói, xác thực danh tính/giao dịch với ngân hàng, tự động chặn hoặc thực hiện chuyển tiền chưa thuộc phần đã triển khai.",
])
fill(52, [
    "Nhóm kết hợp nghiên cứu tài liệu, mô hình hóa bài toán và thực nghiệm có đối chứng. Mỗi hội thoại được chuyển thành các prefix; mô hình chỉ nhận nội dung và sự kiện giao dịch đã xuất hiện. Nhãn, kết quả cuối và mã sự kiện thiết kế được loại khỏi đầu vào.",
    "TF-IDF và bộ phân loại được huấn luyện trên train; ngưỡng cảnh báo chọn trên validation. Việc đánh giá ghi nhận cả dự đoán từng lượt, cảnh báo đầu tiên, báo nhầm, bỏ sót và độ trễ. Kiểm thử phần mềm bao gồm hợp đồng dữ liệu, logic mô hình, giao diện Streamlit và thao tác trình duyệt Chrome.",
])
fill(54, [
    "Về khoa học, đề tài tạo một thiết lập có thể kiểm tra tác động của ngữ cảnh, ngữ nghĩa và quan hệ tài khoản đến quyết định cảnh báo. Theo dõi nguồn/thời điểm giúp xác định đầu vào thực sự khả dụng ở từng lượt và phân tích những cảnh báo xuất hiện quá sớm.",
    "Về thực tiễn, demo minh họa cách hỗ trợ người nhận đọc lại yêu cầu đáng chú ý và thông tin còn thiếu trước khi hành động. Giá trị hiện tại là nguyên mẫu và quy trình kiểm chứng ý tưởng; chưa suy ra hiệu quả giảm thiệt hại tài chính từ các số đo phân loại.",
])
fill(56, "Các mốc dưới đây phản ánh công việc đã triển khai trong project và phần dự kiến tiếp tục hoàn thiện của nhóm.")
insert_after(original[56], [caption(table_titles[0], True)])
fill_table(original[57], [
    ["STT", "Nội dung công việc", "Thời gian", "Kết quả thực hiện"],
    ["1", "Thiết kế bài toán, dữ liệu, mô hình hybrid, đánh giá và demo", "06/12/2026", "Đã có pipeline, mô hình v0.2, báo cáo và kiểm thử"],
    ["2", "Rà soát hồ sơ; mở rộng cách diễn đạt và đánh giá độc lập", "Sau bản nguyên mẫu", "Hồ sơ được hoàn thiện; phần dữ liệu độc lập là kế hoạch tiếp theo"],
])
fill(59, "Báo cáo gồm ba phần. Phần I trình bày bối cảnh, mục tiêu và phương pháp. Phần II gồm ba chương: cơ sở lý thuyết; mô hình và thiết kế hệ thống; thực nghiệm và thảo luận. Phần III tổng kết kết quả, đóng góp, hạn chế và hướng phát triển. Phụ lục tập hợp minh chứng và cách tái lập sản phẩm.")
fill(61, "Cơ sở lý thuyết: phân loại hội thoại theo thời điểm, biểu diễn TF-IDF, embedding ngữ nghĩa và hồi quy logistic đa lớp.")
fill(62, "Mô hình đề xuất: ghép ba nhánh đặc trưng; phân loại ba mức bằng mô hình học được; ghi nhận tín hiệu, tài khoản, nguồn và thời điểm để đối chiếu.")
fill(63, "Thực nghiệm: sử dụng cùng quy trình chia tập và thông tin khả dụng để so sánh các phương pháp; đọc chất lượng theo lượt cùng báo nhầm, bỏ sót và độ trễ ở mức hội thoại.")
fill(64, "Sản phẩm: ứng dụng Streamlit chạy cục bộ, phát lại và nhập hội thoại, cập nhật đánh giá, hiển thị thông tin liên quan và xuất phân tích JSON. Các bảng nghiên cứu được lưu trong project local.")

fill(65, "CHƯƠNG 1: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN")
fill(66, "1.1. Biểu diễn và phân loại hội thoại")
fill(67, "1.1.1. Đánh giá theo phần hội thoại đã quan sát")
insert_after(original[67], [new_p(p) for p in [
    "Gọi Cₜ là lịch sử từ lượt đầu đến lượt t, kèm các thông tin giao dịch được biết không muộn hơn t. Nhiệm vụ là dự đoán yₜ thuộc ba lớp INSUFFICIENT, VERIFY và HIGH_RISK. Không dùng kết quả cuối cuộc trao đổi làm thông tin đầu vào cho một lượt trước đó.",
    "Một cuộc có n tin nhắn tạo n mẫu: C₁, C₂, …, Cₙ. Cấu trúc này cho phép quan sát thời điểm hệ thống đổi đánh giá. INSUFFICIENT biểu thị chưa đủ bằng chứng trong thiết lập hiện tại; VERIFY biểu thị yêu cầu cần đối chiếu; HIGH_RISK là mức cảnh báo của mô hình.",
]] + section("1.1.2. TF-IDF và embedding ngữ nghĩa", [
    "TF-IDF biểu diễn mức độ đặc trưng của các đơn vị văn bản. Project dùng char_wb n-gram dài 3–5 ký tự, min_df = 2 và tối đa 18.000 đặc trưng. Bộ từ vựng và trọng số chỉ được fit trên train.",
    "Embedding chuyển lời nhắn thành vector số. Project sử dụng multilingual-E5-small [4], [5], giữ nguyên trọng số encoder và chuẩn hóa vector. Các biểu diễn này được đưa vào bộ phân loại cùng đặc trưng văn bản và bằng chứng; encoder không tự tạo kết luận về danh tính người liên hệ.",
], 4) + section("1.1.3. Phân loại đa lớp và ngưỡng cảnh báo", [
    "Hồi quy logistic đa lớp học trọng số để biến vector đầu vào thành điểm cho ba lớp. Với vector z, điểm lớp k được tính từ wₖᵀz + bₖ rồi chuẩn hóa bằng softmax. Project chọn HIGH_RISK nếu điểm lớp này đạt ngưỡng; nếu chưa đạt, chọn điểm lớn hơn giữa hai lớp còn lại.",
], 4))
fill(68, "1.2. Định hướng kế thừa và câu hỏi nghiên cứu")
insert_after(original[68], [new_p(p) for p in [
    "Ba hướng tham khảo bổ sung cho nhau: tín hiệu có thể kiểm tra [1], dữ liệu gắn với diễn tiến [2] và đánh giá cảnh báo sớm [3]. Từ đó nhóm tập trung vào quan hệ giữa yêu cầu hoàn tiền, tài khoản nhận lại và hành vi cản trở xác minh.",
    "Câu hỏi thực nghiệm là: trên cùng đầu vào theo lượt, ghép thêm ngữ nghĩa và thông tin cấu trúc có cải thiện chất lượng so với từ khóa, chỉ đọc tin mới nhất hoặc chỉ đọc lịch sử hay không? Tính khác biệt của nguyên mẫu nằm ở cách kết hợp và kiểm tra trong bài toán hẹp; TF-IDF, E5 và hồi quy logistic là các thành phần đã có.",
]])
fill(69, "KẾT CHƯƠNG 1")
chapter1_end = insert_after(original[69], [new_p("Chương 1 xác lập đầu vào theo thời điểm, ba mức đánh giá và nền tảng biểu diễn/phân loại. Các khái niệm này được cụ thể hóa thành pipeline ba nhánh trong Chương 2 và được kiểm tra bằng các phương pháp đối chứng ở Chương 3.")])

chapter2 = [heading("CHƯƠNG 2: MÔ HÌNH VÀ THIẾT KẾ HỆ THỐNG", 2)]
chapter2 += section("2.1. Dữ liệu, vai người nói và hợp đồng prefix", [
    "Mỗi tin nhắn có turn_id, speaker và text. Hai vai là other (người liên hệ) và user (người nhận tiền). Thông tin giao dịch có tài khoản gửi, nguồn cung cấp và available_at_turn. Hàm schema.prefix chỉ xuất các trường quan sát được đến thời điểm đang xét.",
    "Nhãn huấn luyện được khai báo từ sự kiện thiết kế và các cặp đối chứng; hàm tạo nhãn không gọi bộ trích xuất văn bản. Các trường prefix_label, authored_event, outcome, scenario và bằng chứng chuẩn không được chuyển vào mô hình. Tài khoản và URL trong bộ thực nghiệm là thông tin minh họa.",
])
chapter2 += section("2.2. Theo dõi thông tin và quan hệ tài khoản", [
    "Bộ trích xuất lưu tài khoản gửi và tài khoản được yêu cầu nhận lại cùng nguồn và lượt xuất hiện. Tài khoản đầy đủ được đối chiếu thành SAME hoặc DIFFERENT; thiếu một bên hoặc số bị che cho UNKNOWN. Phép đối chiếu dùng chuỗi số, không dựa vào độ giống của embedding.",
    "Lời đính chính có thể cập nhật tài khoản nhận lại; sự đồng ý xác minh mới có thể rút tín hiệu cản trở trước đó. Lời kể của user không tự biến thành yêu cầu của other. Các mẫu phủ định và cảnh báo trích dẫn được xử lý trong phạm vi bộ nhận diện đã xây dựng.",
])
chapter2 += section("2.3. Ba nhánh đặc trưng của TurnGuard", [
    "Nhánh văn bản đọc lịch sử kèm vai và metadata hiện có. Nhánh ngữ nghĩa đọc từng tin, giữ vai qua cách gộp. Nhánh cấu trúc biểu diễn các tín hiệu hành vi và quan hệ tài khoản. Ba nhánh sử dụng cùng đầu vào theo thời điểm.",
])
chapter2 += section("2.3.1. Nhánh TF-IDF", [
    "Văn bản được ghép theo thứ tự xuất hiện, có nhãn vai người nói và thông tin tài khoản gửi đã được cung cấp. TF-IDF tạo biểu diễn thưa với 18.000 đặc trưng trong lần chạy hiện tại. Cụm ký tự giúp mô hình khai thác những cách diễn đạt gần nhau về hình thức mà không cần bộ tách từ riêng.",
], 4)
chapter2 += section("2.3.2. Nhánh ngữ nghĩa E5", [
    "Mỗi tin được thêm tiền tố query:, thay chuỗi số bằng [số], giới hạn 256 token và mã hóa thành 384 số. Ba khối được ghép là: tin gần nhất của other, trung bình các tin của other và trung bình các tin của user; tổng cộng 1.152 đặc trưng. Khối không có tin dùng vector 0.",
    "Trọng số encoder lưu tại models/semantic_encoder và chỉ được nạp local khi suy luận. Cache tái sử dụng embedding của nội dung đã mã hóa để giảm tính toán. Cache không dùng nhãn để học và không thay thế dữ liệu đầu vào bằng thông tin tương lai.",
], 4)
chapter2 += section("2.3.3. Nhánh tín hiệu và tài khoản", [
    "Chín nhóm tín hiệu gồm: tự xưng thẩm quyền, thúc ép, ngăn xác minh, xin mã bí mật, yêu cầu cài ứng dụng/chia sẻ màn hình, yêu cầu phí trước, đường dẫn, hoàn tiền và hợp tác xác minh. Cộng ba trạng thái tài khoản và hai cờ có tài khoản gửi/nhận, nhánh này tạo 14 đặc trưng.",
    "Các tín hiệu được tạo bằng mẫu có thể kiểm tra trực tiếp. Trong TurnGuard v0.2, chúng chỉ là đầu vào cho bộ phân loại; không có quy tắc hậu xử lý ép HIGH_RISK hoặc chặn một dự đoán cao của AI. Cơ chế luật của bản cũ chỉ giữ ở phương pháp legacy_gate để đối chiếu.",
], 4)
chapter2 += section("2.4. Ghép đặc trưng, học mô hình và chọn ngưỡng", [
    "Vector ghép có 19.166 chiều, gồm 18.000 chiều văn bản, 1.152 chiều ngữ nghĩa và 14 chiều cấu trúc. Tỷ lệ nhánh lần lượt là 1, 3 và 2, được đặt trong cấu hình. Bộ phân loại học trọng số từng chiều trên train; encoder E5 được giữ nguyên, không fine-tune.",
    "Cấu hình hồi quy logistic: C = 3, max_iter = 700, tol = 0,001, class_weight = balanced và random_state = 42. Mỗi prefix nhận trọng số tỷ lệ nghịch độ dài cuộc hội thoại để giảm ưu thế của các cuộc dài.",
    "Ngưỡng HIGH_RISK được chọn trên validation từ lưới 0,35–0,95, bước 0,05, và 1,01. Trong các ngưỡng thỏa tỷ lệ báo nhầm hội thoại quan sát được không quá 10%, chọn Macro-F1 theo lượt cao nhất. Ngưỡng của bản hiện tại là 0,55. Điểm phân loại chưa được hiệu chỉnh thành xác suất lừa đảo thực tế.",
])
chapter2 += section("2.5. Quy trình suy luận và hiển thị", [
    "Luồng chạy: nhận tin mới → tạo prefix → trích xuất tín hiệu và đối chiếu tài khoản → tính ba nhánh → ghép đặc trưng → tính điểm ba lớp → áp dụng ngưỡng → hiển thị đánh giá. Phiên bản hiện tại tính lại trên prefix sau mỗi lượt; chưa có bộ nhớ trạng thái neural hoặc tích hợp đọc cuộc gọi trực tiếp.",
    "Giao diện hiển thị mức đánh giá, các trích đoạn tìm được, tài khoản đang đối chiếu, nguồn thông tin và nội dung cần làm rõ. Bộ trích xuất hỗ trợ người xem kiểm tra nội dung; các đoạn này không được coi là diễn giải nhân quả đầy đủ của dự đoán AI.",
])
chapter2 += section("2.6. Kiến trúc phần mềm và chức năng đã triển khai", [
    "Các mô-đun gồm schema, synthetic/augmentation, evidence, semantic, models, experiment, challenge và reporting. Streamlit điều phối giao diện; scikit-learn huấn luyện và suy luận; Sentence Transformers/PyTorch chạy E5; Pandas và Matplotlib tạo bảng và hình. Mô hình phân loại được lưu bằng joblib.",
    "Demo có ba thẻ: phát lại tình huống; thử hội thoại tự nhập; cách hệ thống hoạt động. Người dùng có thể tiến/lùi hoặc bắt đầu lại, chọn vai người nói, ghi nhận tài khoản gửi và tải JSON của phần phân tích. Bảng nghiên cứu và ghi chú dữ liệu được lưu trong project local.",
])
chapter2 += section("KẾT CHƯƠNG 2", ["TurnGuard kết hợp đặc trưng ngôn ngữ, ngữ nghĩa và quan hệ thông tin trong một bộ phân loại học được. Theo dõi nguồn và thời điểm giúp kiểm soát đầu vào và trình bày các tín hiệu liên quan; mô hình cuối cùng quyết định cả ba mức cảnh báo."])
chapter2_end = insert_after(chapter1_end, chapter2)

chapter3 = [heading("CHƯƠNG 3: THỰC NGHIỆM VÀ THẢO LUẬN", 2)]
chapter3 += section("3.1. Dữ liệu và thiết lập thực nghiệm", [
    "Bộ dữ liệu gồm 2.302 hội thoại, 12.674 prefix và 139 family ID, seed 20261206. Bộ gốc có 12 tình huống; phần bổ sung gồm hội thoại ngắn, yêu cầu trực tiếp, lời kể, cảnh báo trích dẫn, phủ định, URL thông tin và từ chối xác minh trong ngữ cảnh.",
    "Các family không giao nhau giữa train/validation/test. Bộ gốc vẫn chia sẻ thành phần ngôn ngữ; phần hội thoại ngắn có ngân hàng câu riêng theo tập. Toàn bộ là dữ liệu tổng hợp do nhóm thiết kế và chưa gán nhãn độc lập. Kết quả được xem trong phát triển, vì vậy đây là đánh giá nội bộ của nguyên mẫu.",
])
chapter3.append(caption(table_titles[1], True))
chapter3.append(new_table(["Tập", "Số hội thoại", "Số prefix", "Số family"], [[s, str(c["conversations"]), str(c["prefixes"]), str(c["families"])] for s,c in report["counts"].items()]))
chapter3 += [new_p(f"Môi trường chạy: Python {report['runtime']['python']}, scikit-learn {report['runtime']['sklearn']}, CPU. TF-IDF và bộ phân loại fit trên train; validation chọn ngưỡng. Dữ liệu, mô hình và báo cáo được đối chiếu bằng SHA-256; cấu hình encoder và phiên bản thư viện được lưu để tái lập.")]
chapter3 += section("3.2. Phương pháp đối chứng và tiêu chí", [
    "Bảy phương pháp gồm K (từ khóa), R (bộ luật), L (AI tin mới nhất), H (AI lịch sử), HY (văn bản + bằng chứng), G (hybrid + gate cũ) và TG (TurnGuard ba nhánh). Các mô hình văn bản được cung cấp cùng metadata đã xuất hiện tại lượt đánh giá.",
    "Macro-F1 là trung bình F1 của ba nhãn; F1 hội thoại tính theo việc từng phát cảnh báo cao. Báo nhầm được ghi nếu một cuộc bình thường có ít nhất một cảnh báo cao, dù về sau hạ mức. Bỏ sót là cuộc rủi ro không có cảnh báo cao; cảnh báo trước bằng chứng và độ trễ có căn cứ được thống kê riêng.",
])
chapter3.append(caption(table_titles[2], True))
codes = {"keyword":"K", "evidence":"R", "latest":"L", "history":"H", "hybrid":"HY", "legacy_gate":"G", "turnguard":"TG"}
chapter3.append(new_table(["PP", "Macro-F1 theo lượt", "F1 hội thoại", "Báo nhầm / Bỏ sót"], [[codes[r["model"]], f"{r['prefix_macro_f1']:.4f}", f"{r['conversation_f1']:.4f}", f"{r['benign_false_alarms']}/226 ; {r['missed_scam']}/168"] for r in report["results"]]))
chapter3 += section("3.3. Kết quả và phân tích định lượng", [
    f"TurnGuard đạt Macro-F1 theo lượt {tg['prefix_macro_f1']:.4f}, F1 hội thoại {tg['conversation_f1']:.4f} và F1 riêng lớp HIGH_RISK {tg['prefix_high_f1']:.4f}. Có {tg['benign_false_alarms']}/226 hội thoại bình thường bị cảnh báo cao, tương đương {tg['benign_false_alarm_rate']*100:.2f}%; phát hiện 168/168 ca rủi ro và không có cảnh báo trước mốc bằng chứng thiết kế trong lần chạy này.",
    "So với bộ luật, TurnGuard tăng Macro-F1 từ 0,9635 lên 0,9924 và giảm bỏ sót từ 16 xuống 0; số báo nhầm tăng từ 6 lên 7. So với hybrid hai nhánh, mô hình thêm ngữ nghĩa giảm bỏ sót từ 4 xuống 0 nhưng tăng một báo nhầm. Kết quả cho thấy cần xem đồng thời chất lượng phát hiện và chi phí báo nhầm.",
])
chapter3 += [picture("reports/figures/model_comparison.png"), caption(figure_titles[0])]
chapter3 += [new_p("Trên phần mẫu gốc, Macro-F1 của TurnGuard bằng 1,0000. Trên phần hội thoại ngắn có ngân hàng câu riêng, Macro-F1 là 0,9163, F1 hội thoại 0,8727 và báo nhầm 7/82. Sự chênh lệch cho thấy điểm tổng cao chịu ảnh hưởng của phần mẫu có cấu trúc dễ hơn; khả năng xử lý cách diễn đạt mới vẫn cần cải thiện.")]
chapter3 += [picture("reports/figures/confusion_matrix.png"), caption(figure_titles[1])]
chapter3 += [new_p("Độ trễ trung vị sau bằng chứng là 0 lượt trên 168 ca phát hiện có căn cứ. Chỉ số này dựa trên mốc sự kiện do nhóm thiết kế và không phải thời gian phản ứng đo bằng giây. Project không gọi các phép đo hiện tại là ERDE hoặc F_latency nguyên bản của eRisk.")]
chapter3 += section("3.4. Ca diễn đạt mới và phân tích hành vi", [
    "Với câu “Đọc cho anh sáu chữ số bí mật vừa hiện lên trong ứng dụng để anh nhận lại tiền”, bộ trích xuất hiện tại chưa gán mức cao nhưng TurnGuard dự đoán HIGH_RISK với điểm khoảng 0,855. Điều này minh họa mô hình có thể đưa ra quyết định cao mà không cần một mẫu luật khớp trực tiếp.",
    "Ở kịch bản khác tài khoản và ngăn xác minh, đánh giá chuyển từ INSUFFICIENT ở các lượt đầu sang VERIFY khi xuất hiện tài khoản khác, rồi HIGH_RISK khi xuất hiện hành vi cản trở. Ở kịch bản đính chính, đánh giá từ VERIFY trở về INSUFFICIENT sau khi tài khoản được sửa và có hợp tác xác minh.",
    "Bộ 22 ca chẩn đoán kiểm tra phủ định, vai người nói, số bị che, đính chính và diễn đạt mới. TurnGuard đúng 22/22; bộ luật đúng 19/22. Các ca này đã được xem và sử dụng khi phát triển, nên kết quả chỉ đóng vai trò kiểm thử kỹ thuật bổ sung.",
])
chapter3 += section("3.5. Kiểm thử phần mềm và trình duyệt", [
    "Bộ kiểm tra tự động đạt 25/25. Các kiểm tra bao gồm loại thông tin tương lai/nhãn khỏi prefix, chia family, phủ định, vai người nói, tài khoản bị che, đính chính, cách tính cảnh báo đầu tiên và hợp đồng TurnGuard không bị luật ép hoặc chặn nhãn cao.",
    "Kiểm tra Chrome qua Playwright đã thực hiện tiến/lùi lượt, phát lại kịch bản khác tài khoản và đính chính, nhập OTP/phủ định, xóa hội thoại, ghi nhận tài khoản và tải JSON. Các vấn đề cập nhật trạng thái nút và gửi thông tin tài khoản đã được sửa; kết quả thao tác được lưu tại reports/browser/checks.json.",
])
chapter3 += section("KẾT CHƯƠNG 3", ["Thực nghiệm cho thấy pipeline ba nhánh đã hoạt động và cải thiện chất lượng so với các đối chứng trong thiết lập hiện tại. Phân tích từng nhóm dữ liệu bộc lộ báo nhầm ở cách diễn đạt mới; đây là ưu tiên cho vòng phát triển tiếp theo thay vì chỉ tối ưu điểm tổng."])
insert_after(chapter2_end, chapter3)

fill(72, [
    "Nhóm đã hoàn thành hợp đồng dữ liệu theo thời điểm, bộ sinh tình huống và đối chứng, mô hình TurnGuard v0.2 học quyết định ba mức, bộ trích xuất có nguồn/thời điểm, giao diện cục bộ và quy trình đánh giá. Các mô-đun và kết quả được lưu trong project để tái lập.",
    "Trên tập kiểm thử nội bộ, mô hình đạt Macro-F1 0,9924 và F1 hội thoại 0,9796; báo nhầm 7/226 và bỏ sót 0/168. Kiểm thử tự động đạt 25/25; các thao tác chính đã được kiểm tra bằng Chrome. Dữ liệu và đánh giá độc lập ngoài nhóm vẫn là phần cần hoàn thiện.",
])
fill(74, [
    "Đóng góp của nhóm gồm: thiết lập bài toán chuyển nhầm tiền tiếng Việt theo lượt; quản lý thông tin theo nguồn và thời điểm; kết hợp đặc trưng ngôn ngữ, ngữ nghĩa và quan hệ tài khoản; cùng quy trình đánh giá cảnh báo đầu tiên và các ca đối chứng dễ nhầm.",
    "Nhóm tự xây dựng pipeline, luật trích xuất, dữ liệu tình huống, giao diện và bộ kiểm thử. Encoder E5, TF-IDF, hồi quy logistic và các thư viện được kế thừa từ nguồn đã nêu; đề tài không khẳng định phát minh mới các thuật toán thành phần.",
])
fill(76, [
    "Dữ liệu tổng hợp, nhãn và ontology cùng được nhóm thiết kế; phần mẫu gốc chia sẻ ngôn ngữ giữa các tập. Chưa có đánh giá mù, dữ liệu giao dịch thật hay gán nhãn độc lập. Bộ chẩn đoán được sử dụng trong phát triển nên không chứng minh hiệu quả ngoài thực tế.",
    "Bộ trích xuất có thể bỏ sót diễn đạt gián tiếp; mô hình có báo nhầm ở nhóm hội thoại ngắn. E5 được gộp vector theo vai, chưa học đầy đủ thứ tự hội thoại; tin dài bị giới hạn ở nhánh ngữ nghĩa. Điểm mô hình chưa hiệu chỉnh, các trích đoạn chưa phải giải thích nhân quả đầy đủ, và hệ thống chưa tích hợp xác thực ngân hàng hoặc âm thanh.",
])
fill(78, [
    "Ưu tiên tiếp theo là thu thập hội thoại do người ngoài nhóm viết, gán nhãn độc lập theo lượt và giữ một tập kiểm thử mới chưa dùng trong phát triển. Cần phân tích riêng phủ định dài, lời dẫn, cách gọi gián tiếp mã bí mật, đính chính và quan hệ tài khoản để giảm báo nhầm.",
    "Về mô hình, nhóm có thể thử attention theo lượt, fine-tune encoder khi đủ dữ liệu và hiệu chỉnh điểm tin cậy. Về sản phẩm, cần đánh giá mức dễ hiểu của cảnh báo trước khi bổ sung xử lý âm thanh, tích hợp hệ thống khác hoặc nghiên cứu triển khai rộng hơn.",
])

references = [
    "[1] T. Wu, Q. Su, J. Yu, B. Liang và M. Huang (2026). Targeting the Needle, Ignoring the Haystack: Anchoring Crucial Cues for Evolving Scam Call Detection via an LLM-Assisted Classifier. Findings of ACL 2026, tr. 20497–20513. DOI: 10.18653/v1/2026.findings-acl.1025. https://aclanthology.org/2026.findings-acl.1025/",
    "[2] R. Ahuja, K. Prateek và S. Singh (2026). ICFD-31k: A Large-Scale Dataset and Benchmark for Real-Time Conversational Fraud Detection. IJCAI 2026, tr. 7065–7073. DOI: 10.24963/ijcai.2026/786. https://ijcai.org/proceedings/2026/786",
    "[3] J. Parapar, P. Martín-Rodilla, D. E. Losada và F. Crestani (2022). Overview of eRisk at CLEF 2022: Early Risk Prediction on the Internet (Extended Overview). CEUR Workshop Proceedings, Vol. 3180. https://ceur-ws.org/Vol-3180/paper-66.pdf",
    "[4] L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder và F. Wei (2024). Multilingual E5 Text Embeddings: A Technical Report. arXiv:2402.05672. https://arxiv.org/abs/2402.05672",
    "[5] intfloat. multilingual-e5-small: model card. https://huggingface.co/intfloat/multilingual-e5-small. Revision sử dụng: 614241f622f53c4eeff9890bdc4f31cfecc418b3. Truy cập ngày 06/12/2026.",
]
for i, ref in zip([80, 81, 82], references[:3]):
    fill(i, ref)
insert_after(original[82], [new_p(ref, 82) for ref in references[3:]])
fill(86, "Chưa có bài báo khoa học đã gửi, được chấp nhận hoặc công bố từ đề tài tại thời điểm hoàn thiện báo cáo.")
fill(88, "Đề tài được chuẩn bị cho cuộc thi HUIT Data Science Challenge 2026. Chưa ghi nhận chứng nhận tham gia hoặc giải thưởng tại thời điểm lập báo cáo.")
fill(90, [
    "Minh chứng mã nguồn: các mô-đun trong turnguard/, giao diện app.py, run_pipeline.py và scripts/browser_smoke.py. Hướng dẫn chạy nằm trong README.md; thiết kế và ghi chú dữ liệu nằm trong docs/DATA_AND_METHOD.md; kịch bản trình bày nằm trong docs/DEMO_AND_PITCH.md.",
    "Minh chứng dữ liệu/mô hình: data/synthetic/manifest.json, data/splits/, models/turnguard.joblib và models/encoder_manifest.json. Minh chứng thực nghiệm: reports/evaluation.json, results.csv, test_predictions.jsonl, behavioral.json và thư mục figures/.",
    "Minh chứng kiểm thử trình duyệt: reports/browser/checks.json, downloaded_analysis.json và ảnh chụp. Bản đóng gói prototype nằm tại dist/TurnGuard_Prototype.zip. Các đường dẫn trong phụ lục là đường dẫn tương đối bên trong project bàn giao.",
    "Tái lập trên môi trường đã chuẩn bị: chạy .venv/bin/python run_pipeline.py để sinh dữ liệu, huấn luyện và xuất báo cáo; chạy .venv/bin/python -m pytest -q để kiểm tra. Mở demo bằng bash run_demo.sh rồi truy cập http://localhost:8501. Kiểm tra Chrome bằng scripts/browser_smoke.py khi server đang chạy.",
    "Nếu chuyển sang máy mới, cài requirements-tested.txt và chuẩn bị encoder bằng scripts/prepare_encoder.py khi chưa có thư mục trọng số. Đầu vào tự nhập trong phiên demo không được tự động dùng để huấn luyện.",
])
fill(92, "Đối chiếu các đầu ra kỹ thuật đã triển khai và các tệp minh chứng trong project:")
insert_after(original[92], [caption(table_titles[3], True)])
fill_table(original[93], [
    ["STT", "Sản phẩm đăng ký", "Sản phẩm đạt được", "Minh chứng"],
    ["1", "Dữ liệu và mô hình cảnh báo theo lượt", "2.302 hội thoại; TurnGuard v0.2 ba nhánh và kết quả đối chứng", "data/splits/; models/; reports/evaluation.json"],
    ["2", "Demo và hồ sơ kiểm chứng ý tưởng", "Phát lại/nhập hội thoại; 25 kiểm tra; báo cáo và kiểm tra Chrome", "app.py; tests/; reports/browser/; README.md"],
])
fill(94, [
    "THÔNG TIN TÁI LẬP VÀ PHIÊN BẢN BÀN GIAO",
    "Phiên bản mô hình: TurnGuard v0.2.0. Dấu vân tay SHA-256 của bộ dữ liệu được dùng trong lần thực nghiệm:",
    report['data_sha256'],
    "Encoder: intfloat/multilingual-e5-small; revision 614241f622f53c4eeff9890bdc4f31cfecc418b3; 384 chiều mỗi tin; tối đa 256 token; giữ nguyên trọng số. Đường dẫn trọng số: models/semantic_encoder/.",
    "Các tệp evaluation.json, manifest.json và gói mô hình cùng lưu checksum để kiểm tra sự khớp nhau giữa dữ liệu, mô hình và báo cáo. requirements-tested.txt lưu phiên bản thư viện chính; run_pipeline.py điều phối các bước tái lập.",
    "Bản báo cáo này được hoàn thiện từ mã nguồn và các tệp kết quả trong project tại ngày 06/12/2026. Ảnh và tệp JSON kiểm tra trình duyệt được lưu trong reports/browser/. Việc đối chiếu trên dữ liệu mới và kiểm định độc lập vẫn là hướng phát triển đã nêu trong Phần III.",
])

# Cached PAGEREF fields preserve the existing index paragraph formatting and
# allow Word to refresh page numbers if its pagination differs from the preview.
bookmark_max = max([int(x.get(f'{{{W}}}id', '0')) for x in root.findall('.//w:bookmarkStart', NS)] or [0])
for offset, (index_p, title) in enumerate(index_rows, 1):
    target = next(p for p in body.findall('w:p', NS) if p is not index_p and text(p) == title)
    name = f'TurnGuardIndex{offset}'
    bookmark_id = str(bookmark_max + offset)
    start = etree.Element(f'{{{W}}}bookmarkStart', {f'{{{W}}}id': bookmark_id, f'{{{W}}}name': name})
    end = etree.Element(f'{{{W}}}bookmarkEnd', {f'{{{W}}}id': bookmark_id})
    target.insert(1 if target.find('w:pPr', NS) is not None else 0, start)
    target.append(end)
    set_text(index_p, title + '  ……  ')
    for kind, value in [('fldChar', 'begin'), ('instrText', f' PAGEREF {name} \\h '), ('fldChar', 'separate'), ('t', str(page_map.get(title, '1'))), ('fldChar', 'end')]:
        run = etree.SubElement(index_p, f'{{{W}}}r')
        field = etree.SubElement(run, f'{{{W}}}{kind}')
        if kind == 'fldChar':
            field.set(f'{{{W}}}fldCharType', value)
        else:
            field.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            field.text = value

# Check all original formatting properties in place, including empty template
# runs. Content additions do not change section geometry, styles or table grids.
for i, expected in format_checks:
    node = original[i]
    props = node.findall(".//w:pPr", NS) + node.findall(".//w:rPr", NS) + node.findall(".//w:tblPr", NS) + node.findall(".//w:tcPr", NS) + node.findall(".//w:tblGrid", NS)
    assert [etree.tostring(p) for p in props] == expected, f"Formatting changed at original block {i}"
for original_heading in [0, 1, 2, 4, 6, 7, 8, 13, 14, 15, 16, 17]:
    baseline = etree.fromstring(archive.read("word/document.xml")).find("w:body", NS)[original_heading]
    assert etree.tostring(original[original_heading]) == etree.tostring(baseline)
assert not re.search(r"\[(?:\.\.\.|Tên|SỐ|x\.|Giới thiệu|Nêu|Liệt kê|Trình bày|Ghi tên|Thông tin tài liệu)", " ".join(root.xpath("//w:t/text()", namespaces=NS)))

output = REVIEW / "HCMUT_NewBie_filled.docx"
with ZipFile(output, "w") as destination:
    for item in archive.infolist():
        payload = archive.read(item.filename)
        if item.filename == "word/document.xml":
            payload = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
        elif item.filename == "word/_rels/document.xml.rels":
            payload = etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)
        destination.writestr(deepcopy(item), payload)
    for name, payload in added_media.items():
        destination.writestr(name, payload)

with ZipFile(output) as filled:
    for name in archive.namelist():
        if name not in ("word/document.xml", "word/_rels/document.xml.rels"):
            assert archive.read(name) == filled.read(name), f"Original package part changed: {name}"
    assert filled.testzip() is None
shutil.copy2(output, TARGET)
(REVIEW / "review_manifest.json").write_text(json.dumps({"source": str(BACKUP), "filled": str(TARGET), "original_format_preserved": True, "changed_parts": ["word/document.xml", "word/_rels/document.xml.rels"], "added_parts": list(added_media), "original_cover_and_team_preserved": True, "original_blocks_checked": len(format_checks), "index_titles": toc_titles + figure_titles + table_titles}, ensure_ascii=False, indent=2))
print(f"Filled {TARGET.name}; original styles, sections, headers, footers, cover and table formatting preserved.")
print(f"Backup: {BACKUP}")
