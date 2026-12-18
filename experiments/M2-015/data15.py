from audit import *
B=Path('../M2-015');U=Path('../M2-014');T=Path('../M2-013')
eps=read('audit/inventory.json')['episodes'];old=read('audit/stages.json')
edges=collections.defaultdict(list)
for v in csv.DictReader(open('audit/edges.csv',encoding='utf-8-sig')):edges[v['episode']].append(v)
def src(n):
 r=lines(R/n/'sync.jsonl')
 q=np.array([np.degrees(x['state']['q']) if x['paired_index']!=None else [np.nan]*6 for x in r])
 xyz=np.array([x['state']['xyz_mm'] if x['paired_index']!=None else [np.nan]*3 for x in r])
 return q,xyz
if __name__=='__main__':
 for e in eps:
  n=e['ep'];q,x=src(n);j=q[:,-1];a=old[n];_,c,l,m,h,_=a['slots'];p=a['p']
  def event(i):return ''.join('x' if np.isnan(v) else str(min(9,round(v/10))) for v in j[i-8:i+9])
  print(n[-2:],c,p,l,h,a['end'],len(q)-h,event(c),event(h),a['windows'][4],edges[n][h-1]['reasons'])
