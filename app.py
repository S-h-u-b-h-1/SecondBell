"""Run behind an HTTPS and WebSocket proxy. No outbound calls."""
import os,re
from fastapi import FastAPI,Request,Response,WebSocket,WebSocketDisconnect
from twilio.request_validator import RequestValidator
from core import Session
app=FastAPI(docs_url=None,redoc_url=None)
host=os.environ['PUBLIC_HOST']
if not re.fullmatch(r'[a-zA-Z0-9.-]+',host):raise ValueError('Expected a domain name')
validator=RequestValidator(os.environ['TWILIO_AUTH_TOKEN'])
@app.post('/inbound')
async def inbound(request:Request):
 if request.url.query or not validator.validate('https://'+host+'/inbound',await request.form(),request.headers.get('x-twilio-signature','')):
  return Response(status_code=403)
 return Response(f'<Response><Connect><ConversationRelay url="wss://{host}/talk" welcomeGreeting="Second Bell. This is a campus demo. Please give just the missing item and place. No personal details." /></Connect></Response>',media_type='application/xml')
@app.websocket('/talk')
async def talk(ws:WebSocket):
 signature=ws.headers.get('x-twilio-signature','')
 if ws.url.query or not any(validator.validate(s+host+'/talk',{},signature) for s in ('https://','wss://')):
  await ws.close(code=1008);return
 await ws.accept();session=Session()
 try:
  for _ in range(50):
   event=await ws.receive_json()
   if not isinstance(event,dict):break
   reply=session.message(event)
   if reply:await ws.send_json(reply)
  await ws.close()
 except WebSocketDisconnect:return
