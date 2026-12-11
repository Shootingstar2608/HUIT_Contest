"""HTTP input contracts; annotations never enter model observations."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,StrictInt,field_validator,model_validator
from turnguard.model_b_service import validate_observation,MAX_TURNS,MAX_MESSAGE_CHARS

class Contract(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)

class Message(Contract):
    speaker:Literal['user','other']
    text:str=Field(min_length=1,max_length=MAX_MESSAGE_CHARS)

class Fact(Contract):
    available_at_turn:StrictInt=Field(ge=1,le=MAX_TURNS)
    sender_account:str=Field(min_length=1,max_length=128)
    source:str=Field(default='user_input',min_length=1,max_length=128)

class ConversationInput(Contract):
    title:str=Field(default='Hội thoại mới',min_length=1,max_length=120)
    messages:list[Message]=Field(default_factory=list,max_length=MAX_TURNS)
    transaction_events:list[Fact]=Field(default_factory=list,max_length=MAX_TURNS)

    @model_validator(mode='after')
    def valid_timeline(self):
        if self.messages:
            validate_observation(self.observation())
        if any(f.available_at_turn>len(self.messages) for f in self.transaction_events):
            raise ValueError('Thông tin tài khoản phải gắn với một lượt đã có')
        return self

    def observation(self):
        return dict(history=[dict(turn_id=i,**m.model_dump()) for i,m in enumerate(self.messages,1)],transaction_events=[f.model_dump() for f in self.transaction_events])

class ReplaceInput(ConversationInput):
    expected_revision:StrictInt=Field(ge=1)

class Revision(Contract):
    expected_revision:StrictInt=Field(ge=1)

class Rename(Revision):
    title:str=Field(min_length=1,max_length=120)

class AddMessage(Message):
    expected_revision:StrictInt=Field(ge=1)

class AddFact(Fact):
    expected_revision:StrictInt=Field(ge=1)

class PasteInput(Contract):
    text:str=Field(min_length=1,max_length=180000)


def parse_transcript(text):
    """Explicit role tags only: never guess who requested a sensitive action."""
    import json,re
    stripped=text.strip()
    if stripped.startswith(('{','[')):
        try:value=json.loads(stripped)
        except json.JSONDecodeError as e:raise ValueError(f'JSON không hợp lệ tại dòng {e.lineno}, cột {e.colno}') from e
        if isinstance(value,list):value={'messages':value}
        if not isinstance(value,dict):raise ValueError('JSON phải là object hoặc danh sách tin nhắn')
        # Accept the application export and the model's observation format.
        if 'conversation' in value:value=value['conversation']
        messages=value.get('messages',value.get('history',[]))
        if not isinstance(messages,list):raise ValueError('messages phải là danh sách')
        if not messages:raise ValueError('JSON chưa có tin nhắn')
        clean=[]
        for i,m in enumerate(messages,1):
            if not isinstance(m,dict):raise ValueError(f'Tin {i} phải là object')
            clean.append({'speaker':m.get('speaker'),'text':m.get('text')})
        return ConversationInput(title=value.get('title','Hội thoại được nhập'),messages=clean,transaction_events=value.get('transaction_events',[]))
    roles={'user':'user','tôi':'user','toi':'user','bạn':'user','ban':'user','other':'other','đối phương':'other','doi phuong':'other','người liên hệ':'other'}
    rows=[];errors=[]
    for line_no,line in enumerate(text.splitlines(),1):
        if not line.strip():continue
        match=re.match(r'^\s*([^:：]+)[:：]\s*(.*)$',line)
        if match and match.group(1).strip().lower() in roles:
            rows.append(dict(speaker=roles[match.group(1).strip().lower()],text=match.group(2).strip()))
        elif line[:1].isspace() and rows:
            rows[-1]['text']+='\n'+line.strip()
        else:errors.append(f'Dòng {line_no}: thêm vai “Tôi:” hoặc “Đối phương:” ở đầu dòng')
    if errors:raise ValueError('; '.join(errors[:8]))
    if not rows:raise ValueError('Chưa tìm thấy tin nhắn')
    return ConversationInput(title='Hội thoại được nhập',messages=rows)
