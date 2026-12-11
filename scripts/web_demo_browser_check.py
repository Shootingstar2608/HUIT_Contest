import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8780');parser.add_argument('--output',default='reports/web/demo');args=parser.parse_args()
url=args.url.rstrip('/')
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1600,'height':1100},reduced_motion='reduce');errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url+'/#demo');expect(page.get_by_text('AI sẵn sàng',exact=True)).to_be_visible(timeout=60000)
    expect(page.get_by_role('heading',name='Diễn tiến làm nên khác biệt.')).to_be_visible();expect(page.locator('.demo-title h2')).to_be_visible()
    assert page.locator('.replay-bubble').count()==0
    page.get_by_role('button',name='Tiếp →',exact=True).click();expect(page.locator('.replay-bubble')).to_have_count(1);expect(page.locator('.score-bars')).to_be_visible(timeout=30000)
    assert page.locator('.demo-timeline button').count()==1;checks.append('deep_link_prefix_live_inference')
    page.get_by_label('Lượt demo',exact=True).fill('6');expect(page.locator('.replay-bubble')).to_have_count(6);expect(page.locator('.demo-timeline button')).to_have_count(6,timeout=30000)
    page.get_by_label('Lượt demo',exact=True).fill('2');expect(page.locator('.replay-bubble')).to_have_count(2);expect(page.locator('.demo-timeline button')).to_have_count(2,timeout=30000);checks.append('seek_recomputes_without_future')
    page.get_by_role('button',name='▶ Tự phát',exact=True).click();expect(page.locator('.replay-bubble')).to_have_count(3,timeout=15000);page.get_by_role('button',name='Ⅱ Tạm dừng',exact=True).click();checks.append('autoplay_pause')
    with page.expect_download() as d:page.get_by_role('link',name='JSON ↓',exact=True).click()
    d.value.save_as(str(out/'demo.json'));data=json.loads((out/'demo.json').read_text());assert len(data['messages'])>0;checks.append('download_importable_json')
    with page.expect_download() as d:page.get_by_role('link',name='Tải toàn bộ JSON (.zip) ↓',exact=True).click()
    d.value.save_as(str(out/'demos.zip'));checks.append('download_archive')
    page.screenshot(path=str(out/'01-demo-desktop.png'),full_page=True)
    page.get_by_role('button',name='Phân tích phần đã phát',exact=True).click();expect(page.locator('.page-heading h1')).to_be_visible();assert page.locator('.message').count()==3;checks.append('copy_visible_prefix_to_workspace')
    page.get_by_role('button',name='Giới thiệu hệ thống',exact=True).click();expect(page.locator('.slide-canvas')).to_be_visible();page.screenshot(path=str(out/'02-presentation.png'),full_page=True)
    page.locator('body').click(position={'x':1500,'y':1000});page.keyboard.press('ArrowRight');expect(page.locator('.slide-canvas')).to_have_attribute('aria-label','Slide 2');checks.append('slides_keyboard_navigation')
    page.get_by_role('button',name='Hiện ghi chú',exact=True).click();expect(page.locator('.speaker-notes')).to_be_visible()
    page.get_by_role('navigation',name='Các trang giới thiệu').get_by_role('button').nth(3).click();expect(page.locator('.slide-flow')).to_contain_text('GRU');checks.append('slide_thumbnails_notes_pipeline')
    page.get_by_role('button',name='⛶ Trình chiếu',exact=True).click();expect(page.locator('.presentation')).to_have_class('presentation presentation-focus');page.screenshot(path=str(out/'03-fullscreen.png'),full_page=True)
    page.get_by_role('button',name='Thoát',exact=True).click();expect(page.locator('.presentation')).to_have_class('presentation ');checks.append('fullscreen_exit')
    page.emulate_media(media='print');assert page.locator('.print-slides>article').count()==10;page.pdf(path=str(out/'TurnGuard_Gioi_thieu.pdf'),prefer_css_page_size=True,print_background=True);page.emulate_media(media='screen');checks.append('all_slides_pdf')
    page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(out/'04-slides-mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');checks.append('presentation_mobile')
    page.goto(url+'/#demo');expect(page.locator('.demo-title')).to_be_visible();page.screenshot(path=str(out/'05-demo-mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');checks.append('demo_mobile')
    page.get_by_label('Tìm kịch bản',exact=True).fill('direct_otp');expect(page.get_by_role('navigation',name='Danh sách kịch bản demo').get_by_role('button')).to_have_count(2);page.get_by_role('navigation',name='Danh sách kịch bản demo').get_by_role('button').first.click();page.get_by_role('button',name='Tiếp →',exact=True).click();expect(page.locator('.risk-text')).to_have_text('Có dấu hiệu rủi ro cao',timeout=30000);checks.append('search_direct_otp_real_model')
    assert not errors,errors
    (out/'result.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'browser_errors':errors},ensure_ascii=False,indent=2));print((out/'result.json').read_text());browser.close()
