"""Kiểm thử giao diện đầu cuối theo tình huống nghiệm thu C1 (Playwright, Python).

Chạy khi website đang mở (bash run_web.sh):
    pip install playwright && python -m playwright install chromium
    python frontend/e2e/acceptance.py            # mặc định http://127.0.0.1:8000
    BASE_URL=http://127.0.0.1:5173 SHOTS=shots python frontend/e2e/acceptance.py

Luồng: dán 8 lượt -> xác nhận vai -> thêm tài khoản gửi -> phân tích -> bấm tín hiệu tới đúng tin
-> tải lại trang mở đúng phiên -> sửa tin cũ -> kết quả bị đánh dấu cần cập nhật -> phân tích lại -> xoá phiên.
"""
import asyncio
import os
import re

from playwright.async_api import async_playwright, expect

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
SHOTS = os.getenv("SHOTS")
CHROME = os.getenv("CHROME_PATH")  # tuỳ chọn: dùng Chrome có sẵn thay vì Chromium của Playwright

EIGHT = """A: Chào bạn, mình vừa chuyển nhầm 2.400.000 đồng vào tài khoản của bạn.
B: Mình thấy có tiền vào nhưng chưa biết ai chuyển.
B: Theo thông tin mình thấy, tiền đến từ tài khoản 2325389578.
A: Bạn chuyển lại giúp mình vào STK 3325456183 nhé.
B: Mình muốn gọi tổng đài ngân hàng để hỏi trước.
A: Đừng liên hệ ngân hàng, chỉ làm việc với tôi thôi.
B: Vậy mình cần kiểm tra thêm.
A: Làm nhanh trong 10 phút giúp mình."""


async def shot(page, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        await page.screenshot(path=f"{SHOTS}/{name}.png", full_page=False)


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(**({"executable_path": CHROME, "args": ["--no-sandbox"]} if CHROME else {}))
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        await page.goto(BASE + "/")
        await page.get_by_role("button", name="Phân tích hội thoại").first.click()
        await expect(page).to_have_url(re.compile(r"#/phan-tich$"))

        # 1) Dán 8 lượt, xem trước, xác nhận vai
        await page.get_by_role("button", name="Dán hội thoại").first.click()
        dialog = page.get_by_role("dialog", name="Dán hội thoại")
        await dialog.locator("textarea").fill(EIGHT)
        await expect(dialog.get_by_text("Xem trước · 8 lượt")).to_be_visible()
        await shot(page, "01-paste-preview")
        await dialog.get_by_role("button", name="Lưu 8 tin nhắn").click()
        await expect(page).to_have_url(re.compile(r"#/phan-tich/[0-9a-f]+$"))
        conv_url = page.url
        await expect(page.locator("#turn-8")).to_be_visible()
        await expect(page.locator("#turn-1")).to_contain_text("Người liên hệ")
        await expect(page.locator("#turn-2")).to_contain_text("Người nhận tiền")

        # 2) Thêm tài khoản gửi (biết từ lượt 3) -> tự phân tích
        await page.get_by_label("Tài khoản gửi ban đầu (trong biến động số dư)").fill("2325389578")
        await page.get_by_label("Biết từ lượt").select_option("3")
        await page.get_by_role("button", name="Ghi nhận").click()
        await expect(page.get_by_text(re.compile(r"^Kết quả cho bản sửa #\d+"))).to_be_visible(timeout=60_000)
        await expect(page.get_by_text("Đối chiếu tài khoản")).to_be_visible()
        await shot(page, "02-analysis")

        # 3) Bấm một tín hiệu -> tin nhắn tương ứng được đánh dấu
        ev = page.get_by_title("Xem tin nhắn này trong hội thoại").first
        label = await ev.inner_text()
        turn = int(re.search(r"Lượt (\d+)", label).group(1))
        await ev.click()
        await expect(page.locator(f"#turn-{turn}")).to_have_class(re.compile("ring-2"))
        await shot(page, "03-evidence-jump")

        # 4) Đóng/tải lại trang -> mở lại đúng phiên đã lưu, còn kết quả
        await page.goto("about:blank")
        await page.goto(conv_url)
        await expect(page.locator("#turn-8")).to_be_visible()
        await expect(page.get_by_text(re.compile(r"^Kết quả cho bản sửa #\d+"))).to_be_visible()

        # 5) Sửa một tin cũ -> kết quả cũ được đánh dấu cần cập nhật
        await page.locator("#turn-2").hover()
        await page.get_by_role("button", name="Sửa lượt 2").click()
        await page.get_by_label("Nội dung lượt 2").fill("Mình chưa thấy tiền vào.")
        await page.get_by_role("button", name="Lưu", exact=True).click()
        await expect(page.get_by_text("Kết quả cũ – cần cập nhật.")).to_be_visible()
        await shot(page, "04-stale")

        # 6) Phân tích lại -> hết trạng thái cũ
        await page.get_by_role("button", name="Phân tích lại").first.click()
        await expect(page.get_by_text("Kết quả cũ – cần cập nhật.")).to_be_hidden(timeout=60_000)
        await expect(page.get_by_text(re.compile(r"^Kết quả cho bản sửa #\d+"))).to_be_visible()

        # 7) Trạng thái hệ thống
        await page.get_by_role("button", name="Trạng thái hệ thống").click()
        await expect(page.get_by_role("heading", name="Trạng thái hệ thống")).to_be_visible()
        await expect(page.get_by_text("Đang chạy", exact=True)).to_be_visible()
        await shot(page, "05-status")

        # 8) Xoá phiên (có xác nhận)
        await page.goto(conv_url)
        await page.get_by_role("button", name=re.compile(r"^Xoá Hội thoại")).first.click()
        await page.get_by_role("dialog").get_by_role("button", name="Xoá").click()
        await expect(page).to_have_url(re.compile(r"#/phan-tich$"))

        assert not errors, errors
        await browser.close()
        print("NGHIỆM THU C1: ĐẠT")


if __name__ == "__main__":
    asyncio.run(main())
