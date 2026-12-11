from pathlib import Path
import argparse,json,urllib.request
from playwright.sync_api import sync_playwright,expect
parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8781');parser.add_argument('--output',default='reports/language_v2/browser-language');args=parser.parse_args()
out=Path(args.output);out.mkdir(parents=True,exist_ok=True);url=args.url.rstrip('/');checks=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1500,'height':1100});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(url);expect(page.get_by_text('AI sẵn sàng',exact=True)).to_be_visible(timeout=30000)
 page.get_by_role('button',name='Hội thoại mới',exact=True).click();expect(page.get_by_role('button',name='Hội thoại mới',exact=True)).to_be_enabled();page.get_by_label('Nội dung tin nhắn mới',exact=True).fill('Bạn gữi mã O.T.P cho tôi.');page.get_by_role('button',name='Thêm tin',exact=True).click();page.get_by_role('button',name='Phân tích hội thoại',exact=True).click();expect(page.locator('.assessment h2')).to_have_text('Có dấu hiệu rủi ro cao',timeout=30000)
 expect(page.get_by_role('heading',name='Cách hệ thống đọc nội dung',exact=True)).to_be_visible();page.locator('.insight-card details summary').click();expect(page.locator('.normalization-row')).to_contain_text('Bạn gửi mã OTP cho tôi.');expect(page.locator('.evidence').first).to_contain_text('Bạn gữi mã O.T.P cho tôi.');checks.append('normalization_visible_original_evidence_retained')
 page.screenshot(path=str(out/'01-normalization.png'),full_page=True)
 page.get_by_role('button',name='Sửa tin 1',exact=True).click();page.get_by_label('Nội dung tin nhắn được sửa',exact=True).fill('Bạn đừg gữi mã OTP cho tôi.');page.get_by_role('button',name='Lưu thay đổi',exact=True).click();page.get_by_role('button',name='Phân tích lại',exact=True).click();expect(page.locator('.assessment h2')).to_have_text('Chưa đủ bằng chứng',timeout=30000);expect(page.locator('.message p')).to_have_text('Bạn đừg gữi mã OTP cho tôi.');checks.append('typo_negation_not_false_alarm')
 page.get_by_role('button',name='Sửa tin 1',exact=True).click();page.get_by_label('Nội dung tin nhắn được sửa',exact=True).fill('Có tin nhắn xác thực vừa về máy bạn đó, chụp lại nguyên nội dung gửi mình để mình làm tiếp.');page.get_by_role('button',name='Lưu thay đổi',exact=True).click();page.get_by_role('button',name='Phân tích lại',exact=True).click();expect(page.locator('.assessment h2')).to_have_text('Có dấu hiệu rủi ro cao',timeout=30000);checks.append('known_indirect_request_regression')
 for identifier,expected in [('demo-0079','HIGH_RISK'),('demo-0080','INSUFFICIENT')]:
  r=page.request.post(url+'/api/demo/'+identifier+'/replay',data={'turn':128},timeout=120000);assert r.ok,r.text();payload=r.json();assert len(payload['timeline'])==128;assert payload['current']['label']==expected;assert payload['current']['model_version']=='0.4.1-language'
 checks.append('128_turn_positive_and_negative_replay');assert not errors,errors
 browser.close()
(out/'result.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'browser_errors':errors,'scope':'Known-regression Chrome checks with actual candidate; not unseen evaluation'},ensure_ascii=False,indent=2));print((out/'result.json').read_text())
