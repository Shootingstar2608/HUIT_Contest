from typing import Optional

from fastapi import APIRouter, Query, Response
from fastapi.responses import JSONResponse

from app import repository as repo
from app.schemas_workspace import (
    BulkMessages,
    ConversationCreate,
    ConversationDetail,
    ConversationPatch,
    ConversationSummary,
    FactIn,
    MessageIn,
    MessagePatch,
)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSummary])
def list_conversations(q: Optional[str] = Query(default=None, max_length=120)):
    return repo.list_conversations(q)


@router.post("", response_model=ConversationDetail, status_code=201)
def create_conversation(body: ConversationCreate):
    return repo.get_conversation(repo.create_conversation(body.title, body.messages, body.facts))


@router.get("/{cid}", response_model=ConversationDetail)
def get_conversation(cid: str):
    return repo.get_conversation(cid)


@router.patch("/{cid}", response_model=ConversationDetail)
def rename_conversation(cid: str, body: ConversationPatch):
    repo.rename_conversation(cid, body.title)
    return repo.get_conversation(cid)


@router.delete("/{cid}", status_code=204)
def delete_conversation(cid: str):
    repo.delete_conversation(cid)
    return Response(status_code=204)


@router.get("/{cid}/export")
def export_conversation(cid: str):
    data = repo.export_conversation(cid)
    return JSONResponse(data, headers={"Content-Disposition": f'attachment; filename="turnguard-{cid}.json"'})


# ---- tin nhắn (mỗi thay đổi tạo revision mới) ---------------------------------
@router.post("/{cid}/messages", response_model=ConversationDetail, status_code=201)
def add_message(cid: str, body: MessageIn, position: Optional[int] = Query(default=None, ge=1)):
    repo.add_message(cid, body, position)
    return repo.get_conversation(cid)


@router.post("/{cid}/messages/bulk", response_model=ConversationDetail)
def bulk_messages(cid: str, body: BulkMessages):
    repo.bulk_messages(cid, body.messages, body.mode)
    return repo.get_conversation(cid)


@router.patch("/{cid}/messages/{mid}", response_model=ConversationDetail)
def update_message(cid: str, mid: str, body: MessagePatch):
    repo.update_message(cid, mid, body.speaker, body.text)
    return repo.get_conversation(cid)


@router.delete("/{cid}/messages/{mid}", response_model=ConversationDetail)
def delete_message(cid: str, mid: str):
    repo.delete_message(cid, mid)
    return repo.get_conversation(cid)


# ---- thông tin bổ sung (nguồn: người dùng cung cấp) -------------------------------
@router.post("/{cid}/facts", response_model=ConversationDetail)
def set_fact(cid: str, body: FactIn):
    repo.set_fact(cid, body)
    return repo.get_conversation(cid)


@router.delete("/{cid}/facts/{fid}", response_model=ConversationDetail)
def delete_fact(cid: str, fid: str):
    repo.delete_fact(cid, fid)
    return repo.get_conversation(cid)
