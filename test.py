from core import Session
s=Session()
assert s.message({'type':'interrupt'}) is None
assert s.message({'type':'prompt','voicePrompt':'yes','last':False}) is None
assert 'personal' in s.step('my number is 12345')
assert 'charger in the library' in s.step('my charger in the library')
assert 'Multiple' in s.step('yes')
assert 'What' in s.step('yes')
assert 'calculator in the library' in s.step('calculator in the library')
assert 'calculator in the lab' in s.step('computer lab')
assert 'No matching' in s.step('yes')
assert 'Was that' in s.step('umbrella') and s.object=='umbrella'
assert 'canteen' in s.step('canteen')
assert 'One possible' in s.message({'type':'prompt','voicePrompt':'correct','last':True})['token']
assert 'correct' in s.step('bottle or charger')
assert 'Cleared' in s.step('reset')
print('13 local dialogue checks passed')

for challenge in ('no not library','a wallet','phone 9 8 7 6','charger and umbrella','library and lab','I lost my keys','my email','patio','password','x'*251):
 s.step('calculator in the library')
 s.step(challenge)
 assert not s.confirm and 'possible' not in s.step('yes'),challenge
s.step('umbrella in the canteen')
s.message({'type':'interrupt'})
assert not s.confirm and 'possible' not in s.step('yes')
assert Session().step('yes').startswith('What')
print('12 stale confirmation, privacy and isolation checks passed')
