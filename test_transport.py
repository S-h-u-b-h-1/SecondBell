"""ASGI HTTP and WebSocket transport tests. Injected signature checker, never production credentials."""
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from xml.etree.ElementTree import fromstring
from app import create_app
import hashlib,hmac,base64
HOST='secondbell.example'
SECRET=b'synthetic only'
def signature(url,params):
    raw=url+''.join(k+str(params[k]) for k in sorted(params))
    return base64.b64encode(hmac.new(SECRET,raw.encode(),hashlib.sha1).digest()).decode()
class FixtureValidator:
    def validate(self,url,params,value):
        return hmac.compare_digest(signature(url,params),value)
client=TestClient(create_app(HOST,FixtureValidator()))
payload={'CallSid':'CA'+'1'*32}
def header(path,params={}):return {'x-twilio-signature':signature('https://'+HOST+path,params)}
def final(ws,utterance):
    ws.send_json({'type':'prompt','last':True,'voicePrompt':utterance})
    return ws.receive_json()['token']
assert client.get('/health').json()['outbound_calls']==False
assert client.post('/inbound',data=payload).status_code==403
assert client.post('/inbound',data=payload,headers=header('/inbound',{'CallSid':'altered'})).status_code==403
assert client.post('/inbound?extra=1',data=payload,headers=header('/inbound',payload)).status_code==403
r=client.post('/inbound',data=payload,headers=header('/inbound',payload));assert r.status_code==200
assert fromstring(r.text).find('./Connect/ConversationRelay').get('url')=='wss://'+HOST+'/talk'
def closed(path,headers={},initial=None,code=1008):
    try:
        with client.websocket_connect(path,headers=headers) as ws:
            if initial is not None:ws.send_json(initial)
            ws.receive_json()
    except WebSocketDisconnect as e:
        assert e.code==code,(e.code,code)
    else:raise AssertionError('expected policy close')
closed('/talk');closed('/talk?x=1',header('/talk'))
closed('/talk',header('/talk'),{'type':'prompt','voicePrompt':'yes','last':True})
setup={'type':'setup','callSid':'CA'+'1'*32}
with client.websocket_connect('/talk',headers=header('/talk')) as ws:
    ws.send_json(setup);assert 'charger in the library' in final(ws,'charger in library')
    ws.send_json({'type':'interrupt'})
    assert 'Where' in (answer:=final(ws,'charger')) or 'Was that' in answer,answer
    assert 'possible' not in final(ws,'yes').lower()
    assert 'calculator in the library' in final(ws,'calculator in library')
    ws.send_json({'type':'prompt','last':False,'voicePrompt':'yes'})
    assert 'One possible' in final(ws,'yes')
    assert 'possible' not in final(ws,'yes').lower()
    assert 'personal details' in final(ws,'charger in library my phone number is nine eight')
with client.websocket_connect('/talk',headers=header('/talk')) as ws:
    ws.send_json(setup);assert 'possible' not in final(ws,'yes').lower()
    ws.send_json(setup)
    try:ws.receive_json()
    except WebSocketDisconnect as e:assert e.code==1008
    else:raise AssertionError('duplicate setup accepted')
print('PASS: signed fixture HTTP webhook, valid TwiML, unsigned/tampered/query rejection, setup enforcement, final-only prompts, correction after interruption, privacy and per-call isolation (ASGI test client).')
