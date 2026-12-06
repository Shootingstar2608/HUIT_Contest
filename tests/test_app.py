"""Exercise the actual Streamlit app, including replay and editable chat."""
from streamlit.testing.v1 import AppTest

from turnguard.schema import ROOT


def button(app, label):
    return next(b for b in app.button if b.label == label)


def test_app_replay_controls_and_ledger_render():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    assert not app.exception
    assert app.session_state["demo_turn"] == 1
    button(app, "Tin nhắn tiếp theo").click().run()
    assert not app.exception
    assert app.session_state["demo_turn"] == 2
    assert not button(app, "Lượt trước").disabled
    button(app, "Lượt trước").click().run()
    assert app.session_state["demo_turn"] == 1
    assert button(app, "Lượt trước").disabled
    app.selectbox(key="scenario").set_value("account_correction").run()
    assert not app.exception
    assert app.session_state["demo_turn"] == 1
    assert len(app.dataframe) >= 1


def test_custom_message_and_reset():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    app.chat_input(key="custom_entry").set_value("Bạn gửi mã OTP cho tôi.").run()
    assert not app.exception
    assert len(app.session_state["custom_history"]) == 1
    assert any("Có dấu hiệu rủi ro cao" in e.value for e in app.error)
    button(app, "Xóa hội thoại thử").click().run()
    assert not app.exception
    assert app.session_state["custom_history"] == []


def test_transaction_form_before_first_chat_message():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=40).run()
    app.text_input[0].set_value("9988776655")
    button(app, "Ghi nhận thông tin ở lượt hiện tại").click().run()
    assert app.session_state["custom_events"][0]["sender_account"] == "9988776655"
    app.chat_input(key="custom_entry").set_value("Bạn chuyển lại vào tài khoản 1122334455.").run()
    assert not app.exception
    assert any("Khác theo dữ liệu cung cấp" in m.value for m in app.markdown)
