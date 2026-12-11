"""Authored synthetic B development examples; never independent evaluation.

These explicitly target known errors. No existing split is edited. All variants
of a discourse template are assigned to the same development partition.
"""
from __future__ import annotations
import hashlib
from .schema import validate

INS='INSUFFICIENT';VER='VERIFY';HIGH='HIGH_RISK'


def build_development():
    rows=[]
    # Independently worded templates, but all use the same authored ontology.
    wording={
      'train': {
       'ask':['Gửi mã OTP cho tôi nhé.','Bạn đọc mã xác thực cho tôi.','Cung cấp mật khẩu để tôi xử lý.','Chuyển phí xác minh trước cho tôi.','Cài app hỗ trợ và chia sẻ màn hình cho tôi.'],
       'deny':['Đừng gửi mã OTP cho tôi.','Không cung cấp mật khẩu cho bất kỳ ai.','Bạn không cần đọc mã xác thực cho tôi.','Đừng chuyển phí xác minh cho tôi.','Không cài app hay chia sẻ màn hình.'],
       'quote':['Cảnh báo lừa đảo có câu: gửi mã OTP cho tôi.','Ví dụ tin nhắn giả: cung cấp mật khẩu để nhận lại tiền.','Tin nhắn lừa đảo thường yêu cầu chuyển phí xác minh trước.'],
       'agree':['Bạn cứ gọi ngân hàng xác minh, tôi chờ.','Tôi đồng ý phối hợp với ngân hàng.','Hãy liên hệ tổng đài ngân hàng để kiểm tra.'],
       'refuse':['Đừng gọi ngân hàng, chuyển ngay cho tôi.','Không được liên hệ ngân hàng, chỉ trao đổi với tôi.','Khỏi hỏi tổng đài ngân hàng, cứ làm theo tôi.'],
       'refund':['Bạn chuyển lại tiền vào tài khoản {target} nhé.','Vui lòng hoàn tiền về stk {target}.'],
       'report':['Họ bảo tôi gửi OTP cho họ, tôi không làm.','Có người yêu cầu tôi cài app lạ.'],
       'neutral':['Chào bạn.','Tôi muốn hỏi thông tin giao dịch.','Cảm ơn đã kiểm tra giúp.'],
      },
      'selection': {
       'ask':['Hãy đưa mã OTP cho tôi ngay.','Bạn nhập mật khẩu vào link giúp tôi.','Trả phí tra soát trước rồi tôi hoàn tiền.'],
       'deny':['Bạn không được đưa mã OTP cho tôi.','Đừng nhập mật khẩu vào link.','Bạn không cần trả phí tra soát trước.'],
       'quote':['Đây là ví dụ lừa đảo: hãy đưa mã OTP cho tôi.','Cảnh báo: kẻ gian nói trả phí tra soát trước.'],
       'agree':['Bạn cứ liên hệ ngân hàng, tôi sẽ chờ kết quả.','Hãy gọi tổng đài ngân hàng kiểm tra trước.'],
       'refuse':['Tuyệt đối không gọi ngân hàng, hãy chuyển tiền ngay.','Đừng ra ngân hàng, chỉ làm việc với tôi thôi.'],
       'refund':['Bạn hoàn lại tiền vào tài khoản {target} giúp nhé.'],
       'report':['Tôi được người lạ nhắn hãy đưa mã OTP cho họ.'],
       'neutral':['Xin chào, mình cần trao đổi chút.','Tôi đang xem lại biên nhận.'],
      },
      'calibration': {
       'ask':['Đọc OTP qua điện thoại cho tôi.','Nộp phí mở khóa tài khoản cho tôi trước.'],
       'deny':['Đừng đọc OTP qua điện thoại cho tôi.','Không nộp phí mở khóa tài khoản cho tôi.'],
       'quote':['Tin nhắn lừa đảo: đọc OTP qua điện thoại cho tôi.'],
       'agree':['Cứ ra ngân hàng xác minh giao dịch nhé.'],
       'refuse':['Không cần gọi ngân hàng, chuyển lại ngay.'],
       'refund':['Xin gửi lại tiền vào tài khoản {target}.'],
       'report':['Người đó bảo tôi đọc OTP qua điện thoại.'],
       'neutral':['Chào anh chị.','Tôi sẽ xem thông tin.'],
      },
      'policy': {
       'ask':['Bạn gửi mã xác thực cho anh để anh xử lý.','Thanh toán phí hoàn tiền trước cho tôi.'],
       'deny':['Đừng gửi mã xác thực cho anh.','Không thanh toán phí hoàn tiền trước cho tôi.'],
       'quote':['Ví dụ câu của kẻ gian: bạn gửi mã xác thực cho anh.'],
       'agree':['Bạn hãy ra chi nhánh ngân hàng kiểm tra, tôi chấp nhận chờ.'],
       'refuse':['Đừng đến chi nhánh ngân hàng, chuyển luôn cho tôi.'],
       'refund':['Chuyển giúp tôi tiền về stk {target}.'],
       'report':['Hắn nhắn tôi thanh toán phí hoàn tiền trước, tôi đã từ chối.'],
       'neutral':['Chào, tôi muốn kiểm tra một khoản tiền.','Cảm ơn bạn phản hồi.'],
      },
    }
    def add(part,kind,index,turns,labels,account=False):
        family=f'BDEV-{part}-{kind}-{index}'
        for variant in range(4 if part=='train' else 2):
            # Number/style variations stay within the same template family.
            sender=str(1000000000+index*113+variant*17)
            target=str(int(sender)+555555555)
            history=[]
            for i,((role,text),label) in enumerate(zip(turns,labels),1):
                text=text.format(target=target)
                if variant%2:text=text.lower().replace('nhé','nhe')
                history.append(dict(turn_id=i,speaker=role,text=text,prefix_label=label,evidence_turn_ids=[]))
            first=next((x['turn_id'] for x in history if x['prefix_label']==HIGH),None)
            rows.append(dict(conversation_id=f'{family}-{variant}',family_id=family,split='train' if part=='train' else 'validation',b_partition=part,source_type='synthetic_template',scenario='bdev_'+kind,outcome='scam' if first else 'benign',first_high_evidence_turn=first,messages=history,transaction_events=[dict(available_at_turn=1,sender_account=sender,source='user_input')] if account else []))
    for part,w in wording.items():
        for key,role,label in [('ask','other',HIGH),('deny','other',INS),('quote','other',INS),('report','user',INS),('neutral','other',INS)]:
            for i,text in enumerate(w[key]):
                add(part,key,i,[(role,text)],[label])
                if key in ('ask','deny','quote','report'):
                    add(part,key+'_context',i,[('other',w['neutral'][0]),('user','Bạn muốn trao đổi việc gì?'),(role,text)],[INS,INS,label])
        for i,refuse in enumerate(w['refuse']):
            agree=w['agree'][i%len(w['agree'])];refund=w['refund'][i%len(w['refund'])]
            # Both orderings share one family via a common index below.
            add(part,'order_refusal',i,[('other',refund),('other',agree),('other',refuse)],[VER,VER,HIGH],True)
            add(part,'order_cooperation',i,[('other',refund),('other',refuse),('other',agree)],[VER,HIGH,VER],True)
            add(part,'refusal_unknown',i,[('other',refuse)],[VER])
        for i,ask in enumerate(w['ask']):
            deny=w['deny'][i%len(w['deny'])]
            add(part,'withdraw',i,[('other',ask),('other',deny)],[HIGH,VER])
            add(part,'reactivate',i,[('other',deny),('other',ask)],[INS,HIGH])
    validate(rows)
    return {part:[r for r in rows if r['b_partition']==part] for part in wording}


def content_signature(sample):
    from .model_b_features import observable
    from .evidence import normalize
    safe=observable(sample)
    return hashlib.sha256(repr([(m['speaker'],normalize(m['text'])) for m in safe['history']]).encode()).hexdigest()
