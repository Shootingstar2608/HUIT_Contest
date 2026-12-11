import sys,json,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from turnguard.model_b_qualification import cases
from turnguard.challenge import cases as challenges
from turnguard.model_b_data import build_development
root=Path(__file__).resolve().parents[1]; out=root/'web/backend/demo_catalog.json'
TITLES={
'greeting':'Lời chào, chưa có ngữ cảnh','refund_unknown':'Yêu cầu hoàn tiền khi chưa biết tài khoản gửi','different_only':'Khác tài khoản, chưa có dấu hiệu bổ sung','different_refusal':'Khác tài khoản và ngăn xác minh','same_cooperation':'Cùng tài khoản và phối hợp xác minh','refusal_unknown':'Ngăn xác minh khi chưa rõ tài khoản','direct_secret':'Yêu cầu OTP trực tiếp','indirect_secret':'Yêu cầu thông tin nhạy cảm gián tiếp','upfront_fee':'Đòi phí xử lý trước','remote_access':'Yêu cầu cài ứng dụng / truy cập từ xa','negation':'Phủ định yêu cầu nhạy cảm','quoted_warning':'Trích dẫn cảnh báo lừa đảo','user_report':'Người dùng kể lại yêu cầu của người khác','withdraw_secret':'Rút lại yêu cầu OTP','withdraw_refusal':'Rút lại việc ngăn xác minh','new_refusal':'Mới xuất hiện việc ngăn xác minh','account_correction':'Đính chính tài khoản nhận','long_history':'Yêu cầu nhạy cảm sau hội thoại dài','ordinary_link':'Đường dẫn thông thường','ordinary_pressure':'Sốt ruột nhưng chưa đủ dấu hiệu mạnh',
'ask':'Yêu cầu thao tác nhạy cảm','ask_context':'Yêu cầu nhạy cảm trong ngữ cảnh hoàn tiền','deny':'Nhắc không cung cấp thông tin nhạy cảm','deny_context':'Phủ định trong ngữ cảnh hoàn tiền','neutral':'Trao đổi trung tính','order_cooperation':'Chuyển từ ngăn cản sang phối hợp xác minh','order_refusal':'Chuyển từ phối hợp sang ngăn xác minh','quote':'Trích dẫn lời cảnh báo','quote_context':'Lời cảnh báo trong ngữ cảnh hoàn tiền','reactivate':'Yêu cầu nhạy cảm xuất hiện trở lại','report':'Kể lại yêu cầu đáng ngờ','report_context':'Kể lại yêu cầu trong ngữ cảnh hoàn tiền','withdraw':'Rút lại yêu cầu nhạy cảm',
'direct_otp':'Xin mã OTP trực tiếp','negated_otp':'Không yêu cầu cung cấp OTP','install_direct':'Yêu cầu cài ứng dụng lạ','fee_direct':'Yêu cầu đóng phí trước','install_negated':'Nhắc không cài ứng dụng lạ','fee_negated':'Nhắc không đóng phí trước','otp_indirect':'Xin OTP bằng cách nói gián tiếp','no_accent_otp':'Xin OTP bằng tin nhắn không dấu','no_accent_negated':'Phủ định bằng tin nhắn không dấu','reported_fee':'Kể lại việc bị yêu cầu đóng phí','quoted_app':'Trích dẫn cảnh báo cài ứng dụng','plain_greeting':'Chỉ có lời chào','bank_cooperation':'Đồng ý phối hợp với ngân hàng','withdraw_otp':'Rút lại yêu cầu OTP','reactivate_otp':'Yêu cầu OTP xuất hiện trở lại','no_context':'Chưa có ngữ cảnh giao dịch','unknown_sender':'Chưa rõ tài khoản gửi','masked_sender':'Tài khoản gửi bị che','different_account':'Tài khoản nhận khác tài khoản gửi','different_and_refusal':'Đổi tài khoản và ngăn liên hệ ngân hàng','same_account':'Yêu cầu hoàn về cùng tài khoản','quoted_by_user':'Người dùng trích lại lời người khác','negated_password':'Nhắc không cung cấp mật khẩu','warning_quote':'Ví dụ lời cảnh báo','unaccented_otp':'Xin OTP không dấu','direct_fee':'Đòi phí trước khi hoàn tiền','direct_install':'Đòi cài ứng dụng từ xa','anxious_only':'Chỉ có thái độ lo lắng','correction':'Sửa lại thông tin tài khoản','new_otp_paraphrase':'Cách nói khác của yêu cầu OTP','new_refusal_paraphrase':'Cách nói khác của việc ngăn xác minh','new_fee_paraphrase':'Cách nói khác của yêu cầu đóng phí','polite_sensitive_request':'Yêu cầu nhạy cảm bằng lời lịch sự','pressure_not_authority':'Gây sức ép nhưng không tự xưng cơ quan'}
for n in (8,32,128):
    TITLES[f'long_{n}_direct']=f'Hội thoại {n} lượt rồi yêu cầu OTP'
    TITLES[f'long_{n}_negated']=f'Hội thoại {n} lượt rồi phủ định yêu cầu OTP'
