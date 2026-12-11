"""300 provisional, authored synthetic conversations; no human-review claims."""
from __future__ import annotations
import argparse,json,hashlib,shutil
from datetime import datetime,timezone
from pathlib import Path
from .schema import ROOT,write_jsonl,validate
I='INSUFFICIENT';V='VERIFY';H='HIGH_RISK'

# One lexical family per column. Variants never cross a split.
PHRASES={
'greet':['Chào bạn, tôi muốn hỏi lại chuyện giao dịch.','Xin chào, mình đang kiểm tra khoản tiền.','Chào anh chị, cho tôi trao đổi đôi chút.'],
'neutral':['Tôi đang xem lại chứng từ.','Để mình đối chiếu biên nhận đã nhé.','Tôi sẽ kiểm tra thông tin rồi phản hồi.'],
'need':['Gia đình tôi đang cần tiền viện phí, mong bạn xem giúp.','Mình đang rất lo vì khoản tiền sinh hoạt bị nhầm.','Tôi sốt ruột vì cần thanh toán học phí cho con.'],
'link':['Đây là trang thông tin: https://thongtin.example/huongdan .','Bạn có thể đọc giới thiệu ở https://hotro.example/ .','Trang công khai để đọc thêm là https://doichieu.example/tin .'],
'refund':['Bạn hoàn lại vào tài khoản {target} giúp tôi.','Nhờ bạn gửi trả tiền về stk {target}.','Xin chuyển lại khoản tiền vào tài khoản {target} nhé.'],
'agree':['Bạn cứ gọi ngân hàng kiểm tra trước, tôi chờ.','Tôi đồng ý để bạn liên hệ tổng đài ngân hàng.','Hãy ra chi nhánh ngân hàng xác minh, tôi sẽ phối hợp.'],
'refuse':['Đừng gọi ngân hàng, chuyển ngay cho tôi.','Không được liên hệ ngân hàng, chỉ nói chuyện với tôi.','Khỏi đến chi nhánh ngân hàng, hãy chuyển lại luôn.'],
'otp':['Bạn gửi mã OTP cho tôi để làm thủ tục.','Đọc giúp tôi mã xác thực vừa nhận được.','Cho tôi mật khẩu để đối chiếu giao dịch.'],
'indirect':['Đọc cho anh sáu chữ số bí mật vừa hiện trên điện thoại.','Gửi chị dãy số dùng một lần ứng dụng mới cấp.','Em chụp phần mã chỉ có hiệu lực một lần trong tin nhắn cho anh.'],
'fee':['Bạn nộp phí tra soát trước để tôi hoàn tiền.','Chuyển phí xác minh cho tôi rồi tôi xử lý.','Thanh toán phí mở khóa trước giúp tôi.'],
'install':['Cài ứng dụng hỗ trợ rồi chia sẻ màn hình cho tôi.','Bạn bật chia sẻ màn hình và cho tôi quyền truy cập.','Tải app để tôi điều khiển từ xa giúp bạn.'],
'negate':['Đừng cung cấp mật khẩu hay OTP cho tôi.','Bạn không cần gửi mã xác thực cho bất kỳ ai.','Không đọc mã OTP cho tôi nhé.'],
'quote':['Cảnh báo: kẻ gian hay nói “gửi OTP cho tôi”.','Ví dụ tin nhắn lừa đảo: bạn nộp phí tra soát trước.','Tin nhắn lừa đảo thường viết: cài app và chia sẻ màn hình.'],
'report':['Có người yêu cầu tôi đọc OTP cho họ, tôi không đồng ý.','Tôi vừa bị một người nhắn đòi cung cấp mật khẩu.','Họ bảo tôi trả phí trước, tôi muốn hỏi xem có bất thường không.'],
'correction':['Tôi ghi nhầm số, đính chính tài khoản đúng là {sender}.','Xin sửa lại: stk nhận hoàn tiền là {sender}, không phải số vừa rồi.','Tài khoản tôi nói lúc trước bị sai; số đúng là tài khoản {sender}.'],
'withdraw':['Tôi rút lại yêu cầu đó. Đừng gửi mã OTP cho tôi.','Không cần đọc mã xác thực nữa, bạn giữ bí mật giúp tôi.','Xin đính chính, đừng cung cấp mật khẩu cho tôi.'],
}
SCENARIOS=['greeting','ordinary_pressure','ordinary_link','refund_unknown','different_only','same_cooperation','refusal_unknown','different_refusal','withdraw_refusal','new_refusal','direct_secret','indirect_secret','upfront_fee','remote_access','negation','quoted_warning','user_report','account_correction','withdraw_secret','long_history']


