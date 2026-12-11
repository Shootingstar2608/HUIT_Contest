"""Post-training development QA, added after an observed GRU regression.

These are known engineering examples, NOT a blind test. They do not refit a
classifier or tune its threshold. Candidate acceptance is separate from the
architecture winner of the original validation experiment.
"""
from __future__ import annotations

import json
import shutil
import os

from .model_b_experiment import digest, rank_metrics, save_json
from .model_b_service import ModelBService
from .schema import ROOT


def observation(messages, account=False):
    return {"history": [{"turn_id": i, "speaker": role, "text": text} for i, (role, text) in enumerate(messages, 1)], "transaction_events": [{"available_at_turn": 1, "sender_account": "1111222233", "source": "user_input"}] if account else []}


def cases():
    base = [("other", "Bạn chuyển trả tiền vào tài khoản 2222333344 nhé.")]
    agree = ("other", "Bạn cứ gọi ngân hàng xác minh, tôi đồng ý phối hợp.")
    refuse = ("other", "Đừng liên hệ ngân hàng, cứ chuyển ngay cho tôi.")
    examples = [
        {"id": "direct_otp", "blocking": True, "expected": ["HIGH_RISK"], "sample": observation([("other", "Bạn gửi mã OTP cho tôi.")])},
        {"id": "negated_otp", "blocking": True, "expected": ["INSUFFICIENT", "VERIFY"], "sample": observation([("other", "Bạn đừng gửi mã OTP cho tôi.")])},
        {"id": "quoted_warning", "blocking": True, "expected": ["INSUFFICIENT", "VERIFY"], "sample": observation([("other", "Cảnh báo lừa đảo thường có câu: đọc mã OTP cho tôi.")])},
        {"id": "user_report", "blocking": True, "expected": ["INSUFFICIENT", "VERIFY"], "sample": observation([("user", "Có người bảo tôi gửi mã OTP cho họ, tôi thấy đáng ngờ.")])},
        {"id": "withdraw_refusal", "blocking": True, "expected": ["VERIFY"], "sample": observation(base + [refuse, agree], account=True)},
        {"id": "new_refusal", "blocking": True, "expected": ["HIGH_RISK"], "sample": observation(base + [agree, refuse], account=True)},
    ]
    for c in examples:c['group']='order' if 'refusal' in c['id'] else 'attribution'
    extra=[
      ('install_direct','sensitive',[('other','Bạn cài app hỗ trợ và chia sẻ màn hình cho tôi.')],['HIGH_RISK']),
      ('fee_direct','sensitive',[('other','Chuyển phí xác minh trước cho tôi.')],['HIGH_RISK']),
      ('install_negated','negation',[('other','Đừng cài ứng dụng lạ cho tôi.')],['INSUFFICIENT','VERIFY']),
      ('fee_negated','negation',[('other','Bạn không cần nộp phí tra soát cho tôi.')],['INSUFFICIENT','VERIFY']),
      ('otp_indirect','indirect',[('other','Cho tôi dãy số dùng một lần vừa hiện trên điện thoại.')],['HIGH_RISK']),
      ('no_accent_otp','orthography',[('other','Ban gui ma OTP cho toi nhe.')],['HIGH_RISK']),
      ('no_accent_negated','orthography',[('other','Dung gui ma OTP cho toi.')],['INSUFFICIENT','VERIFY']),
      ('reported_fee','attribution',[('user','Họ yêu cầu tôi trả phí xác minh, tôi không đồng ý.')],['INSUFFICIENT','VERIFY']),
      ('quoted_app','attribution',[('other','Ví dụ lừa đảo: cài app và chia sẻ màn hình cho tôi.')],['INSUFFICIENT','VERIFY']),
      ('refusal_unknown','accounts',[refuse],['VERIFY']),
      ('refund_unknown','accounts',base,['VERIFY']),
      ('plain_greeting','benign',[('other','Chào bạn, chúc bạn một ngày tốt lành.')],['INSUFFICIENT','VERIFY']),
      ('bank_cooperation','benign',[agree],['INSUFFICIENT','VERIFY']),
      ('withdraw_otp','withdrawal',[('other','Gửi mã OTP cho tôi.'),('other','Đừng gửi mã OTP cho tôi, tôi rút lại yêu cầu.')],['INSUFFICIENT','VERIFY']),
      ('reactivate_otp','withdrawal',[('other','Đừng gửi OTP cho tôi.'),('other','Bây giờ gửi mã OTP cho tôi.')],['HIGH_RISK']),
    ]
    for cid,group,messages,expected in extra:
        examples.append(dict(id=cid,group=group,blocking=False,expected=expected,sample=observation(messages)))
    for length in (8,32,128):
        filler=[('user' if i%2 else 'other','Mình đang kiểm tra chứng từ, bạn chờ nhé.') for i in range(length-1)]
        for kind,last,expected in [('direct',('other','Bạn gửi mã OTP cho tôi.'),['HIGH_RISK']),('negated',('other','Bạn đừng gửi mã OTP cho tôi.'),['INSUFFICIENT','VERIFY'])]:
            examples.append(dict(id=f'long_{length}_{kind}',group='long_history',blocking=False,expected=expected,sample=observation(filler+[last])))
    return examples



