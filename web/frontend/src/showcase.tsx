import React,{useEffect,useRef,useState} from 'react';
type Conversation={title:string;messages:{speaker:'user'|'other';text:string}[];transaction_events:{available_at_turn:number;sender_account:string;source:string}[]};
type Summary={id:string;title:string;group:string;source:string;source_id:string;turns:number};
type Demo=Summary&{conversation:Conversation};
type Label='INSUFFICIENT'|'VERIFY'|'HIGH_RISK';
type Replay={turn:number;current:{label:Label;probabilities:Record<Label,number>;evidence:{turn_id:number;name:string;quote:string}[];account_comparison:string;model_version:string;missing_information:string[]};timeline:{turn:number;label:Label}[]};
const labels:Record<Label,string>={INSUFFICIENT:'Chưa đủ bằng chứng',VERIFY:'Cần xác minh thêm',HIGH_RISK:'Có dấu hiệu rủi ro cao'};
async function get<T>(path:string,options:RequestInit={}):Promise<T>{const r=await fetch('/api/demo'+path,options);if(!r.ok){const e=await r.json();throw Error(typeof e.detail==='string'?e.detail:'Chưa thực hiện được yêu cầu')}return r.json()}
export function DemoLibrary({onOpen,ready}:{onOpen:(c:Conversation)=>Promise<void>;ready:boolean}){
 const [catalog,setCatalog]=useState<Summary[]>([]),[id,setId]=useState(''),[demo,setDemo]=useState<Demo|null>(null),[query,setQuery]=useState(''),[group,setGroup]=useState(''),[limit,setLimit]=useState(60),[turn,setTurn]=useState(0),[playing,setPlaying]=useState(false),[speed,setSpeed]=useState(1800),[result,setResult]=useState<Replay|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(false),[opening,setOpening]=useState(false);
 const chat=useRef<HTMLDivElement>(null);
 useEffect(()=>{const controller=new AbortController();get<Summary[]>('/catalog',{signal:controller.signal}).then(rows=>{setCatalog(rows);setId(rows[0]?.id||'')}).catch(e=>{if(e.name!=='AbortError')setError(e.message)});return()=>controller.abort()},[]);
 useEffect(()=>{if(!id)return;const controller=new AbortController();setDemo(null);setTurn(0);setResult(null);setPlaying(false);setError('');get<Demo>('/'+id,{signal:controller.signal}).then(setDemo).catch(e=>{if(e.name!=='AbortError')setError(e.message)});return()=>controller.abort()},[id]);
 useEffect(()=>{setResult(null);setError('');if(!demo||turn===0){setLoading(false);return}if(!ready){setPlaying(false);setLoading(false);return}const controller=new AbortController();let active=true;setLoading(true);get<Replay>('/'+demo.id+'/replay',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({turn}),signal:controller.signal}).then(r=>{if(active)setResult(r)}).catch(e=>{if(active&&e.name!=='AbortError'){setError(e.message);setPlaying(false)}}).finally(()=>{if(active)setLoading(false)});return()=>{active=false;controller.abort()}},[demo,turn,ready]);
 useEffect(()=>{if(!playing||!demo||!ready||loading)return;if(turn>=demo.turns){setPlaying(false);return}if(turn>0&&result?.turn!==turn)return;const timer=setTimeout(()=>setTurn(t=>t+1),speed);return()=>clearTimeout(timer)},[playing,demo,turn,ready,loading,result,speed]);
 useEffect(()=>{chat.current?.scrollTo({top:chat.current.scrollHeight,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})},[turn]);
 const filtered=catalog.filter(c=>(!group||c.group===group)&&`${c.title} ${c.id} ${c.source} ${c.group} ${c.source_id}`.toLocaleLowerCase('vi').includes(query.toLocaleLowerCase('vi')));
 const visible=result?.turn===turn?result:null;
 function seek(t:number){setPlaying(false);setTurn(t);setResult(null)}
 async function open(prefix:boolean){if(!demo)return;setOpening(true);setPlaying(false);setError('');try{await onOpen(prefix?{...demo.conversation,messages:demo.conversation.messages.slice(0,turn),transaction_events:demo.conversation.transaction_events.filter(e=>e.available_at_turn<=turn)}:demo.conversation)}catch(e){setError((e as Error).message)}finally{setOpening(false)}}
 return <section className="showcase-page"><div className="showcase-heading"><div><p className="eyebrow">CHỌN KỊCH BẢN · PHÁT TỪNG LƯỢT · PHÂN TÍCH THẬT</p><h1>Diễn tiến làm nên khác biệt.</h1><p>{catalog.length.toLocaleString('vi')} hội thoại · {new Set(catalog.map(c=>c.group)).size} nhóm tình huống · JSON sẵn để nhập vào ứng dụng.</p></div><a className="secondary" href="/api/demo/download" download>Tải toàn bộ JSON (.zip) ↓</a></div>
 <p className="demo-origin">Các ví dụ là dữ liệu synthetic thuộc tập train và ca kiểm tra phát triển đã biết. Đây là thư viện minh họa, không phải kết quả đánh giá độc lập trên tập test.</p>
 {error&&<p className="inline-error" role="alert">{error} <button onClick={()=>{setTurn(0);setResult(null);setError('')}}>Đặt lại</button></p>}
 <div className="demo-layout"><aside className="demo-catalog"><label className="field">Tìm kịch bản<input value={query} onChange={e=>{setQuery(e.target.value);setLimit(60)}} placeholder="OTP, tài khoản, ngân hàng…"/></label><label className="field">Nhóm tình huống<select value={group} onChange={e=>{setGroup(e.target.value);setLimit(60)}}><option value="">Tất cả nhóm</option>{Array.from(new Set(catalog.map(c=>c.group))).map(g=><option key={g} value={g}>{catalog.find(c=>c.group===g)?.title} ({g})</option>)}</select></label><small>{filtered.length} kịch bản phù hợp</small><nav aria-label="Danh sách kịch bản demo">{filtered.slice(0,limit).map(c=><button key={c.id} className={id===c.id?'selected':''} onClick={()=>setId(c.id)}><b>{c.title}</b><span>{c.id} · {c.turns} lượt</span><small>{c.source}</small></button>)}</nav>{filtered.length===0&&<p>Không tìm thấy. Thử từ khóa khác.</p>}{filtered.length>limit&&<button className="secondary" onClick={()=>setLimit(n=>n+60)}>Xem thêm 60 kịch bản</button>}</aside>
 {demo?<div className="demo-stage"><header className="demo-title"><div><p className="eyebrow">{demo.id} / {demo.source}</p><h2>{demo.title}</h2></div><a className="secondary compact" href={'/api/demo/'+demo.id+'/download'} download>JSON ↓</a></header><div className="replay-toolbar"><button className="secondary compact" onClick={()=>seek(0)} disabled={turn===0}>↺ Đầu</button><button className="secondary compact" onClick={()=>seek(Math.max(0,turn-1))} disabled={turn===0}>← Trước</button><button className="primary compact" disabled={!ready||turn===demo.turns} onClick={()=>setPlaying(p=>!p)}>{playing?'Ⅱ Tạm dừng':'▶ Tự phát'}</button><button className="secondary compact" onClick={()=>seek(Math.min(demo.turns,turn+1))} disabled={turn===demo.turns}>Tiếp →</button><select aria-label="Tốc độ phát demo" value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value={1000}>Nhanh · 1 giây</option><option value={1800}>Vừa · 1,8 giây</option><option value={3500}>Chậm · 3,5 giây</option></select></div>
 <label className="replay-progress">Lượt {turn} / {demo.turns}<input aria-label="Lượt demo" type="range" min={0} max={demo.turns} value={turn} onChange={e=>seek(Number(e.target.value))}/></label>
 <div className="replay-grid"><div className="replay-chat" ref={chat} aria-label="Tin nhắn demo đã phát">{turn===0?<div className="demo-empty"><span>01 → 02 → 03</span><h3>Bắt đầu từ khi chưa biết gì.</h3><p>Nhấn Tiếp hoặc Tự phát. AI chỉ nhận các tin nhắn và thông tin tài khoản đã xuất hiện tại lượt đang xem.</p></div>:demo.conversation.messages.slice(0,turn).map((m,i)=><article key={i} className={'replay-bubble '+m.speaker}><small>LƯỢT {i+1} · {m.speaker==='other'?'ĐỐI PHƯƠNG':'BẠN'}</small><p>{m.text}</p></article>)}</div><aside className="replay-insight" aria-live="polite"><p className="eyebrow">ĐÁNH GIÁ TẠI LƯỢT {turn}</p>{!ready?<p>AI đang khởi động. Chờ trạng thái sẵn sàng để phát.</p>:loading?<p><span className="spinner"/> Đang tính bằng mô hình thật…</p>:visible?<><h2 className={'risk-text '+visible.current.label}>{labels[visible.current.label]}</h2><div className="score-bars">{Object.entries(visible.current.probabilities).map(([key,value])=><div key={key}><span>{labels[key as Label]} <b>{(value*100).toFixed(1)}%</b></span><meter min={0} max={1} value={value}/></div>)}</div><small>Điểm mô hình, chưa phải xác suất lừa đảo thực tế.</small><h3>Tín hiệu trích xuất riêng</h3>{visible.current.evidence.length?visible.current.evidence.map((e,i)=><blockquote key={i}><b>Lượt {e.turn_id} · {e.name}</b><p>{e.quote}</p></blockquote>):<p>Chưa có tín hiệu được trích xuất.</p>}<p>Đối chiếu tài khoản: <b>{({UNKNOWN:'Chưa đủ thông tin',SAME:'Trùng',DIFFERENT:'Khác'} as Record<string,string>)[visible.current.account_comparison]||visible.current.account_comparison}</b></p><small>AI {visible.current.model_version}. Tín hiệu không thay thế dự đoán AI.</small></>:<p>Chưa có đánh giá tại lượt này.</p>}
 <details><summary>Thông tin tài khoản đã có</summary>{demo.conversation.transaction_events.filter(e=>e.available_at_turn<=turn).map((e,i)=><p key={i}>Lượt {e.available_at_turn}: {e.sender_account} · {e.source}</p>)}{!demo.conversation.transaction_events.some(e=>e.available_at_turn<=turn)&&<p>Chưa có thông tin.</p>}</details></aside></div>
 <div className="demo-timeline" aria-label="Diễn tiến demo">{visible?.timeline.map(t=><button key={t.turn} className={t.label} title={labels[t.label]} onClick={()=>seek(t.turn)}>{t.turn}</button>)}</div><div className="demo-footer"><p>Kết quả được tính lại theo phần hội thoại đã phát; không gửi các lượt tương lai vào AI.</p><button className="secondary compact" disabled={opening||turn===0} onClick={()=>open(true)}>Phân tích phần đã phát</button><button className="primary compact" disabled={opening} onClick={()=>open(false)}>Mở toàn bộ để chỉnh sửa →</button></div></div>:<p>Đang tải kịch bản…</p>}</div></section>
}