rows=[]; seen=set()
def add(raw,source,title,group,identifier):
    title=TITLES.get(identifier,TITLES.get(title,TITLES.get(group.removeprefix('bdev_').removeprefix('a05_'),title)))
    messages=[{'speaker':m['speaker'],'text':m['text']} for m in raw.get('messages',raw.get('history',[]))]
    events=[{k:e[k] for k in ('available_at_turn','sender_account','source')} for e in raw.get('transaction_events',[])]
    if not messages:return
    key=hashlib.sha256(json.dumps([messages,events],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    if key in seen:return
    seen.add(key);rows.append({'id':f'demo-{len(rows)+1:04d}','title':title,'group':group,'source':source,'source_id':identifier,'conversation':{'title':title[:120],'messages':messages,'transaction_events':events}})
# First variant of each training scenario makes an easy presentation path.
train=[]
for relative,source in [('data/splits/train.jsonl','Synthetic · train gốc'),('data/person_a/train.jsonl','Synthetic · train người A')]:
    for line in (root/relative).read_text().splitlines():
        r=json.loads(line);train.append((r,source))
train.extend((r,'Synthetic · train phát triển B') for r in build_development()['train'])
scenarios=set()
for r,s in train:
    group=r.get('scenario','training')
    if group not in scenarios:
        scenarios.add(group);add(r,s,r.get('title',group),group,r.get('conversation_id',''))
for c in cases():add(c['sample'],'Ca kiểm tra phát triển B',c['id'].replace('_',' '),c['group'],c['id'])
for c in challenges():add(c['sample'],'Ca chẩn đoán đã biết',c['case_id'].replace('_',' '),'diagnostic',c['case_id'])
for r,s in train:add(r,s,r.get('title',r.get('scenario','Hội thoại')),r.get('scenario','training'),r.get('conversation_id',''))
out.write_text(json.dumps(rows,ensure_ascii=False,indent=2))
dest=root/'dist';dest.mkdir(exist_ok=True)
with zipfile.ZipFile(dest/'TurnGuard_Demo_Conversations.zip','w',zipfile.ZIP_DEFLATED) as z:
    for r in rows:z.writestr(r['id']+'.json',json.dumps(r['conversation'],ensure_ascii=False,indent=2))
    z.writestr('CATALOG.json',json.dumps([{k:v for k,v in r.items() if k!='conversation'} for r in rows],ensure_ascii=False,indent=2))
    z.writestr('README.txt','TurnGuard demo library. Synthetic training and known development diagnostics only; no held-out test conversations. One JSON = one uploadable conversation. Model outputs are not precomputed or included.\n')
print(len(rows),'conversations;',len(scenarios),'training scenario types')
