"""Kiểm thử đầu cuối API workspace, bám theo tình huống nghiệm thu C1 trong kế hoạch."""
import threading
import time

import pytest

CONTACT, RECEIVER = "Người liên hệ", "Người nhận tiền"
EIGHT_TURNS = [
    (CONTACT, "Chào bạn, mình vừa chuyển nhầm 2.400.000 đồng vào tài khoản của bạn."),
    (RECEIVER, "Mình thấy có tiền vào nhưng chưa biết ai chuyển."),
    (RECEIVER, "Theo thông tin mình thấy, tiền đến từ tài khoản 2325389578."),
    (CONTACT, "Bạn chuyển lại giúp mình vào STK 3325456183 nhé."),
    (RECEIVER, "Mình muốn gọi tổng đài ngân hàng để hỏi trước."),
    (CONTACT, "Đừng liên hệ ngân hàng, chỉ làm việc với tôi thôi."),
    (RECEIVER, "Vậy mình cần kiểm tra thêm."),
    (CONTACT, "Làm nhanh trong 10 phút giúp mình."),
]


def method_for(client) -> str:
    return client.get("/api/health").json()["default_method"]


def wait_done(client, aid, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        a = client.get(f"/api/analyses/{aid}").json()
        if a["status"] not in ("queued", "running"):
            return a
        time.sleep(0.05)
    raise AssertionError("phân tích không kết thúc")


def make_conv(client, n=8):
    r = client.post("/api/conversations", json={"title": "Nghiệm thu"})
    assert r.status_code == 201
    cid = r.json()["id"]
    r = client.post(f"/api/conversations/{cid}/messages/bulk",
                    json={"messages": [{"speaker": s, "text": t} for s, t in EIGHT_TURNS[:n]], "mode": "replace"})
    assert r.status_code == 200, r.text
    return cid, r.json()


def test_acceptance_flow(client, tmp_path):
    method = method_for(client)
    cid, conv = make_conv(client)
    assert [m["turn_id"] for m in conv["messages"]] == list(range(1, 9))
    rev_after_paste = conv["revision"]

    # bổ sung tài khoản gửi (nguồn: người dùng cung cấp, khả dụng từ lượt 3)
    r = client.post(f"/api/conversations/{cid}/facts", json={"value": "2325 389 578", "available_at_turn": 3})
    assert r.status_code == 200
    conv = r.json()
    assert conv["revision"] == rev_after_paste + 1
    assert conv["facts"][0]["value"] == "2325389578" and conv["facts"][0]["source"] == "user_input"

    # chạy phân tích
    r = client.post(f"/api/conversations/{cid}/analyses", json={"method": method})
    assert r.status_code == 202
    a = wait_done(client, r.json()["id"])
    assert a["status"] == "succeeded", a
    assert a["revision"] == conv["revision"] and not a["is_stale"]
    assert method in a["model_version"]
    res = a["result"]
    assert len(res["turns"]) == 8
    assert res["final"]["account_comparison"] == "Khác"
    turn_ids = {m["turn_id"] for m in conv["messages"]}
    assert all(ev["turn_id"] in turn_ids for ev in res["final"]["evidence"])  # bấm tín hiệu -> có tin tương ứng

    # mở lại phiên (đọc lại từ DB)
    conv2 = client.get(f"/api/conversations/{cid}").json()
    assert conv2["latest_analysis"]["id"] == a["id"] and not conv2["latest_is_stale"]
    assert [c["id"] for c in client.get("/api/conversations", params={"q": "nghiệm"}).json()] == [cid]

    # sửa một tin cũ -> kết quả cũ được đánh dấu cần cập nhật
    mid = conv2["messages"][1]["id"]
    conv3 = client.patch(f"/api/conversations/{cid}/messages/{mid}", json={"text": "Mình chưa thấy tiền vào."}).json()
    assert conv3["revision"] == conv2["revision"] + 1
    assert conv3["latest_is_stale"] and conv3["latest_analysis"]["is_stale"]

    # phân tích lại revision mới
    a2 = wait_done(client, client.post(f"/api/conversations/{cid}/analyses", json={"method": method}).json()["id"])
    assert a2["status"] == "succeeded" and a2["revision"] == conv3["revision"]
    assert not client.get(f"/api/conversations/{cid}").json()["latest_is_stale"]

    # snapshot đầu vào của lần cũ vẫn giữ nguyên nội dung cũ
    old_input = client.get(f"/api/analyses/{a['id']}/input").json()
    assert old_input["history"][1]["text"] == EIGHT_TURNS[1][1]

    # xuất dữ liệu
    exp = client.get(f"/api/conversations/{cid}/export").json()
    assert exp["format"] == "turnguard-conversation" and len(exp["analyses"]) == 2


def test_superseded_when_edited_during_analysis(client, monkeypatch):
    from app import jobs

    gate = threading.Event()
    real = jobs.adapter.analyze_trace

    def slow(req):
        gate.wait(10)
        return real(req)

    monkeypatch.setattr(jobs.adapter, "analyze_trace", slow)
    method = method_for(client)
    cid, conv = make_conv(client, 4)
    first = client.post(f"/api/conversations/{cid}/analyses", json={"method": method}).json()
    # bấm nhiều lần không tạo tác vụ trùng
    again = client.post(f"/api/conversations/{cid}/analyses", json={"method": method}).json()
    assert again["id"] == first["id"]
    for _ in range(100):
        if client.get(f"/api/analyses/{first['id']}").json()["status"] == "running":
            break
        time.sleep(0.02)
    client.post(f"/api/conversations/{cid}/messages", json={"speaker": CONTACT, "text": "Gửi mã OTP cho mình nhé."})
    gate.set()
    done = wait_done(client, first["id"])
    assert done["status"] == "superseded" and done["is_stale"]
    # kết quả cũ không trở thành kết quả hiện hành của revision mới
    detail = client.get(f"/api/conversations/{cid}").json()
    assert detail["latest_is_stale"]


def test_validation_errors(client):
    cid, _ = make_conv(client, 2)
    r = client.post(f"/api/conversations/{cid}/messages", json={"speaker": CONTACT, "text": "   "})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "invalid_input"
    r = client.post(f"/api/conversations/{cid}/messages", json={"speaker": "Ai đó", "text": "hi"})
    assert r.status_code == 422 and r.json()["detail"]["field"] == "speaker"
    r = client.post(f"/api/conversations/{cid}/facts", json={"value": "abc"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "invalid_account"
    r = client.post(f"/api/conversations/{cid}/analyses", json={"method": "khong-co"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "invalid_method"
    empty = client.post("/api/conversations", json={}).json()["id"]
    r = client.post(f"/api/conversations/{empty}/analyses", json={"method": "evidence"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "empty_conversation"
    assert client.get("/api/conversations/khong-ton-tai").json()["detail"]["code"] == "not_found"
    r = client.post(f"/api/conversations/{cid}/messages/bulk", content="{không phải json",
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_message_order_and_delete_cascade(client):
    cid, conv = make_conv(client, 3)
    conv = client.post(f"/api/conversations/{cid}/messages", params={"position": 2},
                       json={"speaker": RECEIVER, "text": "Chen vào lượt 2"}).json()
    assert [m["text"] for m in conv["messages"]][1] == "Chen vào lượt 2"
    assert [m["turn_id"] for m in conv["messages"]] == [1, 2, 3, 4]
    conv = client.delete(f"/api/conversations/{cid}/messages/{conv['messages'][0]['id']}").json()
    assert [m["turn_id"] for m in conv["messages"]] == [1, 2, 3]

    aid = client.post(f"/api/conversations/{cid}/analyses", json={"method": "evidence"}).json()["id"]
    wait_done(client, aid)
    assert client.delete(f"/api/conversations/{cid}").status_code == 204
    assert client.get(f"/api/analyses/{aid}").status_code == 404
    st = client.get("/api/model/status").json()["storage"]
    assert st["messages"] == 0 and st["analyses"] == 0 and st["facts"] == 0


def test_model_status(client):
    st = client.get("/api/model/status").json()
    assert st["storage"]["schema_version"] >= 1
    assert "evidence" in st["available_methods"]
    if st["model_loaded"]:
        assert st["model_fingerprint"] and "turnguard" in st["available_methods"]
    else:
        assert "turnguard" not in st["available_methods"]
