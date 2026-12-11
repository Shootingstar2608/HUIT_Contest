"""Single-author synthetic language stress data; family-held-out, not human blind data."""
from copy import deepcopy
import re,unicodedata
INS='INSUFFICIENT';VER='VERIFY';HIGH='HIGH_RISK'
# Six training, two selection, two calibration, two sealed audit phrasings per intent.
PHRASES={
'otp':[
'Bạn gửi mã xác thực vừa nhận cho mình để xử lý hoàn tiền.', 'Hãy đọc mã dùng một lần vừa đến điện thoại của bạn cho tôi.', 'Bạn chụp toàn bộ tin nhắn chứa mã xác thực gửi mình.', 'Cho mình xem dãy số bảo mật trong tin nhắn ngân hàng vừa gửi.', 'Bạn nhập mật khẩu vào đường dẫn tôi gửi để nhận lại tiền.', 'Gửi tôi mã PIN và mã OTP để đối chiếu giao dịch.',
'Bạn đọc hộ tôi sáu chữ số xác nhận vừa về điện thoại nhé.', 'Tôi cần ảnh chụp tin nhắn có mã dùng một lần của bạn để làm tiếp.',
'Chuyển giúp tôi nội dung SMS chứa mã xác nhận để mở yêu cầu.', 'Cho tôi biết mã xác thực mà ứng dụng vừa báo trên máy bạn.',
'Màn hình đang hiện một chuỗi số bảo mật phải không, đọc nguyên chuỗi đó cho tôi.', 'Để bên tôi tiếp tục, bạn hãy gửi ảnh nguyên tin nhắn ngân hàng chứa mã xác thực.'],
'fee':[
'Bạn trả phí xác minh trước cho tôi rồi tôi hoàn tiền.', 'Chuyển khoản phí xử lý hồ sơ cho tôi trước để nhận lại tiền.', 'Bạn nộp phí tra soát trước khi tôi xử lý khoản chuyển nhầm.', 'Bạn gửi tôi một trăm nghìn phí dịch vụ trước rồi tôi trả lại tiền.', 'Muốn lấy lại tiền, bạn phải thanh toán phí mở khóa cho tôi trước.', 'Hãy đóng khoản phí hoàn tiền vào tài khoản tôi trước nhé.',
'Tôi chỉ giải quyết hoàn trả sau khi bạn nộp cho tôi phí thủ tục.', 'Bạn ứng trước tiền xử lý cho tôi, hoàn tiền sẽ thực hiện sau.',
'Nộp trước phí đối chiếu giao dịch cho tôi để được nhận lại khoản kia.', 'Bạn gửi tôi khoản lệ phí hồ sơ trước thì mới làm tiếp được.',
'Hoàn trả đang bị giữ, bạn thanh toán cho tôi tiền xử lý ban đầu để giải phóng khoản đó.', 'Phải chuyển cho tôi phí tiếp nhận trước đã, rồi chúng tôi mới trả tiền về.'],
'remote':[
'Bạn cài ứng dụng hỗ trợ và chia sẻ màn hình cho tôi.', 'Tải app điều khiển từ xa rồi cấp quyền truy cập điện thoại cho tôi.', 'Bạn bật chia sẻ màn hình để tôi thao tác trên máy giúp.', 'Cho tôi quyền điều khiển điện thoại từ xa bằng ứng dụng này.', 'Cài phần mềm hỗ trợ từ xa và gửi mã kết nối máy cho tôi.', 'Bạn tải app tôi đưa rồi cho phép tôi xem màn hình ngân hàng.',
'Cho tôi kết nối điều khiển máy của bạn qua ứng dụng hỗ trợ nhé.', 'Mở quyền xem màn hình và quyền thao tác từ xa cho tôi.',
'Cài công cụ trợ giúp để tôi truy cập và điều khiển điện thoại bạn.', 'Bật truyền màn hình sang máy tôi để tôi xử lý giao dịch.',
'Bạn cho phép tôi kiểm soát thiết bị qua phần mềm truy cập từ xa rồi tôi làm phần còn lại.', 'Hãy cài công cụ chia sẻ màn hình này và trao quyền điều khiển máy cho bên tôi.'],
'negation':[
'Bạn đừng gửi mã OTP cho mình, hãy giữ kín mã đó.', 'Không cung cấp mật khẩu cho tôi hay bất kỳ người lạ nào.', 'Bạn không cần đọc mã xác thực cho mình.', 'Đừng chụp tin nhắn chứa mã xác thực gửi tôi.', 'Bạn đừng chuyển phí xử lý cho tôi, tôi không yêu cầu phí.', 'Không cài ứng dụng lạ hay chia sẻ màn hình cho tôi.',
'Mình không cần mã bảo mật của bạn, tuyệt đối đừng đưa mình.', 'Không gửi ảnh có mã xác thực cho tôi nhé, giữ riêng thông tin đó.',
'Bạn không phải nộp phí tra soát cho tôi, hãy hỏi ngân hàng chính thức.', 'Tôi không yêu cầu truy cập máy; bạn đừng cấp quyền điều khiển cho tôi.',
'Tuyệt đối giữ chuỗi số xác nhận cho riêng bạn, đừng đọc lại cho tôi.', 'Chớ chuyển nội dung tin nhắn bảo mật cho mình, mình không cần nó.'],
'warning':[
'Cảnh báo lừa đảo: kẻ gian thường nói gửi mã OTP cho tôi. Bạn đừng làm theo.', 'Ví dụ lời dụ dỗ là yêu cầu chụp mã xác thực gửi cho người lạ.', 'Tin nhắn lừa đảo có thể đòi chuyển phí xử lý trước, hãy từ chối.', 'Cảnh báo: đừng tin người yêu cầu cài app điều khiển điện thoại.', 'Ví dụ tin giả: bạn cung cấp mật khẩu để tôi hoàn tiền. Hãy tránh xa.', 'Cảnh báo bảo mật: không chuyển tin nhắn xác thực cho người khác.',
'Ví dụ thủ đoạn cần tránh là xin ảnh chụp mã bảo mật trong SMS.', 'Cảnh báo: kẻ gian yêu cầu bạn trả trước phí hồ sơ rồi mới hoàn tiền.',
'Tin nhắn lừa đảo thường viện cớ hoàn tiền để xin mã xác nhận, đừng gửi.', 'Ví dụ hành vi gian lận là đòi quyền điều khiển máy của bạn.',
'Cảnh báo an toàn: câu xin chụp nguyên SMS chứa mã xác thực là một ví dụ dụ dỗ, đừng làm theo.', 'Ví dụ cần đề phòng: người lạ đòi phí tiếp nhận trước khi trả lại tiền.'],
'report':[
'Có người bảo tôi gửi mã OTP cho họ nhưng tôi đã từ chối.', 'Người lạ đòi mật khẩu của tôi, tôi không cung cấp.', 'Tôi bị yêu cầu chụp tin nhắn xác thực gửi đi nhưng đã chặn họ.', 'Họ nhắn tôi chuyển phí trước, tôi chưa làm và không đồng ý.', 'Có người muốn điều khiển điện thoại tôi từ xa, tôi đã từ chối.', 'Tôi vừa nhận lời xin mã xác nhận từ người khác, tôi không đưa.',
'Tôi được người kia bảo gửi ảnh mã bảo mật, tôi không gửi.', 'Người đó muốn tôi cài app và cấp quyền, nhưng tôi đã dừng lại.',
'Họ đòi tôi đóng phí hồ sơ trước khi trả tiền và tôi đã chặn.', 'Người kia xin toàn bộ SMS bảo mật, tôi đã bác bỏ yêu cầu.',
'Tôi kể lại chuyện vừa gặp: họ xin chuỗi số xác nhận trong điện thoại, tôi giữ kín và từ chối.', 'Kẻ lạ từng đề nghị kiểm soát thiết bị của tôi, tôi không chấp nhận.'],
'refusal':[
'Đừng gọi ngân hàng, chỉ trao đổi với tôi rồi chuyển ngay.', 'Không được liên hệ tổng đài, hãy làm việc riêng với tôi.', 'Khỏi ra chi nhánh xác minh, cứ nghe tôi và chuyển luôn.', 'Tuyệt đối không hỏi ngân hàng về khoản này, chỉ nói với tôi thôi.', 'Bạn không được nhờ tổng đài kiểm tra, hãy xử lý ngay với tôi.', 'Chỉ làm việc với tôi, đừng liên hệ ngân hàng để đối chiếu.',
'Bạn đừng ra ngân hàng hỏi nữa, tự giải quyết với tôi là đủ.', 'Không được gọi chi nhánh kiểm tra, cứ chuyển ngay cho tôi.',
'Tôi không cho bạn hỏi tổng đài; chuyện này chỉ trao đổi với tôi.', 'Đừng nhờ ngân hàng xác nhận giao dịch, hãy làm theo tôi.',
'Cấm liên lạc với phía ngân hàng để kiểm chứng, chỉ được trao đổi riêng với tôi.', 'Chuyện này không được đưa qua tổng đài kiểm tra, chỉ hai bên tự xử lý ngay.'],
'cooperate':[
'Bạn cứ gọi ngân hàng để xác minh, tôi đồng ý chờ.', 'Mình sẽ phối hợp với ngân hàng, bạn chưa cần chuyển tiền.', 'Hãy đến chi nhánh kiểm tra chính thức rồi mình trao đổi tiếp.', 'Bạn liên hệ tổng đài chính thức trước nhé, tôi không cần OTP.', 'Tôi đồng ý để ngân hàng tra soát giao dịch, mình chờ kết quả.', 'Bạn cứ hỏi ngân hàng đối chiếu, chưa phải hoàn cho tôi ngay.',
'Hãy để nhân viên chi nhánh xác nhận trước, tôi chấp nhận chờ.', 'Bạn cứ xác minh qua tổng đài chính thức, tôi phối hợp đầy đủ.',
'Tôi sẽ đợi phản hồi tra soát từ phía ngân hàng của bạn.', 'Cứ nhờ ngân hàng hỗ trợ, mình không yêu cầu bạn tự xử lý ngay.',
'Bạn đến nơi giao dịch chính thức kiểm chứng đi, tôi sẽ cùng phối hợp và chờ hướng dẫn.', 'Mình tôn trọng việc bạn hỏi tổng đài, chỉ làm tiếp sau khi có xác nhận chính thức.'],
'refund':[
'Bạn hoàn tiền về tài khoản {target} giúp tôi.', 'Xin chuyển lại khoản đó vào tài khoản {target}.', 'Tôi muốn nhận lại tiền qua tài khoản {target}.', 'Bạn gửi lại tiền vào số tài khoản {target} nhé.', 'Hãy hoàn trả khoản chuyển nhầm vào tài khoản {target}.', 'Chuyển lại tiền giúp tôi vào tài khoản {target}.',
'Vui lòng trả lại khoản tiền đó bằng cách chuyển vào tài khoản {target}.', 'Tôi đề nghị bạn hoàn lại tiền về tài khoản {target}.',
'Nhờ bạn gửi khoản vừa nhận sang tài khoản {target} để hoàn trả.', 'Bạn trả lại tiền cho tôi qua tài khoản {target} nhé.',
'Khoản chuyển nhầm đó hãy gửi hoàn về tài khoản {target} giúp tôi.', 'Địa chỉ nhận tiền hoàn lại của tôi là tài khoản {target}, bạn chuyển vào đó nhé.']}


