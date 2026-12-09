import sys, json, numpy as np
r=sys.argv[1]; t,db=np.load(f'{r}/db.npy');ref=np.percentile(db,95)
for s in sys.argv[2:]:
  a,b=map(float,s.split(':'));i=np.searchsorted(t,a);j=np.searchsorted(t,b)
  print(f'{a}:',' '.join(f'{x-ref:.0f}' for x in db[i:j:2]))
