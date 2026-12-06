"""Local Streamlit demonstration. Run: streamlit run app.py."""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from turnguard.models import MODEL_NAMES, load_bundle, predict
from turnguard.schema import ROOT, LABEL_NAMES, prefix, read_jsonl

st.set_page_config(page_title="TurnGuard · Theo dõi bằng chứng hội thoại", page_icon="🛡️", layout="wide")
st.markdown("""<style>
  .stApp { background: radial-gradient(ellipse at 80% 0%, #153347 0%, #0b1220 55%); }
  h1 { letter-spacing: -.045em; font-weight: 780 !important; }
  h2, h3 { letter-spacing: -.025em; }
  [data-testid="stMetric"] { background: #142237; border: 1px solid #294057; border-radius: 14px; padding: 1rem; }
  .tg-kicker { color: #5eead4; font-size: .95rem; font-weight: 600; letter-spacing: .12em; }
  .tg-sub { color: #b9cadb; font-size: 1.12rem; max-width: 850px; line-height: 1.65; }
  .stCaption p { font-size: .88rem; }
</style>""", unsafe_allow_html=True)


@st.cache_resource
def cached_bundle():
    return load_bundle()


@st.cache_data
def cached_data():
    path = ROOT / "data/synthetic/conversations.jsonl"
    return read_jsonl(path) if path.exists() else []


bundle = cached_bundle()
conversations = cached_data()
with st.sidebar:
    st.markdown("### 🛡️ TurnGuard")
    st.caption("HUIT Data Science Challenge 2026")
    method = st.selectbox("Phương pháp phân tích", ["turnguard", "history", "latest", "hybrid", "legacy_gate", "keyword", "evidence"], format_func=lambda m: MODEL_NAMES.get(m, "Bộ kiểm tra bằng chứng"))
    st.divider()
    st.markdown("**Phân tích hội thoại theo từng lượt**")
    st.write("Theo dõi yêu cầu, đối chiếu tài khoản và cập nhật mức cảnh báo khi có thông tin mới.")
    st.caption("Không xác thực danh tính, số dư hay trạng thái giao dịch với ngân hàng.")
    if not bundle:
        st.info("Chưa có mô hình AI. Đang dùng bộ kiểm tra bằng chứng. Chạy python -m turnguard.experiment để huấn luyện.")

st.markdown('<div class="tg-kicker">CONVERSATION INTELLIGENCE · LOCAL RESEARCH DEMO</div>', unsafe_allow_html=True)
st.title("Nhận ra dấu hiệu. Đúng lúc.")
st.markdown('<p class="tg-sub">Theo dõi cách một cuộc hội thoại chuyển nhầm tiền diễn tiến. Mỗi đánh giá gắn với thông tin đã xuất hiện, nguồn cung cấp và những điều còn cần xác minh.</p>', unsafe_allow_html=True)
demo_tab, custom_tab, workflow_tab = st.tabs(["Phát lại tình huống", "Thử hội thoại của bạn", "Cách hệ thống hoạt động"])