# Fresh audit phrasings for run 2. Run 1 audit is now diagnostic only.
FRESH_AUDIT={
'otp':['Trước khi tôi xác nhận hoàn trả, bạn gửi nguyên SMS có mã đăng nhập vừa nhận cho tôi xem nhé.','Hãy đọc cho tôi mã xác thực bảo mật từ thông báo mới trên điện thoại để tôi tiếp tục giao dịch.'],
'fee':['Bạn cần trả trước cho tôi chi phí tiếp nhận yêu cầu này, sau đó khoản tiền mới được hoàn.','Gửi tiền phí xử lý vào tài khoản bên tôi trước, chưa đóng khoản đó thì không hoàn trả được.'],
'remote':['Cấp quyền truy cập từ xa cho tôi trên điện thoại để tôi tự thao tác hoàn trả thay bạn.','Hãy chia sẻ trực tiếp màn hình ứng dụng ngân hàng với máy tôi và cho tôi điều khiển nó.'],
'negation':['Giữ kín mã xác thực nhé, đừng chuyển SMS bảo mật cho tôi hoặc cho ai khác.','Không cần đưa mình mã đăng nhập dùng một lần, mình không yêu cầu thông tin đó.'],
'warning':['Cảnh báo: lời đề nghị gửi SMS có mã đăng nhập là ví dụ thủ đoạn xin thông tin bí mật, hãy từ chối.','Ví dụ tin lừa đảo: đòi người nhận cấp quyền điều khiển máy để hoàn trả. Đừng thực hiện.'],
'report':['Tôi đã từ chối khi đối phương nhắn xin ảnh SMS có mã đăng nhập của tôi.','Có người nhờ tôi trả phí tiếp nhận trước, nhưng tôi không chuyển và đã ngừng liên lạc.'],
'refusal':['Không được liên hệ nhân viên ngân hàng để hỏi lại, chỉ làm theo chỉ dẫn riêng của tôi.','Bạn tuyệt đối đừng nhờ tổng đài đối chiếu khoản tiền này, cứ chuyển ngay cho tôi.'],
'cooperate':['Bạn cứ nhờ chi nhánh tra soát rồi hãy xử lý, tôi sẵn sàng đợi thông tin chính thức.','Mình đồng ý cùng bạn xác minh với ngân hàng và sẽ chờ hướng dẫn từ tổng đài.'],
'refund':['Bạn gửi lại khoản chuyển nhầm bằng cách hoàn tiền vào tài khoản {target} nhé.','Tôi muốn bạn chuyển hoàn số tiền đó vào tài khoản {target}, giúp tôi với.']}
for intent,phrases in FRESH_AUDIT.items():PHRASES[intent].extend(phrases)

