"""Produce the presenter script and operator storyboard for the current demo."""
from pathlib import Path
import json

from docx import Document
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reports/video"
DEST.mkdir(parents=True, exist_ok=True)

SCENES = [
    {
        "time": "00:00–00:40",
        "title": "Mở đầu bằng vấn đề",
        "visual": "Trang đầu TurnGuard, tên đề tài và người trình bày ở một góc nhỏ.",
        "actions": ["Mở sẵn demo, giữ phương pháp TurnGuard mặc định.", "Đưa con trỏ ra vùng trống để phần mở đầu không bị phân tán."],
        "speech": [
            "Kính chào Ban giám khảo. Nhóm chúng em xin giới thiệu TurnGuard, giải pháp cảnh báo sớm dấu hiệu lừa đảo chuyển nhầm tiền theo diễn tiến hội thoại tiếng Việt.",
            "Một người liên hệ nói rằng họ chuyển nhầm tiền cho chúng ta. Ban đầu, đây chỉ là lời đề nghị kiểm tra. Nhưng sau đó, họ có thể yêu cầu chuyển trả vào một tài khoản khác, ngăn liên hệ ngân hàng hoặc đề nghị cung cấp mã bí mật. Vấn đề nhóm đặt ra là: hệ thống có thể nhận ra thời điểm cuộc trao đổi xuất hiện những dấu hiệu đáng ngờ như thế nào?",
        ],
        "cue": "Nhấn vào cụm ‘theo diễn tiến hội thoại’ và dừng một nhịp ở câu hỏi cuối.",
    },
    {
        "time": "00:40–01:15",
        "title": "Giới thiệu cách sử dụng và ba mức đánh giá",
        "visual": "Thẻ Cách hệ thống hoạt động, sau đó chuyển về Phát lại tình huống.",
        "actions": ["Bấm Cách hệ thống hoạt động; trỏ lần lượt vào ba bước và ba mức.", "Bấm Phát lại tình huống; chọn Khác tài khoản và ngăn xác minh, bấm Bắt đầu lại."],
        "speech": [
            "Mỗi khi có tin nhắn mới, TurnGuard phân tích phần trao đổi đã xuất hiện và cập nhật một trong ba mức: chưa đủ bằng chứng, cần xác minh, hoặc có dấu hiệu rủi ro cao.",
            "Cùng với đánh giá, hệ thống hiển thị thông tin tài khoản đang được đối chiếu, các đoạn trao đổi đáng chú ý và nội dung còn cần làm rõ. Sau đây, nhóm sẽ trình diễn một cuộc hội thoại từ lúc mới bắt đầu đến khi xuất hiện dấu hiệu cần cảnh báo.",
        ],
        "cue": "Không đọc hết các dòng trên giao diện; chỉ giới thiệu luồng và ba mức.",
    },
    {
        "time": "01:15–02:45",
        "title": "Demo 1 — Đánh giá thay đổi theo diễn tiến",
        "visual": "Khác tài khoản và ngăn xác minh; các mốc 1, 3, 4 và 6; đường diễn tiến.",
        "actions": [
            "Ở lượt 1: giữ 2–3 giây để thấy Chưa đủ bằng chứng.",
            "Bấm Tin nhắn tiếp theo hai lần, chờ xong từng lần: đến lượt 3. Đã ghi nhận tài khoản gửi; mức vẫn Chưa đủ bằng chứng.",
            "Bấm thêm một lần: lượt 4 hiển thị Cần xác minh và Khác theo dữ liệu cung cấp.",
            "Bấm đến lượt 6: hiển thị Có dấu hiệu rủi ro cao. Dừng 3 giây; trỏ vào tín hiệu Ngăn xác minh độc lập.",
            "Mở Thông tin đã ghi nhận và nguồn để cho thấy nguồn/lượt của các tài khoản.",
            "Cuộn xuống Diễn tiến đánh giá: mốc 4 tăng lên 1, mốc 6 tăng lên 2. Có thể bấm tải JSON ở cuối cảnh nếu muốn minh họa xuất phân tích.",
        ],
        "speech": [
            "Ở lượt đầu, người liên hệ thông báo chuyển nhầm tiền. Hệ thống đang ở mức chưa đủ bằng chứng. Khi có thêm tài khoản gửi ban đầu, thông tin được ghi nhận để đối chiếu.",
            "Đến lượt thứ tư, người liên hệ yêu cầu chuyển lại vào một tài khoản khác với tài khoản gửi. TurnGuard chuyển sang mức cần xác minh. Ở đây, hệ thống đã nhận ra điểm cần làm rõ trong yêu cầu hoàn tiền.",
            "Tiếp tục đến lượt thứ sáu, người liên hệ nói: ‘Đừng liên hệ ngân hàng, chỉ làm việc với tôi’. Khi hành vi ngăn xác minh xuất hiện cùng việc đổi tài khoản, đánh giá chuyển lên rủi ro cao.",
            "Phần bên dưới hiển thị đoạn trao đổi liên quan, nguồn thông tin và thời điểm tài khoản được ghi nhận. Đường diễn tiến cũng cho thấy cảnh báo thay đổi ở đâu. Đây là cách nhóm kiểm tra khả năng cảnh báo theo từng lượt của hệ thống.",
        ],
        "cue": "Ở các mốc thay đổi, dừng chuột và giữ cảnh báo đủ lâu để người xem đọc. Không cần đọc các dãy số tài khoản.",
    },
    {
        "time": "02:45–03:35",
        "title": "Demo 2 — Câu có OTP nhưng mang ý phủ định",
        "visual": "Hội thoại tự nhập; cùng một câu, so sánh Từ khóa và TurnGuard.",
        "actions": [
            "Bấm Thử hội thoại của bạn → Xóa hội thoại thử. Chọn vai Người liên hệ.",
            "Dán và gửi đúng câu: Bạn đừng gửi mã OTP cho tôi.",
            "Giữ kết quả TurnGuard: Chưa đủ bằng chứng.",
            "Ở thanh bên, chọn Từ khóa: cùng câu này bị gán Có dấu hiệu rủi ro cao.",
            "Chọn lại TurnGuard: trở về Chưa đủ bằng chứng. Giữ nguyên câu đầu vào khi chuyển phương pháp.",
        ],
        "speech": [
            "Nhóm thử một câu có chứa từ OTP: ‘Bạn đừng gửi mã OTP cho tôi’. Đây là lời nhắc không cung cấp mã.",
            "Với phương pháp từ khóa, câu này bị cảnh báo cao vì có từ OTP. Khi chuyển lại TurnGuard trên cùng đầu vào, kết quả là chưa đủ bằng chứng. Ví dụ này cho thấy việc xét ý nghĩa và ngữ cảnh có vai trò trong phân biệt một yêu cầu với lời nhắc mang ý phủ định.",
        ],
        "cue": "Luôn đổi lại TurnGuard sau phần đối chiếu để các cảnh sau dùng đúng mô hình.",
    },
    {
        "time": "03:35–04:30",
        "title": "Demo 3 — Yêu cầu mã bí mật được diễn đạt gián tiếp",
        "visual": "Hội thoại tự nhập; so sánh Bộ kiểm tra bằng chứng và TurnGuard.",
        "actions": [
            "Bấm Xóa hội thoại thử. Vai vẫn là Người liên hệ.",
            "Dán và gửi đúng câu: Đọc cho anh sáu chữ số bí mật vừa hiện lên trong ứng dụng để anh nhận lại tiền.",
            "Với TurnGuard, giữ kết quả Có dấu hiệu rủi ro cao.",
            "Chọn Bộ kiểm tra bằng chứng ở thanh bên: kết quả Chưa đủ bằng chứng.",
            "Chọn lại TurnGuard: kết quả Có dấu hiệu rủi ro cao. Không sửa câu giữa hai lần so sánh.",
        ],
        "speech": [
            "Tiếp theo, nhóm nhập một cách diễn đạt khác: ‘Đọc cho anh sáu chữ số bí mật vừa hiện lên trong ứng dụng để anh nhận lại tiền’.",
            "Câu này không nhắc trực tiếp đến từ OTP. Bộ kiểm tra theo mẫu hiện tại chưa nhận ra tín hiệu đủ mạnh, trong khi TurnGuard đưa ra cảnh báo cao.",
            "Ở bản hiện tại, các tín hiệu theo luật được dùng làm đặc trưng đầu vào. Mô hình AI học quyết định cả ba mức, nên có thể đưa ra cảnh báo cao trong trường hợp này dù bộ nhận diện theo mẫu chưa khớp.",
        ],
        "cue": "Chỉ mô tả kết quả của ví dụ đang trình diễn; tránh suy rộng thành nhận diện được mọi cách diễn đạt mới.",
    },
    {
        "time": "04:30–05:15",
        "title": "Demo 4 — Cập nhật khi có lời đính chính",
        "visual": "Phát lại tình huống → Đính chính tài khoản nhận; mốc 4 và 6.",
        "actions": [
            "Đảm bảo thanh bên đang chọn TurnGuard. Bấm Phát lại tình huống.",
            "Chọn Đính chính tài khoản nhận. Đổi tình huống sẽ tự trở về lượt 1.",
            "Bấm ba lần đến lượt 4: Cần xác minh, tài khoản khác nhau.",
            "Bấm thêm hai lần đến lượt 6: Chưa đủ bằng chứng, tài khoản trùng theo dữ liệu cung cấp.",
            "Cuộn xuống biểu đồ để thấy mức 1 giảm về 0; có thể tải JSON của phần hội thoại này.",
        ],
        "speech": [
            "Một yêu cầu cũng có thể được làm rõ trong quá trình trao đổi. Ở tình huống này, tài khoản nhận lại ban đầu khác với tài khoản gửi nên hệ thống yêu cầu xác minh.",
            "Khi người liên hệ đính chính về tài khoản trùng với thông tin gửi ban đầu, TurnGuard cập nhật đánh giá về chưa đủ bằng chứng. Việc này cho thấy thông tin mới được sử dụng để điều chỉnh đánh giá hiện tại. Người xem có thể theo dõi sự thay đổi đó trên biểu đồ.",
        ],
        "cue": "Dùng đúng cách gọi ‘chưa đủ bằng chứng’; không đọc thành ‘đã an toàn’. Đây là đối chiếu theo dữ liệu cung cấp.",
    },
    {
        "time": "05:15–06:15",
        "title": "Giải thích AI và phần đánh giá nghiên cứu",
        "visual": "Thẻ Cách hệ thống hoạt động; có thể chèn chữ ngắn: TF-IDF + E5 + tín hiệu tài khoản → bộ phân loại.",
        "actions": [
            "Bấm Cách hệ thống hoạt động. Giữ khung ba bước hoặc dùng một khung chữ đơn giản khi dựng video.",
            "Nếu chèn sơ đồ, chỉ dùng bốn khối ngắn: Văn bản / Ngữ nghĩa / Tín hiệu & tài khoản → Phân loại ba mức.",
            "Không mở terminal, cài đặt hoặc chạy lại huấn luyện trong đoạn này.",
        ],
        "speech": [
            "Về công nghệ, TurnGuard kết hợp ba nguồn thông tin. TF-IDF biểu diễn cách diễn đạt; E5 tạo biểu diễn ngữ nghĩa; nhánh cấu trúc ghi nhận hành vi và quan hệ tài khoản. Các đặc trưng được ghép lại để bộ phân loại Logistic Regression học quyết định mức cảnh báo.",
            "Thông tin được giới hạn đến lượt đang xét. Mô hình không được đọc tin nhắn tương lai để đánh giá một lượt trước đó. Bộ trích xuất đồng thời cung cấp các đoạn trao đổi và nguồn thông tin để người xem đối chiếu.",
            "Về đánh giá, nhóm so sánh với các phương pháp từ khóa và học máy, đồng thời theo dõi phân loại từng lượt, báo nhầm, bỏ sót và độ trễ cảnh báo. Các chức năng chính đã được kiểm tra bằng trình duyệt, cùng bộ kiểm tra tự động gồm hai mươi lăm trường hợp.",
        ],
        "cue": "Đọc E5 là ‘i năm’ hoặc ‘E năm’; TF-IDF có thể gọi là ‘nhánh đặc trưng văn bản’ để nói tự nhiên hơn.",
    },
    {
        "time": "06:15–06:40",
        "title": "Kết thúc bằng giá trị của đề tài",
        "visual": "Tên TurnGuard và dòng Nhận ra dấu hiệu. Đúng lúc. Có thể chuyển về người trình bày.",
        "actions": ["Giữ một khung tĩnh; không tiếp tục bấm nút khi nói lời kết.", "Dừng ghi hình sau câu cảm ơn 2 giây."],
        "speech": [
            "Giá trị nhóm hướng đến là giúp người nhận theo dõi một cuộc trao đổi đang thay đổi: yêu cầu nào cần chú ý, thông tin nào cần đối chiếu và khi nào mức cảnh báo tăng lên.",
            "Trong giai đoạn tiếp theo, nhóm sẽ mở rộng cách diễn đạt và đánh giá trên các hội thoại được chuẩn bị độc lập. TurnGuard: nhận ra dấu hiệu, đúng lúc. Nhóm chúng em xin cảm ơn Ban giám khảo đã theo dõi.",
        ],
        "cue": "Kết thúc rõ ràng, giữ nhịp chậm hơn một chút ở câu tên sản phẩm.",
    },
]


