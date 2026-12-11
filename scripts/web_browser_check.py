"""Real Chrome end-to-end smoke; uses only newly created synthetic sessions."""
import argparse,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect


def run(url,output,chrome,record_video=False):
    out=Path(output);out.mkdir(parents=True,exist_ok=True);checks=[]; session_title='Kiểm tra chuyển nhầm tiền '+time.strftime('%H%M%S')
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=chrome,headless=True,args=['--no-sandbox'])
        context=browser.new_context(viewport={'width':1440,'height':1050},reduced_motion='reduce',**({'record_video_dir':str(out/'video'),'record_video_size':{'width':1440,'height':1050}} if record_video else {}))
        page=context.new_page();page.set_default_timeout(15000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        expect(page.get_by_text('AI sẵn sàng',exact=True)).to_be_visible(timeout=30000)
        model_version=page.request.get(url.rstrip('/')+'/api/model/status').json()['model']['model_version']
        page.screenshot(path=str(out/'01-welcome.png'),full_page=True)
        if page.get_by_role('button',name='Bắt đầu hội thoại',exact=True).count():page.get_by_role('button',name='Bắt đầu hội thoại',exact=True).click()
        else:page.get_by_role('button',name='Hội thoại mới',exact=True).click()
        expect(page.get_by_role('heading',name='Hội thoại mới',exact=True)).to_be_visible()
        page.get_by_role('button',name='Đổi tên hội thoại').click();page.get_by_label('Tên mới',exact=True).fill('Phiên kiểm thử Chrome');page.get_by_role('button',name='Lưu tên').click()
        expect(page.get_by_role('heading',name='Phiên kiểm thử Chrome')).to_be_visible();checks.append('create_and_rename')
        page.get_by_role('button',name='Nhập',exact=True).click()
        transcript='Đối phương: Chào bạn, tôi chuyển nhầm tiền.\nTôi: Để tôi kiểm tra biên nhận.\nĐối phương: Bạn chuyển lại vào tài khoản 2222333344.\nTôi: Tôi sẽ gọi ngân hàng trước.\nĐối phương: Bạn cứ liên hệ ngân hàng, tôi đồng ý.\nTôi: Tài khoản gửi tôi thấy là 1111222233.\nĐối phương: Đừng gọi ngân hàng, cứ chuyển ngay cho tôi.\nĐối phương: Bạn gửi mã OTP cho tôi.'
        page.get_by_role('textbox',name='Nội dung hội thoại',exact=True).fill(transcript)
        page.get_by_role('button',name='Xem trước',exact=True).click()
        page.get_by_label('Tên hội thoại',exact=True).fill(session_title)
        page.get_by_label('Vai của tin 2').select_option('user')
        page.get_by_role('button',name='Lưu hội thoại',exact=True).click()
        expect(page.get_by_role('heading',name=session_title,exact=True)).to_be_visible();checks.append('paste_preview_roles')
        page.get_by_role('button',name='Bổ sung thông tin tài khoản',exact=True).click()
        page.get_by_label('Tài khoản gửi',exact=True).fill('1111222233');page.get_by_role('dialog').get_by_role('combobox').select_option('3');page.get_by_role('button',name='Lưu thông tin',exact=True).click()
        page.get_by_role('button',name='Phân tích hội thoại',exact=True).click()
        expect(page.get_by_role('heading',name='Có dấu hiệu rủi ro cao',exact=True)).to_be_visible(timeout=30000)
        expect(page.get_by_text(model_version,exact=False).first).to_be_visible();checks.append('real_model_analysis_and_facts')
        page.get_by_role('button',name='Lượt 8: Có dấu hiệu rủi ro cao',exact=True).click()
        expect(page.locator('#message-8')).to_have_class('message other highlighted');expect(page.locator('#message-8')).to_be_in_viewport(ratio=.5);checks.append('evidence_anchor')
        page.screenshot(path=str(out/'02-analysis-desktop.png'),full_page=True)
        with page.expect_download() as info:page.get_by_role('button',name='Xuất JSON',exact=True).click()
        download=info.value;download.save_as(str(out/'export.json'));export=json.loads((out/'export.json').read_text())
        assert len(export['conversation']['messages'])==8 and export['conversation']['transaction_events'][0]['available_at_turn']==3
        assert export['analyses'][0]['result']['current']['model_version']==model_version;checks.append('export_actual_revision')
        page.reload();expect(page.get_by_role('heading',name='Có dấu hiệu rủi ro cao',exact=True)).to_be_visible();checks.append('reload_persists_results')
        page.get_by_role('button',name='Sửa tin 8',exact=True).click();page.get_by_label('Nội dung tin nhắn được sửa',exact=True).fill('Bạn đừng gửi mã OTP cho tôi.');page.get_by_role('button',name='Lưu thay đổi',exact=True).click()
        expect(page.get_by_text('Nội dung đã thay đổi. Phân tích lại để cập nhật đánh giá.',exact=True)).to_be_visible();checks.append('edit_marks_old_result')
        page.get_by_role('button',name='Phân tích lại',exact=True).click();expect(page.get_by_role('button',name='Phân tích hội thoại',exact=True)).to_be_enabled(timeout=30000)
        page.get_by_role('button',name='Hội thoại mới',exact=True).click()
        page.get_by_role('button',name='Đổi tên hội thoại').click();page.get_by_label('Tên mới',exact=True).fill('Phiên phủ định');page.get_by_role('button',name='Lưu tên').click()
        page.get_by_label('Nội dung tin nhắn mới',exact=True).fill('Bạn đừng gửi mã OTP cho tôi.');page.get_by_role('button',name='Thêm tin',exact=True).click()
        page.get_by_role('button',name='Phân tích hội thoại',exact=True).click()
        expect(page.locator('.assessment h2')).to_have_text('Chưa đủ bằng chứng',timeout=30000);checks.append('negation_real_model')
        page.get_by_label('Nội dung tin nhắn mới',exact=True).fill('Bản nháp cần giữ lại')
        page.route('**/api/conversations/*/messages',lambda route:route.abort())
        page.get_by_role('button',name='Thêm tin',exact=True).click();expect(page.get_by_role('alert')).to_be_visible();expect(page.get_by_label('Nội dung tin nhắn mới',exact=True)).to_have_value('Bản nháp cần giữ lại')
        page.unroute('**/api/conversations/*/messages');checks.append('failure_keeps_draft')
        page.reload();expect(page.get_by_label('Nội dung tin nhắn mới',exact=True)).to_have_value('Bản nháp cần giữ lại');checks.append('draft_survives_reload')
        page.get_by_role('button',name=session_title,exact=False).click();expect(page.get_by_role('heading',name=session_title,exact=True)).to_be_visible();expect(page.locator('.message')).to_have_count(8);checks.append('switch_sessions_without_mixing')
        page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'03-mobile.png'),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow on mobile'
        page.get_by_role('button',name='Mở lịch sử hội thoại').click();expect(page.get_by_role('navigation',name='Lịch sử hội thoại')).to_be_visible();page.get_by_role('button',name='Đóng lịch sử',exact=True).click();checks.append('mobile_layout_and_history')
        page.set_viewport_size({'width':1440,'height':1050});page.get_by_role('button',name='Xóa hội thoại',exact=True).click();page.get_by_role('dialog').get_by_role('button',name='Xóa hội thoại',exact=True).click();expect(page.get_by_role('heading',name='Mỗi cuộc hội thoại đều có một diễn tiến.',exact=False)).to_be_visible();checks.append('delete_with_confirmation')
        page.get_by_role('button',name='Nhập hội thoại có sẵn',exact=True).click();page.locator('input[type=file]').set_input_files(str(out/'export.json'));page.get_by_role('button',name='Xem trước',exact=True).click();page.get_by_role('button',name='Lưu hội thoại',exact=True).click();expect(page.locator('.message')).to_have_count(8);checks.append('reimport_export_file')
        assert not errors,errors
        video=page.video;context.close()
        if video:video.save_as(str(out/'turnguard-web-demo.webm'))
        browser.close()
    result={'passed':len(checks),'checks':checks,'browser_errors':errors,'url':url,'scope':'Automated Chrome desktop/mobile E2E with real local B model; not a human usability study or second-machine validation'}
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8765');parser.add_argument('--output',default='reports/web/browser');parser.add_argument('--chrome',default='/opt/google/chrome/chrome');parser.add_argument('--record-video',action='store_true');a=parser.parse_args();run(a.url,a.output,a.chrome,a.record_video)