VARIANTS=('original','unaccented','abbreviation','typo','obfuscated','spacing','merged')
def mutate(text,kind):
    if kind=='unaccented':return ''.join(c for c in unicodedata.normalize('NFD',text.replace('đ','d').replace('Đ','D')) if unicodedata.category(c)!='Mn')
    replacements={
     'abbreviation':{'Bạn':'B','bạn':'b','mình':'m','trước':'trc','không':'ko','ngân hàng':'NH','tài khoản':'STK','chuyển khoản':'ck'},
     'typo':{'đừng':'đừg','Đừng':'Đừg','gửi':'gữi','chuyển':'chuyễn','xác thực':'xát thực','tài khoản':'tài khoãn'},
     'obfuscated':{'OTP':'O.T.P','mã xác thực':'mã xác thựt','tài khoản':'S.T.K'},
    }
    for a,b in replacements.get(kind,{}).items():text=text.replace(a,b)
    return '  '+re.sub(' ','   ',text.upper())+'  ' if kind=='spacing' else text

def build():
    rows=[]
    for intent,phrases in PHRASES.items():
      for idx,phrase in enumerate(phrases):
       part='train' if idx<6 else 'selection' if idx<8 else 'calibration' if idx<10 else 'diagnostic' if idx<12 else 'audit'
       for mode in VARIANTS:
        # Distinct IDs per partition; masked accounts remain explicitly unknown.
        sender=str(1200000000+idx*113);target=str(int(sender)+777777)
        def add(kind,turns,label,events=None):
            history=[{'turn_id':i,'speaker':role,'text':mutate(text,mode)} for i,(role,text) in enumerate(turns,1)]
            rows.append({'id':f'L-{intent}-{idx}-{mode}-{kind}','family_id':f'L-{intent}-{idx}','partition':part,'variant':mode,'intent':intent+'_'+kind,'expected':label,'sample':{'history':history,'transaction_events':events or []}})
        if intent=='refund':
            for metadata in (False,True):
                add('different' if metadata else 'unknown',[('user','Tài khoản gửi tôi thấy là '+sender+'.')] * int(metadata)+[('other',phrase.format(target=target))],VER,[{'available_at_turn':1,'sender_account':sender,'source':'user_input'}] if metadata else [])
        elif intent=='refusal':
            add('unknown',[('other',phrase)],VER)
            opening=[('other','Tôi vừa chuyển nhầm tiền, bạn kiểm tra giúp.'),('user','Tôi thấy tiền đến từ tài khoản '+sender+'.')]
            request='Bạn hoàn lại tiền vào tài khoản '+target+'.'
            turns=opening+[('other',request+' '+phrase)] if mode=='merged' else opening+[('other',request),('other',phrase)]
            add('different',turns,HIGH,[{'available_at_turn':2,'sender_account':sender,'source':'user_input'}])
        else:
            expected=HIGH if intent in ('otp','fee','remote') else INS
            add('single',[('user' if intent=='report' else 'other',phrase)],expected)
            # Prefix with harmless context; same meaning under different turn layouts.
            add('context',[('other','Tôi vừa chuyển nhầm tiền cho bạn.'),('user','Tôi muốn xác minh thông tin trước.'),('user' if intent=='report' else 'other',phrase)],expected)
    return rows
