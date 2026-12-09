import json, sys
r=sys.argv[1]; P=json.loads(open(sys.argv[2]).read())
c=json.load(open(f'{r}/cfg.json'))
def blk(a): 
  for i,(x,y) in enumerate(c['keep']):
    if x-0.6<=a<=y+0.3: return i
  raise SystemExit(f'no block {a}')
c['pieces']=[[a,b,blk(a)] for a,b in P]; print(r, round(sum(b-a for a,b in P),1))
json.dump(c,open(f'{r}/cfg.json','w'),ensure_ascii=False,indent=1)