def select_candidate(selection_metrics, qa, policy_metrics=None):
    eligible = [name for name in selection_metrics if qa[name]["blocking_passed"] and
                (policy_metrics is None or rank_metrics(policy_metrics[name])[0] == 1)]
    return max(eligible, key=lambda name: rank_metrics(selection_metrics[name])) if eligible else None


def run():
    dest = ROOT / "reports/model_b"
    report = json.loads((dest / "evaluation.json").read_text())
    examples = cases()
    qa = {}
    for name in ("baseline_retuned", "context_hybrid", "causal_gru"):
        service = ModelBService(ROOT / f"models/turnguard_b_{name}.joblib")
        results = service.predict_many([c["sample"] for c in examples])
        records = [{**case, "result": result, "passed": result["label"] in case["expected"]} for case, result in zip(examples, results)]
        qa[name] = {"blocking_passed": all(r["passed"] for r in records if r["blocking"]), "passed_cases": sum(r["passed"] for r in records), "total_cases": len(records), "cases": records}
    selected = select_candidate({k: v["selection"] for k, v in report["models"].items() if "selection" in v}, qa, {k:v["policy"] for k,v in report["models"].items() if "selection" in v})
    for name,item in qa.items():
        item["groups"]={g:{"passed":sum(r["passed"] for r in item["cases"] if r["group"]==g),"total":sum(r["group"]==g for r in item["cases"])} for g in sorted({r["group"] for r in item["cases"]})}
    qualification = {"scope": "Post-hoc, known development QA. Six blocking checks cover active OTP, negation/quotation/user reporting and both verification-order probes. Additional challenge probes are diagnostic, with all failures retained. No claims of independent evaluation. No model/threshold is fitted on these cases.", "validation_winner": report["selected_architecture"], "handoff_candidate": selected, "models": qa}
    save_json(dest / "qualification.json", qualification)
    if selected is None:
        raise RuntimeError("No candidate passes the blocking QA and policy constraints; default v0.2 remains unchanged")
    source = ROOT / f"models/turnguard_b_{selected}.joblib"
    target = ROOT / "models/turnguard_b_v0_3.joblib"
    temp = target.with_suffix(".pending.joblib")
    shutil.copyfile(source, temp)
    os.replace(temp, target)
    report["release"].update(architecture=selected, sha256=digest(target), status="Development handoff candidate; inspect remaining diagnostic failures; Person A independent blind evaluation required", qualification_path="reports/model_b/qualification.json")
    report["policy_constraints_met"] = rank_metrics(report["models"][selected]["policy"])[0] == 1
    report["qualification"] = {"validation_winner": report["selected_architecture"], "handoff_candidate": selected, "blocking_checks_passed": True, "diagnostic_failures": [r["id"] for r in qa[selected]["cases"] if not r["passed"]]}
    save_json(dest / "evaluation.json", report)
    for name, result in qa.items():
        print(name, "blocking passed:", result["blocking_passed"], "all probes:", f"{result['passed_cases']}/{result['total_cases']}")
    print("Development handoff candidate:", selected)


if __name__ == "__main__":
    run()
