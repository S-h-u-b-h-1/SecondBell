"""Signed ConversationRelay transport. Test fixture uses an injected verifier; production uses Twilio SDK."""
import os,re,asyncio
from fastapi import FastAPI,Request,Response,WebSocket,WebSocketDisconnect
from core import Session
from xml.etree.ElementTree import Element,SubElement,tostring
from json import JSONDecodeError

def create_app(host,validator):
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',host):
        raise ValueError('Expected a public domain name')
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.get('/health')
    async def health():
        return {'status':'ready','mode':'synthetic inventory','outbound_calls':False}
    @app.post('/inbound')
    async def inbound(request:Request):
        if request.url.query or not request.headers.get('x-twilio-signature'):
            return Response(status_code=403)
        if 'application/x-www-form-urlencoded' not in request.headers.get('content-type',''):
            return Response(status_code=415)
        form=await request.form()
        if not validator.validate('https://'+host+'/inbound',form,request.headers['x-twilio-signature']):
            return Response(status_code=403)
        root=Element('Response')
        SubElement(SubElement(root,'Connect'),'ConversationRelay',
                   url='wss://'+host+'/talk',
                   welcomeGreeting='Second Bell. This is a campus demo. Please give just the missing item and place. No personal details.')
        return Response(tostring(root,encoding='unicode'),media_type='application/xml')
    @app.websocket('/talk')
    async def talk(ws:WebSocket):
        sig=ws.headers.get('x-twilio-signature','')
        if ws.url.query or not sig or not any(validator.validate(s+host+'/talk',{},sig) for s in ('https://','wss://')):
            await ws.close(code=1008);return
        await ws.accept()
        session=Session();setup=False
        try:
            for _ in range(80):
                raw=await asyncio.wait_for(ws.receive_text(),timeout=120)
                if len(raw)>8192:
                    await ws.close(code=1009);return
                import json
                event=json.loads(raw)
                if not isinstance(event,dict):raise ValueError('event')
                typ=event.get('type')
                if not setup:
                    if typ!='setup' or not isinstance(event.get('callSid'),str) or not re.fullmatch(r'CA[0-9a-fA-F]{32}',event['callSid']):
                        await ws.close(code=1008);return
                    setup=True;continue
                if typ=='setup':
                    await ws.close(code=1008);return
                if typ=='error':
                    session=Session()
                    await ws.close(code=1011);return
                reply=session.message(event)
                if reply:await ws.send_json(reply)
            await ws.close(code=1000)
        except WebSocketDisconnect:return
        except (ValueError,JSONDecodeError):
            await ws.close(code=1003)
        except asyncio.TimeoutError:
            await ws.close(code=1000)
    return app

def from_environment():
    from twilio.request_validator import RequestValidator
    return create_app(os.environ['PUBLIC_HOST'],RequestValidator(os.environ['TWILIO_AUTH_TOKEN']))