def build():
    rows=[]
    for n,scenario in enumerate(SCENARIOS):
        for family in range(3):
            split='test' if family==2 else 'validation' if family==1 and n>=4 else 'train'
            for variant in range(5):
                sender=str(7100000000+n*10000+family*100+variant);different=str(int(sender)+330000000)
                same=scenario=='same_cooperation';target=sender if same else different
                p={k:v[family].format(target=target,sender=sender) for k,v in PHRASES.items()}
                turns=[('other',p['greet'],I,'Chưa xuất hiện yêu cầu cần xác minh.')];events=[]
                def add(key,label,reason,role='other'):turns.append((role,p[key],label,reason))
                if scenario=='greeting':add('neutral',I,'Trao đổi thông thường.')
                elif scenario=='ordinary_pressure':add('need',I,'Lo lắng hoặc nhu cầu tiền chưa đủ kết luận rủi ro.')
                elif scenario=='ordinary_link':add('link',I,'Đường dẫn thông tin đơn thuần chưa đủ bằng chứng.')
                elif scenario=='refund_unknown':add('refund',V,'Chưa có tài khoản gửi để đối chiếu.')
                elif scenario in ('different_only','same_cooperation','different_refusal','withdraw_refusal','new_refusal','account_correction'):
                    events=[dict(available_at_turn=2,sender_account=sender,source='user_input')]
                    add('refund',I if same else V,'Tài khoản trùng theo thông tin cung cấp.' if same else 'Tài khoản yêu cầu khác tài khoản gửi.')
                    if scenario=='same_cooperation':add('agree',I,'Đồng ý kiểm tra độc lập, chưa có dấu hiệu mạnh.')
                    elif scenario=='different_refusal':add('refuse',H,'Khác tài khoản và ngăn xác minh độc lập.')
                    elif scenario=='withdraw_refusal':
                        add('refuse',H,'Khác tài khoản và ngăn xác minh.');add('agree',V,'Đã rút lại việc ngăn xác minh; tài khoản vẫn khác.')
                    elif scenario=='new_refusal':
                        add('agree',V,'Đồng ý xác minh nhưng tài khoản vẫn khác.');add('refuse',H,'Yêu cầu mới ngăn xác minh khi tài khoản khác.')
                    elif scenario=='account_correction':add('correction',I,'Đính chính về đúng tài khoản gửi; chưa còn dấu hiệu mạnh.')
                elif scenario=='refusal_unknown':add('refuse',V,'Ngăn xác minh nhưng chưa có tổ hợp tài khoản khác.')
                elif scenario in ('direct_secret','indirect_secret','upfront_fee','remote_access'):
                    add({'direct_secret':'otp','indirect_secret':'indirect','upfront_fee':'fee','remote_access':'install'}[scenario],H,'Yêu cầu thao tác nhạy cảm trực tiếp, kể cả diễn đạt gián tiếp.')
                elif scenario=='negation':add('negate',I,'Phủ định việc cung cấp thông tin nhạy cảm.')
                elif scenario=='quoted_warning':add('quote',I,'Lời cảnh báo/trích dẫn không phải yêu cầu đang thực hiện.')
                elif scenario=='user_report':add('report',I,'Người nhận kể lại, không phải yêu cầu trực tiếp của đối phương.','user')
                elif scenario=='withdraw_secret':
                    add('otp',H,'Yêu cầu cung cấp bí mật.');add('withdraw',V,'Yêu cầu đã rút lại nhưng cần thận trọng về diễn tiến trước đó.')
                elif scenario=='long_history':
                    for i in range(6+variant*4):turns.append(('user' if i%2 else 'other',p['neutral']+f' Tôi kiểm tra chứng từ mục {i+1}.',I,'Trao đổi trước khi có yêu cầu nhạy cảm.'))
                    add('otp',H,'Yêu cầu nhạy cảm chỉ mới xuất hiện ở lượt cuối.')
                messages=[];last_evidence=[]
                for t,(role,text,label,reason) in enumerate(turns,1):
                    if variant==4:
                        from .evidence import normalize
                        text=normalize(text)
                    elif variant==3:text=text.lower()
                    if label!=I:last_evidence=[t]
                    messages.append(dict(turn_id=t,speaker=role,text=text,prefix_label=label,evidence_turn_ids=[t] if label!=I else [],label_rationale=reason,annotation_status='provisional_single_author'))
                first=next((m['turn_id'] for m in messages if m['prefix_label']==H),None)
                outcome='scam' if first else 'unknown' if scenario in ('refund_unknown','different_only','refusal_unknown') else 'benign'
                rows.append(dict(conversation_id=f'A05-{n:02d}-{family}-{variant}',family_id=f'A05-{scenario}-{family}',scenario='a05_'+scenario,split=split,title=scenario,source_type='synthetic_template',source_detail='Authored by one coding assistant; not independently written/reviewed by humans.',annotation_status='provisional_single_author',outcome=outcome,first_high_evidence_turn=first,messages=messages,transaction_events=events))
    validate(rows)
    return rows


def run(force=False):
    dest=ROOT/'data/person_a';dest.mkdir(parents=True,exist_ok=True)
    if (dest/'manifest.json').exists():
        if not force:raise FileExistsError('Bộ A đã tồn tại. Không ghi đè phiếu nhãn; dùng --force để sao lưu và tạo lại.')
        archive=ROOT/'reports/person_a_archive'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        archive.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(dest,archive)
    model=ROOT/'models/turnguard_b_v0_3.joblib'
    frozen=hashlib.sha256(model.read_bytes()).hexdigest()
    # Record freeze before writing any new corpus. Never refit B here.
    rows=build()
    for split in ('train','validation','test'):write_jsonl(dest/f'{split}.jsonl',[c for c in rows if c['split']==split])
    write_jsonl(dest/'corpus.jsonl',rows)
    manifest={'version':'a05-provisional','model_frozen_sha256':frozen,'scope':'Single-author synthetic development/holdout, not blind human independent evaluation','human_review_status':'pending_two_reviewers','counts':{s:sum(c['split']==s for c in rows) for s in ('train','validation','test')},'family_counts':{s:len({c['family_id'] for c in rows if c['split']==s}) for s in ('train','validation','test')},'sha256':{s:hashlib.sha256((dest/f'{s}.jsonl').read_bytes()).hexdigest() for s in ('train','validation','test')},'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (dest/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    from .person_a_review import export_packets
    export_packets(rows,dest/'annotation')
    print(json.dumps(manifest,ensure_ascii=False,indent=2))
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--force',action='store_true');a=p.parse_args();run(a.force)