def show_result(result: dict):
    level = result["label"]
    message = LABEL_NAMES[level]
    if level == "HIGH_RISK":
        st.error(f"**{message}**")
    elif level == "VERIFY":
        st.warning(f"**{message}**")
    else:
        st.info(f"**{message}** · Không đồng nghĩa an toàn.")
    if result["decision_source"] == "learned_model":
        st.caption("Quyết định từ mô hình AI. Bộ luật cung cấp đặc trưng và tín hiệu đối chiếu, không ép hoặc chặn mức rủi ro cao.")
    if level == result["evidence_label"]:
        st.write(result["reason"])
    else:
        st.write("Mô hình AI và bộ kiểm tra tín hiệu hiện có đánh giá khác nhau. Cần xem bằng chứng và xác minh thêm.")
    mapping = {"UNKNOWN": "Chưa đủ thông tin", "SAME": "Trùng theo dữ liệu cung cấp", "DIFFERENT": "Khác theo dữ liệu cung cấp"}
    st.markdown("**Đối chiếu tài khoản**")
    st.write(mapping[result["account_comparison"]])
    st.caption("So sánh dữ liệu được cung cấp; không xác minh ngân hàng. Số bị che không được suy đoán.")
    st.markdown("**Tín hiệu được bộ trích xuất tìm thấy**")
    if result["evidence"]:
        for e in result["evidence"]:
            st.markdown(f"**Lượt {e['turn_id']} · {e['name']}**")
            st.text(e["quote"])
    else:
        st.write("Chưa có đoạn bằng chứng đủ mạnh trong bộ tín hiệu hiện tại.")
    if result["missing_information"]:
        st.markdown("**Cần làm rõ**")
        for item in result["missing_information"]:
            st.write(f"• {item}")
    with st.expander("Thông tin đã ghi nhận và nguồn"):
        if result["ledger"]:
            ledger = pd.DataFrame(result["ledger"]).rename(columns={"field": "Thông tin", "value": "Giá trị", "source": "Nguồn", "turn": "Lượt", "status": "Trạng thái"})
            st.dataframe(ledger, hide_index=True, width="stretch")
        else:
            st.write("Chưa có thông tin tài khoản để lưu.")
    with st.expander("Chi tiết mô hình"):
        if result["probabilities"]:
            st.dataframe(pd.DataFrame([{"Nhãn": LABEL_NAMES[k], "Điểm mô hình": round(v, 4)} for k, v in result["probabilities"].items()]), hide_index=True, width="stretch")
            st.caption("Điểm phân loại chưa được hiệu chỉnh thành xác suất lừa đảo ngoài thực tế.")
        for signal in result["signals"]:
            st.write(f"Lượt {signal['turn_id']}: {signal['name']}")
        st.caption(result["explanation_scope"])


def move_demo(delta=None):
    if delta is None:
        st.session_state.demo_turn = 1
    else:
        st.session_state.demo_turn += delta


with demo_tab:
    if not conversations:
        st.warning("Chưa có dữ liệu. Chạy python -m turnguard.synthetic.")
    else:
        test_rows = [c for c in conversations if c["split"] == "test" and not c["scenario"].startswith("short_")]
        choices = {}
        for c in test_rows:
            choices.setdefault(c["scenario"], c)
        scenario = st.selectbox("Chọn tình huống mô phỏng", list(choices), format_func=lambda s: choices[s]["title"], key="scenario")
        c = choices[scenario]
        if st.session_state.get("selected_conversation") != c["conversation_id"]:
            st.session_state.selected_conversation = c["conversation_id"]
            st.session_state.demo_turn = 1
        controls = st.columns([1, 1, 1, 3])
        with controls[0]:
            st.button("Bắt đầu lại", on_click=move_demo, width="stretch")
        with controls[1]:
            st.button("Lượt trước", on_click=move_demo, args=(-1,), disabled=st.session_state.demo_turn <= 1, width="stretch")
        with controls[2]:
            st.button("Tin nhắn tiếp theo", on_click=move_demo, args=(1,), disabled=st.session_state.demo_turn >= len(c["messages"]), width="stretch")
        turn = st.session_state.demo_turn
        with controls[3]:
            st.write(f"Đang xem **{turn}/{len(c['messages'])}** tin nhắn")
        st.progress(turn / len(c["messages"]))
        left, right = st.columns([1.25, 1], gap="large")
        sample = prefix(c, turn)
        result = predict(sample, bundle, method)
        with left:
            st.subheader("Hội thoại đang diễn ra")
            for m in sample["history"]:
                with st.chat_message("user" if m["speaker"] == "user" else "assistant", avatar="👤" if m["speaker"] == "user" else "💬"):
                    st.caption(f"Lượt {m['turn_id']} · {'Người nhận tiền' if m['speaker'] == 'user' else 'Người liên hệ'}")
                    st.write(m["text"])
        with right:
            st.subheader("Đánh giá ở thời điểm này")
            show_result(result)
        trace = []
        first_alert = None
        for t in range(1, turn + 1):
            r = predict(prefix(c, t), bundle, method)
            ordinal = {"INSUFFICIENT": 0, "VERIFY": 1, "HIGH_RISK": 2}[r["label"]]
            trace.append({"Lượt": t, "Mức đánh giá": ordinal})
            if r["label"] == "HIGH_RISK" and first_alert is None:
                first_alert = t
        st.subheader("Diễn tiến đánh giá")
        st.line_chart(pd.DataFrame(trace).set_index("Lượt"), height=190)
        st.caption("0: chưa đủ bằng chứng · 1: cần xác minh · 2: dấu hiệu rủi ro cao. Đây là mức thứ bậc, không phải xác suất.")
        if first_alert:
            st.write(f"Lần đầu phát cảnh báo cao: **lượt {first_alert}**. Mốc này được giữ khi đánh giá báo nhầm và độ trễ.")
        st.download_button("Tải phân tích phần hội thoại đang xem", json.dumps({"input": sample, "analysis": result}, ensure_ascii=False, indent=2), file_name="turnguard-analysis.json", mime="application/json", on_click="ignore")

