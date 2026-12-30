"""Second Bell • fictional campus lost-and-found rehearsal. No personal data or persistence."""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from collections import Counter
DATA={
 'calculator':['a scientific calculator','my calculator is missing','a pocket calculator','the maths calculator'],
 'charger':['a phone charging cable','my charger','a laptop charger','charger adapter'],
 'bottle':['a water bottle','my steel flask','a missing bottle','drinking bottle'],
 'umbrella':['my umbrella','a folding umbrella','rain umbrella','an umbrella']}
PLACE={'library':['in the library','library','reading room'],'canteen':['canteen','cafeteria','dining hall'],'lab':['computer lab','the lab','coding lab']}
def model(data):
 pairs=[(k,s) for k,l in data.items() for s in l]
 vec=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5))
 m=vec.fit_transform([x[1] for x in pairs])
 def predict(s):
  scores=cosine_similarity(vec.transform([s]),m)[0]
  by={k:max(v for v,(kk,_) in zip(scores,pairs) if k==kk) for k in data}
  a,b=sorted(by,key=by.get,reverse=True)[:2]
  return a if by[a]>.35 and by[a]-by[b]>.12 else None
 return predict
item,location=model(DATA),model(PLACE)
stock=Counter({('charger','library'):2,('bottle','lab'):1,('calculator','library'):1,('umbrella','canteen'):1})
class Session:
 def __init__(self):
  self.object=self.place=None;self.confirm=False
 def step(self,words):
  q=words.strip().lower()
  if len(q)>250 or re.search(r'\d|@|password|pin code|credit card|my name|call me|email|i live|student id|phone number|my address|send it to|contact me',q):
   self.__init__()
   return 'Please leave out personal details. I only need an item type and a campus location.'
  if re.search(r'\b(cancel|restart|reset)\b',q):
   self.__init__();return 'Cleared. What did you lose?'
  if self.confirm and q in ('yes','correct','yes please','that is right','right'):
   count=stock[(self.object,self.place)]
   self.__init__()
   return (['No matching record in the demo. Check with the staffed campus desk.',
           'One possible record. Visit the campus desk with proof of ownership.'][count] if count<2 else 'Multiple possible matches. The campus desk must verify ownership. No item has been reserved.')
  if q in ('no','incorrect','wrong'):
   self.__init__();return 'Let us correct that. What item and location should I check?'
  if re.search(r"\b(not|instead of|or|wrong|neither|isn't|don't|except|no)\b",q):
   self.__init__()
   return 'Please repeat only the correct item and location.'
  if re.search(r'\b(wallet|keys?|passport|watch|purse|bag|cash|headphones?|glasses|medicine|card|pens?)\b',q):
   self.__init__()
   return 'I cannot check that category. Please ask the staffed campus desk.'
  kinds=[r'charger|charging cable|adapter',r'bottle|flask',r'umbrella',r'calculator']
  places=[r'library|reading room',r'canteen|cafeteria|dining hall',r'\blab\b']
  if any(sum(bool(re.search(rx,q)) for rx in group)>1 for group in [kinds,places]):
   self.__init__()
   self.confirm=False;return 'Please repeat only the correct item and location.'
  obj,place=item(q),location(q)
  if not obj and not place:
   self.__init__()
   return 'What did you lose? Please give one supported item and one location.'
  if obj:self.object=obj
  if place:self.place=place
  if not self.object:return 'What did you lose? I can check chargers, bottles, umbrellas and calculators.'
  if not self.place:return 'Was that in the library, the lab, or the canteen?'
  self.confirm=True
  return f'Did you say {self.object} in the {self.place}? Say yes, or correct the item or location.'
 def message(self,event):
  if not isinstance(event,dict):return
  if event.get('type') in ('interrupt','error','dtmf'):
   self.__init__()
   return
  if event.get('type')!='prompt' or event.get('last') is not True:return
  words=event.get('voicePrompt')
  if not isinstance(words,str):
   self.__init__();return {'type':'text','token':'Please repeat only the item and place.','last':True}
  return {'type':'text','token':self.step(words),'last':True,'interruptible':True}
