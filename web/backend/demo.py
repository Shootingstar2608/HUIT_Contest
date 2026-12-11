"""Synthetic demo fixtures, isolated from evaluation holdouts and user storage."""
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, StrictInt, ConfigDict
from .contracts import ConversationInput

@lru_cache(maxsize=1)
def catalog():
    rows=json.loads(Path(__file__).with_name('demo_catalog.json').read_text())
    for row in rows:ConversationInput.model_validate(row['conversation'])
    return {row['id']:row for row in rows}

def item(identifier):
    row=catalog().get(identifier)
    if row is None:raise HTTPException(404,'Không tìm thấy kịch bản demo')
    return row

class ReplayInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    turn:StrictInt=Field(ge=1,le=256)

@lru_cache(maxsize=1)
def archive():
    buffer=BytesIO()
    with ZipFile(buffer,'w',ZIP_DEFLATED) as z:
        for row in catalog().values():z.writestr(row['id']+'.json',json.dumps(row['conversation'],ensure_ascii=False,indent=2))
        z.writestr('CATALOG.json',json.dumps(summaries(),ensure_ascii=False,indent=2))
        z.writestr('README.txt','Synthetic training and known development diagnostics only. No held-out test data. Each demo-*.json can be imported separately. Outputs are computed live, never scripted.\n')
    return buffer.getvalue()

def summaries():
    return [{**{k:v for k,v in r.items() if k!='conversation'},'turns':len(r['conversation']['messages'])} for r in catalog().values()]

router=APIRouter(prefix='/api/demo',tags=['demo'])
@router.get('/catalog')
def list_demos():return summaries()
@router.get('/download')
def download_all():return Response(archive(),media_type='application/zip',headers={'Content-Disposition':'attachment; filename="TurnGuard_Demo_Conversations.zip"'})
@router.get('/{identifier}')
def detail(identifier:str):
    row=item(identifier)
    return {**row,'turns':len(row['conversation']['messages'])}
@router.get('/{identifier}/download')
def download(identifier:str):return JSONResponse(item(identifier)['conversation'],headers={'Content-Disposition':f'attachment; filename="{item(identifier)["id"]}.json"'})
@router.post('/{identifier}/replay')
def replay(identifier:str,payload:ReplayInput,request:Request):
    c=item(identifier)['conversation']
    if payload.turn>len(c['messages']):raise HTTPException(422,'Lượt vượt số tin nhắn của kịch bản')
    samples=[]
    for turn in range(1,payload.turn+1):
        samples.append({'history':[{'turn_id':i,**m} for i,m in enumerate(c['messages'][:turn],1)],'transaction_events':[e for e in c['transaction_events'] if e['available_at_turn']<=turn]})
    outputs=request.app.state.jobs.predict_demo(samples)
    return {'turn':payload.turn,'current':outputs[-1],'timeline':[{'turn':i,'label':o['label'],'probabilities':o['probabilities']} for i,o in enumerate(outputs,1)]}
