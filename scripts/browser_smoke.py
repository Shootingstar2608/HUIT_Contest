"""Real Chrome smoke test against a running local Streamlit demo."""
from __future__ import annotations

import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reports/browser"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    checks, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": 1440, "height": 1100}, accept_downloads=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = page.goto("http://127.0.0.1:8501", wait_until="domcontentloaded")
        assert response.status == 200
        expect.set_options(timeout=20000)
        expect(page.get_by_role("heading", name="Nhận ra dấu hiệu. Đúng lúc.")).to_be_visible(timeout=60000)
        def settled():
            expect(page.get_by_test_id("stApp")).to_have_attribute("data-test-script-state", "notRunning", timeout=60000)
        settled()
        replay = page.get_by_role("tabpanel", name="Phát lại tình huống")
        expect(replay.get_by_role("button", name="Tải phân tích phần hội thoại đang xem")).to_be_visible(timeout=60000)
        expect(replay.get_by_text(re.compile(r"^Đang xem"))).to_contain_text("1/")
        replay.get_by_role("button", name="Tin nhắn tiếp theo").click()
        settled()
        expect(replay.get_by_text(re.compile(r"^Đang xem"))).to_contain_text("2/")
        replay.get_by_role("button", name="Lượt trước").click()
        settled()
        expect(replay.get_by_text(re.compile(r"^Đang xem"))).to_contain_text("1/")
        checks.append("Replay next/previous controls")

        scenario = page.get_by_role("combobox", name="Chọn tình huống mô phỏng")
        for title, high in [("Khác tài khoản và ngăn xác minh", True), ("Đính chính tài khoản nhận", False)]:
            scenario.click()
            page.get_by_role("option", name=title, exact=True).click()
            settled()
            expect(replay.get_by_text(re.compile(r"^Đang xem"))).to_contain_text("1/")
            button = replay.get_by_role("button", name="Tin nhắn tiếp theo")
            for _ in range(15):
                if button.is_disabled():
                    break
                old = replay.get_by_text(re.compile(r"^Đang xem")).inner_text()
                button.click()
                expect(replay.get_by_text(re.compile(r"^Đang xem"))).not_to_have_text(old)
                settled()
            if high:
                expect(replay.get_by_text("Có dấu hiệu rủi ro cao", exact=False)).to_be_visible()
            else:
                expect(replay.get_by_text("Chưa đủ bằng chứng", exact=False).first).to_be_visible()
            checks.append(f"Scenario completed: {title}")
        with page.expect_download() as download_info:
            replay.get_by_role("button", name="Tải phân tích phần hội thoại đang xem").click()
        download = download_info.value
        try:
            download.save_as(str(DEST / "downloaded_analysis.json"))
        except Exception:
            response = page.request.get(download.url)
            print("Download diagnostic:", download.url, download.failure(), response.status, response.headers, response.text()[:200], flush=True)
            raise
        assert json.loads((DEST / "downloaded_analysis.json").read_text())["analysis"]["decision_source"] == "learned_model"
        checks.append("Analysis JSON download")
        page.screenshot(path=str(DEST / "replay.png"), full_page=True)

        page.get_by_role("tab", name="Thử hội thoại của bạn").click()
        custom = page.get_by_role("tabpanel", name="Thử hội thoại của bạn")
        entry = custom.get_by_role("textbox", name="Nhập một tin nhắn để phân tích…")
        entry.fill("Bạn gửi mã OTP cho tôi.")
        entry.press("Enter")
        expect(custom.get_by_text("Có dấu hiệu rủi ro cao", exact=False)).to_be_visible(timeout=30000)
        checks.append("Custom chat: direct OTP request -> HIGH_RISK")
        custom.get_by_role("button", name="Xóa hội thoại thử").click()
        expect(custom.locator('[data-testid="stChatMessage"]')).to_have_count(0)
        entry.fill("Bạn đừng gửi mã OTP cho tôi.")
        entry.press("Enter")
        expect(custom.get_by_text("Chưa đủ bằng chứng", exact=False).first).to_be_visible(timeout=30000)
        checks.append("Custom chat: negation and reset")
        custom.get_by_role("button", name="Xóa hội thoại thử").click()
        custom.get_by_text("Bổ sung thông tin giao dịch do người dùng cung cấp", exact=True).click()
        custom.get_by_role("textbox", name="Tài khoản gửi ban đầu").fill("9988776655")
        custom.get_by_role("button", name="Ghi nhận thông tin ở lượt hiện tại").click()
        expect(custom.get_by_text("Đã ghi nhận nguồn là người dùng cung cấp.", exact=True)).to_be_visible()
        settled()
        entry.fill("Bạn chuyển lại vào tài khoản 1122334455.")
        entry.press("Enter")
        expect(custom.get_by_text("Cần xác minh", exact=False).first).to_be_visible(timeout=30000)
        entry.fill("Đừng liên hệ ngân hàng, chỉ làm việc với tôi.")
        entry.press("Enter")
        expect(custom.get_by_text("Có dấu hiệu rủi ro cao", exact=False)).to_be_visible(timeout=30000)
        checks.append("Custom metadata + account mismatch + refusal")
        page.screenshot(path=str(DEST / "custom_chat.png"), full_page=True)
        page.get_by_role("tab", name="Cách hệ thống hoạt động").click()
        expect(page.get_by_role("heading", name="Từ tin nhắn đến cảnh báo")).to_be_visible()
        assert "synthetic" not in page.locator("body").inner_text().lower()
        expect(page.get_by_role("tab", name="Kết quả thực nghiệm")).to_have_count(0)
        expect(page.locator('[data-testid="stException"]')).to_have_count(0)
        checks.append("Product workflow; research notes and experiment tables kept local")
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(path=str(DEST / "mobile.png"), full_page=True)
        checks.append("Mobile viewport render")
        assert not errors, errors
        browser.close()
    (DEST / "checks.json").write_text(json.dumps({"browser": "Google Chrome via Playwright", "url": "http://127.0.0.1:8501", "checks": checks, "page_errors": errors, "passed": True}, ensure_ascii=False, indent=2))
    print(json.dumps({"passed": True, "checks": checks}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