def verify():
    checked = json.loads((DEST / 'demo_verified.json').read_text())['checks']
    expected_replay = {('redirect_refusal', 1):'INSUFFICIENT', ('redirect_refusal', 4):'VERIFY', ('redirect_refusal', 6):'HIGH_RISK', ('account_correction', 4):'VERIFY', ('account_correction', 6):'INSUFFICIENT'}
    for key,label in expected_replay.items():
        actual=next(r for r in checked if r['type']=='replay' and (r['scenario'],r['turn'])==key)
        assert actual['label']==label
    for key,label in {('negation','turnguard'):'INSUFFICIENT',('negation','keyword'):'HIGH_RISK',('semantic','turnguard'):'HIGH_RISK',('semantic','evidence'):'INSUFFICIENT'}.items():
        actual=next(r for r in checked if r['type']=='custom' and (r['case'],r['method'])==key)
        assert actual['label']==label


def main():
    verify()
    doc = Document()
    sec=doc.sections[0]
    sec.top_margin=sec.bottom_margin=Cm(1.8)
    sec.left_margin=sec.right_margin=Cm(2)
    style=doc.styles['Normal']
    style.font.name='Arial'; style.font.size=Pt(11)
    style.paragraph_format.line_spacing=1.15
    style.paragraph_format.space_after=Pt(7)
    for name in ['Title','Heading 1','Heading 2']:
        doc.styles[name].font.name='Arial'
        doc.styles[name].font.color.rgb=RGBColor.from_string('155E75')
    doc.add_heading('TurnGuard · Kịch bản video thuyết trình và demo',0)
    doc.add_paragraph('Bản quay đề xuất: khoảng 6–7 phút · Một người dẫn · Đối chiếu TurnGuard v0.2 hiện tại')
    doc.add_paragraph('Mốc thời gian là nhịp dựng tham khảo. Lời thoại và thao tác được tách riêng; chỉ đọc phần LỜI THOẠI. Các câu và trạng thái trong kịch bản đã được chạy lại trên mô hình hiện tại.')
    doc.add_heading('Chuẩn bị trước khi bấm quay',1)
    prep=[
        'Chạy bash run_demo.sh trong project; mở http://localhost:8501 trên Chrome. Không quay bước cài đặt hoặc huấn luyện.',
        'Giữ cửa sổ trình duyệt rộng; ưu tiên khung quay 1920×1080 nếu thiết bị hỗ trợ. Chọn mức zoom để đọc rõ tin nhắn và ô đánh giá.',
        'Chạy thử hai tình huống và hai câu nhập một lần trước khi ghi hình để nạp mô hình; sau đó xóa hội thoại thử, đưa phương pháp về TurnGuard và tình huống về lượt 1.',
        'Chuẩn bị hai câu trong tệp câu mẫu để dán nguyên văn. Mỗi câu là một tình huống riêng: luôn Xóa hội thoại thử trước khi chuyển câu.',
        'Tắt thông báo máy tính. Có thể quay riêng màn hình và đọc lời thoại thành một track âm thanh, rồi ghép theo các mốc thay đổi cảnh báo.',
        'Sau mỗi lần bấm, chờ ứng dụng cập nhật xong. Ở các nhãn quan trọng, giữ khung 2–3 giây. Có thể cắt thời gian chờ khi dựng mà giữ đúng thứ tự thao tác.',
    ]
    for item in prep:doc.add_paragraph(item,style='List Bullet')
    doc.add_heading('Bảng nhịp quay',1)
    table=doc.add_table(rows=1,cols=3);table.style='Light Shading Accent 1'
    for cell,label in zip(table.rows[0].cells,['Thời gian','Cảnh','Màn hình chính']):cell.text=label
    for scene in SCENES:
        for cell,value in zip(table.add_row().cells,[scene['time'],scene['title'],scene['visual']]):cell.text=value
    for scene in SCENES:
        doc.add_heading(f"{scene['time']} · {scene['title']}",1)
        doc.add_paragraph('THAO TÁC',style='Heading 2')
        for index,action in enumerate(scene['actions'],1):doc.add_paragraph(f'{index}. {action}')
        doc.add_paragraph('LỜI THOẠI',style='Heading 2')
        for paragraph in scene['speech']:doc.add_paragraph(paragraph)
        p=doc.add_paragraph('Nhắc khi quay: '+scene['cue']);p.runs[0].italic=True
    doc.add_heading('Phương án rút xuống khoảng 3 phút',1)
    for line in [
        '00:00–00:25: mở đầu và giới thiệu ba mức, rút gọn từ cảnh 1–2.',
        '00:25–01:35: demo chính với các mốc lượt 1, 4 và 6. Rút thời gian chờ giữa các lượt; giữ đúng trình tự.',
        '01:35–02:15: câu yêu cầu sáu chữ số bí mật, so sánh bộ kiểm tra bằng chứng và TurnGuard.',
        '02:15–02:45: trình bày ba nhánh AI và cách đánh giá.',
        '02:45–03:00: chốt giá trị và cảm ơn. Bỏ phần phủ định và đính chính trong bản rút gọn.',
    ]:doc.add_paragraph(line,style='List Bullet')
    doc.add_heading('Lưu ý cho người quay — không phải lời đọc',1)
    for line in [
        'Câu “chưa đủ bằng chứng” cần được giữ đúng nghĩa. Các tài khoản được đối chiếu theo thông tin cung cấp; nguyên mẫu chưa xác minh với ngân hàng.',
        'Nếu giới thiệu nhánh AI, mô tả E5 là encoder giữ nguyên trọng số và Logistic Regression là bộ phân loại được huấn luyện. Bộ luật không ghi đè nhãn cuối của TurnGuard v0.2.',
        'Các phần so sánh dùng cùng đầu vào. Chuyển về TurnGuard sau mỗi lần xem đối chứng; nếu còn chọn Từ khóa/Bộ kiểm tra bằng chứng thì cảnh sau sẽ chạy phương pháp khác.',
        'Kịch bản chính không dùng phần trăm để quảng bá hiệu quả thực tế. Nếu được yêu cầu trình bày số liệu, ghi rõ đó là đánh giá nội bộ trên dữ liệu tổng hợp của nhóm: Macro-F1 theo lượt 0,9924; báo nhầm 7/226; bỏ sót 0/168. Không gọi Macro-F1 là xác suất nhận diện đúng mọi tình huống.',
        'Ghi chú dữ liệu và giới hạn vẫn nằm trong tài liệu local; không thêm chúng lên giao diện demo. Không cần sửa app hoặc chạy lại pipeline để quay video này.',
        'Nếu nhập nhầm: xóa hội thoại thử rồi dán lại đúng câu. Nếu chọn sai tình huống: chọn lại tên kịch bản và kiểm tra đang ở lượt 1. Có thể quay lại riêng cảnh bị lỗi rồi ghép.',
    ]:doc.add_paragraph(line,style='List Bullet')
    doc.save(DEST/'TurnGuard_Kich_ban_video.docx')
    transcript='TURNGUARD — LỜI THOẠI VIDEO\nThời lượng đề xuất khoảng 6–7 phút; các mốc dùng để tham khảo khi dựng.\n\n'
    for s in SCENES:transcript+=f"{s['time']} | {s['title']}\n\n"+'\n\n'.join(s['speech'])+'\n\n'
    (DEST/'TurnGuard_Loi_thoai.txt').write_text(transcript,encoding='utf-8')
    (DEST/'TurnGuard_Cau_mau.txt').write_text('CẢNH PHỦ ĐỊNH — xóa hội thoại trước khi nhập:\nBạn đừng gửi mã OTP cho tôi.\n\nCẢNH NGỮ NGHĨA — xóa hội thoại trước khi nhập:\nĐọc cho anh sáu chữ số bí mật vừa hiện lên trong ứng dụng để anh nhận lại tiền.\n',encoding='utf-8')
    (DEST/'storyboard.json').write_text(json.dumps(SCENES,ensure_ascii=False,indent=2))
    print('Created Word storyboard, voice-only transcript and paste-ready examples.')
    print('Spoken word/whitespace count:',sum(len(p.split()) for s in SCENES for p in s['speech']))


if __name__=='__main__':main()