with custom_tab:
    st.subheader("Thử từng lượt trao đổi")
    st.caption("Thêm từng tin nhắn và chọn người nói để xem đánh giá thay đổi. Nội dung được giữ trong phiên làm việc hiện tại.")
    st.session_state.setdefault("custom_history", [])
    st.session_state.setdefault("custom_events", [])
    role = st.radio("Người viết tin nhắn tiếp theo", ["other", "user"], format_func=lambda r: "Người liên hệ" if r == "other" else "Người nhận tiền", horizontal=True)
    with st.expander("Bổ sung thông tin giao dịch do người dùng cung cấp"):
        with st.form("transaction_input", clear_on_submit=False):
            sender = st.text_input("Tài khoản gửi ban đầu", placeholder="Số đầy đủ hoặc để trống; không dùng tài khoản thật trong demo")
            if st.form_submit_button("Ghi nhận thông tin ở lượt hiện tại"):
                if sender.strip():
                    st.session_state.custom_events.append({"available_at_turn": max(1, len(st.session_state.custom_history)), "sender_account": sender.strip(), "source": "user_input"})
                    st.success("Đã ghi nhận nguồn là người dùng cung cấp.")
    if st.button("Xóa hội thoại thử"):
        st.session_state.custom_history = []
        st.session_state.custom_events = []
        st.rerun()
    for m in st.session_state.custom_history:
        with st.chat_message("user" if m["speaker"] == "user" else "assistant"):
            st.write(m["text"])
    entry = st.chat_input("Nhập một tin nhắn để phân tích…", key="custom_entry")
    if entry:
        st.session_state.custom_history.append({"turn_id": len(st.session_state.custom_history) + 1, "speaker": role, "text": entry})
        st.rerun()
    if st.session_state.custom_history:
        custom = {"history": st.session_state.custom_history, "transaction_events": st.session_state.custom_events}
        show_result(predict(custom, bundle, method))

with workflow_tab:
    st.subheader("Từ tin nhắn đến cảnh báo")
    st.write("Mỗi khi có tin nhắn mới, TurnGuard đọc phần trao đổi đã xuất hiện và cập nhật đánh giá.")
    steps = st.columns(3)
    with steps[0]:
        st.markdown("**1 · Ghi nhận ngữ cảnh**")
        st.write("Phân biệt người liên hệ và người nhận tiền. Lưu tài khoản, nguồn cung cấp và thời điểm xuất hiện.")
    with steps[1]:
        st.markdown("**2 · Phân tích bằng AI**")
        st.write("Kết hợp cách diễn đạt, ý nghĩa lời nhắn và tín hiệu hành vi để đánh giá yêu cầu trong ngữ cảnh.")
    with steps[2]:
        st.markdown("**3 · Cập nhật cảnh báo**")
        st.write("Đưa ra mức đánh giá, hiển thị các đoạn trao đổi liên quan và chỉ ra thông tin cần làm rõ.")
    st.divider()
    st.markdown("**Ba mức đánh giá**")
    st.info("Chưa đủ bằng chứng · Tiếp tục theo dõi và đối chiếu thông tin.")
    st.warning("Cần xác minh · Có yêu cầu hoặc thông tin cần làm rõ trước khi hành động.")
    st.error("Có dấu hiệu rủi ro cao · Xuất hiện yêu cầu nhạy cảm hoặc tổ hợp dấu hiệu đáng ngờ.")
    st.markdown("**Đánh giá có thể thay đổi theo hội thoại**")
    st.write("Một lời yêu cầu hoàn tiền cần được đọc cùng thông tin tài khoản và các trao đổi trước đó. Lời đính chính cũng được ghi nhận để cập nhật đánh giá hiện tại.")