type Slide={kicker:string;title:string;intro:string;cards:{title:string;text:string}[];note:string;flow?:string[]};
const slides:Slide[]=[
  {
    "kicker": "GIỚI THIỆU / 01",
    "title": "Theo dõi hội thoại.\nNhận biết dấu hiệu rủi ro.",
    "intro": "TurnGuard phân tích các cuộc trao đổi về chuyển nhầm tiền để giúp người dùng nhận ra những chi tiết cần kiểm tra trước khi hoàn trả.",
    "cards": [
      {
        "title": "Vấn đề cần giải quyết",
        "text": "Một lời nhắn “tôi chuyển nhầm tiền” chưa nói lên toàn bộ câu chuyện. Cần xem người đó yêu cầu gì và cách họ trao đổi sau đó."
      },
      {
        "title": "Cách nhóm tiếp cận",
        "text": "Đánh giá lại sau mỗi tin nhắn, theo dõi dấu hiệu mới và cho người dùng xem những câu liên quan trong cuộc trao đổi."
      }
    ],
    "note": "Có thể mở đầu: “Nếu một người nhắn rằng họ chuyển nhầm tiền, mình có nên chuyển lại ngay không? TurnGuard giúp mình xem kỹ cả cuộc trao đổi và những thông tin cần xác minh.” Giới thiệu đây là ứng dụng hỗ trợ đánh giá, chưa thể kết luận ai là người lừa đảo."
  },
  {
    "kicker": "BÀI TOÁN / 02",
    "title": "Xem cả cuộc trao đổi\nđể hiểu rõ tình huống.",
    "intro": "Cùng là yêu cầu hoàn tiền, nhưng người đồng ý xác minh qua ngân hàng và người ngăn bạn kiểm tra lại có cách hành xử rất khác nhau.",
    "cards": [
      {
        "title": "Đối chiếu thông tin chuyển tiền",
        "text": "Tiền đến từ tài khoản nào? Người kia muốn nhận lại ở đâu? Những chi tiết này đã được kiểm tra hay mới chỉ do họ nói?"
      },
      {
        "title": "Theo dõi yêu cầu của người liên hệ",
        "text": "Họ có đổi tài khoản nhận tiền, xin mã OTP, thúc ép chuyển ngay hoặc ngăn bạn liên hệ ngân hàng không?"
      },
      {
        "title": "Đọc đúng ý của câu nói",
        "text": "“Đừng gửi OTP cho tôi” là lời nhắc giữ kín mã. “Gửi OTP cho tôi” lại là một yêu cầu khác. Mô hình cần phân biệt được hai ý này."
      }
    ],
    "note": "Đưa ra hai ví dụ ngắn: một người đang lo nhưng vẫn đồng ý chờ ngân hàng kiểm tra; một người muốn bạn chuyển sang tài khoản khác và cấm gọi ngân hàng. Nhấn mạnh cần xem cả nội dung lẫn diễn biến, thay vì kết luận chỉ vì người kia sốt ruột hoặc câu nói có chữ OTP."
  },
  {
    "kicker": "THÔNG TIN HỆ THỐNG SỬ DỤNG / 03",
    "title": "Đánh giá dựa trên\nthông tin đã có.",
    "intro": "Ví dụ: khi xem đến tin thứ 5, hệ thống chỉ dùng 5 tin đầu và thông tin đã biết lúc đó. Nội dung xuất hiện ở tin thứ 6 chưa được dùng để đánh giá.",
    "flow": [
      "Người gửi tin",
      "Tin nhắn đã có",
      "Thông tin tài khoản đã biết",
      "Đánh giá hiện tại"
    ],
    "cards": [
      {
        "title": "Phân biệt ai đang nói",
        "text": "“Bạn” và “Đối phương” là hai vai riêng. Việc bạn kể lại một yêu cầu đáng ngờ cần được phân biệt với việc đối phương đang đưa ra yêu cầu đó."
      },
      {
        "title": "Biết thông tin từ lúc nào",
        "text": "Bạn nhập tài khoản đã gửi tiền và chọn lượt bắt đầu biết thông tin này. Hệ thống dùng để đối chiếu; chưa kết nối trực tiếp với ngân hàng."
      }
    ],
    "note": "Có thể nói: “Mình đang đọc hội thoại đến đâu thì hệ thống đánh giá đến đó, không xem trước những tin phía sau.” Nếu tài khoản gửi chỉ được biết ở tin thứ 5, các đánh giá ở tin thứ 1 đến thứ 4 chưa được dùng thông tin này. Trong demo, dừng trước và sau lúc có số tài khoản để minh họa."
  },
  {
    "kicker": "CÁCH AI XỬ LÝ HỘI THOẠI / 04",
    "title": "Đọc nội dung tin nhắn\nvà theo dõi diễn biến.",
    "intro": "E5 chuyển câu chữ thành dữ liệu để mô hình xử lý. GRU tổng hợp các tin theo thứ tự, cùng vai người nói và thông tin đã có, rồi đưa ra mức đánh giá.",
    "flow": [
      "Chuẩn hóa lỗi gõ",
      "Mã hóa câu bằng E5",
      "Thêm vai và thông tin đã biết",
      "Theo dõi chuỗi tin bằng GRU",
      "Đưa ra đánh giá"
    ],
    "cards": [
      {
        "title": "Xử lý cách diễn đạt",
        "text": "Hệ thống chuẩn hóa một số lỗi gõ, viết tắt và dạng viết như “O.T.P”. Mô hình cũng được huấn luyện thêm với các câu đổi cách nói. Câu gốc vẫn được giữ lại."
      },
      {
        "title": "Cập nhật theo tin nhắn mới",
        "text": "GRU tổng hợp những gì đã xuất hiện để đánh giá lượt hiện tại. Khi có thêm yêu cầu hoặc lời đính chính, kết quả có thể thay đổi."
      }
    ],
    "note": "Có thể giải thích: “E5 giúp biến câu chữ thành một dạng dữ liệu số. GRU giống như phần ghi nhớ và cập nhật diễn biến sau mỗi tin nhắn.” Nếu được hỏi sâu hơn: E5 tạo biểu diễn 384 chiều, GRU có 64 chiều ẩn; bản đang dùng là 0.4.1-language. Chuẩn hóa có giới hạn và không tự ép nhãn dự đoán. Không khẳng định mô hình hiểu đúng mọi cách nói."
  },
  {
    "kicker": "CÁCH ĐỌC KẾT QUẢ / 05",
    "title": "Ba mức đánh giá\nđể biết điều gì cần xem lại.",
    "intro": "Kết quả được cập nhật theo nội dung đã có. Khi thông tin được bổ sung hoặc làm rõ, mức đánh giá có thể tăng hoặc giảm.",
    "cards": [
      {
        "title": "Chưa đủ bằng chứng",
        "text": "Chưa có đủ dấu hiệu để cảnh báo rủi ro cao. Bạn vẫn cần kiểm tra thông tin; mức này chưa xác nhận cuộc trao đổi là an toàn."
      },
      {
        "title": "Cần xác minh thêm",
        "text": "Có chi tiết chưa rõ hoặc cần đối chiếu, chẳng hạn tài khoản được yêu cầu nhận lại khác tài khoản đã gửi tiền."
      },
      {
        "title": "Có dấu hiệu rủi ro cao",
        "text": "Mô hình nhận thấy dấu hiệu cần chú ý, chẳng hạn xin mã OTP hoặc vừa đổi tài khoản vừa ngăn xác minh. Cần xem lại các lượt liên quan."
      }
    ],
    "note": "Giải thích từng mức bằng một câu ngắn. Nhắc rằng kết quả có thể thay đổi khi xuất hiện thông tin mới, không nhất thiết tăng dần. Điểm 80% do mô hình trả về chưa có nghĩa là đã xác định được 80% khả năng lừa đảo ngoài thực tế. Hệ thống chưa xác minh danh tính người liên hệ."
  },
  {
    "kicker": "KIỂM TRA LẠI NỘI DUNG / 06",
    "title": "Xem đánh giá của AI\nvà đối chiếu với câu gốc.",
    "intro": "Bên cạnh mức đánh giá, ứng dụng hiển thị những câu có dấu hiệu liên quan để bạn quay lại kiểm tra trong hội thoại.",
    "flow": [
      "Đọc kết quả AI",
      "Xem câu được trích",
      "Đối chiếu với tin gốc"
    ],
    "cards": [
      {
        "title": "AI đưa ra mức đánh giá",
        "text": "Mô hình học máy xử lý nội dung và diễn biến để đưa ra điểm số cùng một trong ba mức đánh giá."
      },
      {
        "title": "Ứng dụng tìm câu liên quan",
        "text": "Một bộ xử lý riêng tìm các dấu hiệu trong câu nói và đối chiếu tài khoản theo thông tin bạn cung cấp."
      },
      {
        "title": "Hiểu đúng phần trích dẫn",
        "text": "Các câu trích giúp bạn kiểm tra nội dung. Chúng có thể khác nhận định của AI và chưa giải thích đầy đủ cách mô hình đưa ra quyết định."
      }
    ],
    "note": "Có thể nói: “Đây là nhận định của AI; còn bên dưới là những câu ứng dụng tìm được để mình kiểm tra lại.” Chỉ vào một câu trích rồi mở đúng tin nhắn gốc. Giải thích rằng phần trích xuất dùng quy tắc riêng, không ghi đè nhãn của mô hình và không phải lời giải thích đầy đủ cho mọi dự đoán."
  },
  {
    "kicker": "CÁCH ỨNG DỤNG HOẠT ĐỘNG / 07",
    "title": "Nhập hội thoại,\nphân tích và xem lại.",
    "intro": "Bạn thao tác trên trình duyệt. Bản demo hiện chạy trên máy của nhóm, xử lý hội thoại và lưu lịch sử ngay trên máy đó.",
    "flow": [
      "Nhập hoặc tải hội thoại",
      "Gửi yêu cầu phân tích",
      "AI xử lý nội dung",
      "Lưu và hiển thị kết quả"
    ],
    "cards": [
      {
        "title": "Từ thao tác đến kết quả",
        "text": "Giao diện nhận tin nhắn, bộ xử lý phía sau chạy mô hình và cơ sở dữ liệu lưu lịch sử. Bạn có thể mở lại, chỉnh sửa hoặc xuất file JSON."
      },
      {
        "title": "Lưu đúng nội dung đã phân tích",
        "text": "Mỗi kết quả đi cùng bản hội thoại đã gửi lúc đó. Nếu bạn sửa tin nhắn, ứng dụng nhắc phân tích lại để cập nhật kết quả."
      }
    ],
    "note": "Có thể nói: “Phía người dùng là màn hình nhập hội thoại. Phía sau là bộ xử lý AI và nơi lưu lịch sử.” Nếu cần nêu công nghệ: giao diện React/TypeScript, API FastAPI và dữ liệu SQLite. Bản hiện tại phục vụ một người dùng cục bộ. Minh họa bằng cách sửa một tin và chỉ ra thông báo cần phân tích lại."
  },
  {
    "kicker": "THỬ NGHIỆM VÀ HẠN CHẾ / 08",
    "title": "Kết quả thử nghiệm\nvà những điểm còn yếu.",
    "intro": "Nhóm dùng các hội thoại mô phỏng để kiểm tra mô hình. Kịch bản trình diễn và dữ liệu dùng để đánh giá được phân biệt rõ.",
    "cards": [
      {
        "title": "Kiểm tra nhiều loại lỗi",
        "text": "So sánh các mô hình và theo dõi cả ca cảnh báo nhầm, ca bỏ sót lẫn thời điểm bắt đầu cảnh báo trong cuộc trao đổi."
      },
      {
        "title": "Thử các cách viết khác nhau",
        "text": "Bản nâng cấp đã được kiểm tra trên 252 mẫu mô phỏng mới, gồm đổi cách nói, viết tắt và lỗi gõ. Các nhãn vẫn cần được người đánh giá độc lập kiểm tra."
      },
      {
        "title": "Vẫn có trường hợp hiểu sai",
        "text": "Câu không dấu, viết toàn chữ hoa hoặc đổi cách nói nhiều vẫn có thể làm mô hình dự đoán sai. Cần thêm dữ liệu thực tế để đánh giá khả năng sử dụng rộng hơn."
      }
    ],
    "note": "Nói rõ dữ liệu hiện tại là mô phỏng, nhãn do một trợ lý soạn và còn cần người đánh giá độc lập. Trong lần kiểm tra 252 mẫu mới thuộc 18 họ cách diễn đạt, macro-F1 tăng từ 0,646 lên 0,879; vẫn còn 8/98 ca chưa được nhận ở mức rủi ro cao và 3/112 ca nhãn chưa đủ bằng chứng bị báo rủi ro cao. Các biến thể có liên quan với nhau, không phải 252 quan sát độc lập. Không dùng kết quả demo hoặc các ca đã huấn luyện để khẳng định hiệu quả ngoài thực tế."
  },
  {
    "kicker": "TRÌNH DIỄN TRỰC TIẾP / 09",
    "title": "Xem kết quả thay đổi\nqua từng tin nhắn.",
    "intro": "Chọn kịch bản có sẵn hoặc tạo hội thoại mới. Thêm từng tin và phân tích để quan sát kết quả do mô hình tính trực tiếp.",
    "cards": [
      {
        "title": "Bắt đầu với người hợp tác xác minh",
        "text": "Cho xem trường hợp người gửi đồng ý kiểm tra qua ngân hàng hoặc nhắc giữ kín OTP. Quan sát xem hệ thống có cảnh báo vội hay không."
      },
      {
        "title": "Thêm yêu cầu đáng ngờ",
        "text": "Thêm việc đổi tài khoản, ngăn xác minh hoặc xin OTP. Dừng ở trước và sau tin mới để so sánh mức đánh giá."
      },
      {
        "title": "Thử sửa cách diễn đạt",
        "text": "Đổi từ ngữ hoặc sửa một tin, rồi phân tích lại. So sánh kết quả và chỉ ra cả những trường hợp mô hình còn dự đoán sai."
      }
    ],
    "note": "Dành thời gian cho hai tình huống để đối chiếu: người đồng ý xác minh và người đưa ra yêu cầu đáng ngờ. Ở mỗi bước, nói rõ đã có thêm thông tin gì và kết quả thay đổi ra sao. Có thể dùng thư viện hoặc nhập trực tiếp trong “Hội thoại mới”. Khi kết quả chưa phù hợp, trình bày đó là giới hạn hiện tại và ghi nhận để kiểm tra tiếp."
  },
  {
    "kicker": "TỔNG KẾT VÀ HƯỚNG PHÁT TRIỂN / 10",
    "title": "Những gì đã làm được\nvà hướng phát triển tiếp theo.",
    "intro": "TurnGuard giúp người dùng theo dõi đánh giá, xem lại các câu liên quan và lưu hội thoại để tiếp tục kiểm tra trước khi quyết định.",
    "cards": [
      {
        "title": "Chức năng đã có",
        "text": "Nhập và sửa hội thoại, phân tích theo từng lượt, xem câu liên quan, lưu lịch sử, nhập/xuất JSON và phát các kịch bản demo."
      },
      {
        "title": "Việc cần làm tiếp",
        "text": "Bổ sung dữ liệu thực tế được phép sử dụng, nhờ người đánh giá độc lập gán nhãn, kiểm thử với người dùng và cải thiện những nhóm câu còn yếu."
      },
      {
        "title": "Nhóm thực hiện",
        "text": "Đỗ Hồng Phúc · Nguyễn Ngọc Tôn · Phan Ngọc Quỳnh Trang"
      }
    ],
    "note": "Có thể kết thúc: “Nhóm đã có một ứng dụng chạy được để người dùng thử trực tiếp. Mục tiêu tiếp theo là kiểm chứng trên dữ liệu thực tế và cải thiện những trường hợp mô hình còn sai.” Nhấn mạnh hệ thống hỗ trợ xem xét dấu hiệu; các hướng phát triển vừa nêu là việc cần làm tiếp, chưa phải kết quả đã hoàn thành."
  }
];
export function PresentationDeck({onDemo}:{onDemo:()=>void}){
 const [index,setIndex]=useState(0),[notes,setNotes]=useState(false),[focus,setFocus]=useState(false),[error,setError]=useState('');const root=useRef<HTMLDivElement>(null);const slide=slides[index];
 useEffect(()=>{function key(e:KeyboardEvent){if((e.target as HTMLElement).closest('input,textarea,select'))return;if(['ArrowRight','PageDown'].includes(e.key)||(e.key===' '&&!(e.target as HTMLElement).closest('button'))){e.preventDefault();setIndex(i=>Math.min(slides.length-1,i+1))}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();setIndex(i=>Math.max(0,i-1))}if(e.key==='Home')setIndex(0);if(e.key==='End')setIndex(slides.length-1);if(e.key==='Escape')setFocus(false)}window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[]);
 useEffect(()=>{function change(){if(!document.fullscreenElement)setFocus(false)}document.addEventListener('fullscreenchange',change);return()=>document.removeEventListener('fullscreenchange',change)},[]);
 async function fullscreen(){setFocus(true);try{if(!document.fullscreenElement)await root.current?.requestFullscreen()}catch{setError('Trình duyệt không cho bật toàn màn hình; đang dùng chế độ trình chiếu trong cửa sổ.')}}
 return <div ref={root} className={'presentation '+(focus?'presentation-focus':'')}><header className="deck-toolbar"><div><p className="eyebrow">BÀI GIỚI THIỆU ĐỀ TÀI</p><h1>Giới thiệu TurnGuard</h1></div><div><button className="secondary compact" onClick={()=>setNotes(n=>!n)}>{notes?'Ẩn':'Hiện'} ghi chú</button><button className="secondary compact" onClick={()=>window.print()}>In / lưu PDF</button><button className="primary compact" onClick={fullscreen}>⛶ Trình chiếu</button>{focus&&<button className="secondary compact" onClick={()=>{setFocus(false);if(document.fullscreenElement)document.exitFullscreen()}}>Thoát</button>}</div></header>{error&&<p role="status">{error}</p>}
 <div className="deck-layout"><nav className="slide-thumbnails" aria-label="Các trang giới thiệu">{slides.map((s,i)=><button key={i} className={i===index?'selected':''} aria-current={i===index?'page':undefined} onClick={()=>setIndex(i)}><span>{String(i+1).padStart(2,'0')}</span><b>{s.title.replace('\n',' ')}</b></button>)}</nav><div className="deck-main"><article className={'slide-canvas slide-'+index} aria-label={'Slide '+(index+1)}><div className="slide-brand">TG<span>TURNGUARD</span><small>{String(index+1).padStart(2,'0')} / {slides.length}</small></div><p className="slide-kicker">{slide.kicker}</p><h2>{slide.title}</h2><p className="slide-intro">{slide.intro}</p>{slide.flow&&<div className="slide-flow">{slide.flow.map((step,i)=><React.Fragment key={step}>{i>0&&<span className="flow-arrow">→</span>}<div><small>{String(i+1).padStart(2,'0')}</small>{step}</div></React.Fragment>)}</div>}<div className="slide-cards">{slide.cards.map((c,i)=><section key={c.title}><span>{String(i+1).padStart(2,'0')}</span><h3>{c.title}</h3><p>{c.text}</p></section>)}</div><footer>THEO DÕI HỘI THOẠI. NHẬN BIẾT DẤU HIỆU RỦI RO.<span>BẢN THỬ NGHIỆM</span></footer></article>
 <div className="slide-controls"><button className="secondary compact" disabled={index===0} onClick={()=>setIndex(i=>i-1)}>← Trang trước</button><span>{index+1} / {slides.length} · Phím ← → để chuyển</span><button className="secondary compact" disabled={index===slides.length-1} onClick={()=>setIndex(i=>i+1)}>Trang sau →</button><button className="primary compact" onClick={()=>{if(document.fullscreenElement)document.exitFullscreen();onDemo()}}>Mở thư viện demo ↗</button></div>{notes&&<aside className="speaker-notes"><b>Gợi ý thuyết trình · trang {index+1}</b><p>{slide.note}</p></aside>}</div></div>
 <div className="print-slides">{slides.map((s,i)=><article key={s.kicker}><p>TurnGuard · {i+1}/{slides.length}</p><h1>{s.title}</h1><p>{s.intro}</p>{s.flow&&<p>{s.flow.join(' → ')}</p>}{s.cards.map(c=><section key={c.title}><h2>{c.title}</h2><p>{c.text}</p></section>)}</article>)}</div></div>
}
