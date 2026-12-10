# Builds analysis/model_clusters/model_clusters.html from the repo's history CSVs.
# Run from the repo root:  python3 analysis/model_clusters/build.py
import pandas as pd, numpy as np, json, re, os, warnings; warnings.filterwarnings('ignore')
HERE=os.path.dirname(os.path.abspath(__file__))
T=pd.read_csv('team_projection_history.csv'); t=T[T.date>='2026-10-27'].copy()
ORD=['tr','espn','crafted','vegas','dnt','opta','darko','br','cbs']
NM={'tr':'TeamRankings','espn':'ESPN BPI','crafted':'Crafted','opta':'Opta','darko':'DARKO','br':'Bball-Ref','vegas':'Vegas','dnt':'DNT','cbs':'CBS'}
CL={'tr':0,'espn':0,'crafted':0,'vegas':0,'opta':1,'darko':1,'br':1,'cbs':1,'dnt':2}
q=open('index.qmd').read()
dr=pd.DataFrame(re.findall(r'"([A-Za-z0-9 .]+?)",\s+"(Eristeo|Brian|Adam)",\s+"([A-Z]{3})",\s+"([WL])"',q),columns=['team','player','abbr','pick'])
def mad(df): return [[round(float((df[a]-df[b]).abs().mean()),2) for b in ORD] for a in ORD]
latest=t.date.max(); last=t[t.date==latest]
D_last=mad(last); D_all=mad(t)
tt=t.sort_values(['team','date']); ch=tt.groupby('team')[ORD].diff().dropna()
C=ch.corr().loc[ORD,ORD].round(2).values.tolist()
M=np.array(D_last); n=len(M); J=np.eye(n)-1/n; B=-0.5*J@(M**2)@J; w,v=np.linalg.eigh(B); idx=w.argsort()[::-1]
xy=(v[:,idx[:2]]*np.sqrt(w[idx[:2]])).round(3).tolist(); var=(w[idx[:2]]/w[w>0].sum()).round(3).tolist()
cons=last[ORD].mean(1)
slope={s:round(float(np.polyfit(cons,last[s],1)[0]),3) for s in ORD}
ls=last.merge(dr,on='team'); ls['cons']=ls[ORD].mean(1)
teams=[{'team':r.team,'abbr':r.abbr,'player':r.player,'pick':r.pick,'wins':int(r.wins),'losses':int(r.losses),'cons':round(r.cons,1),'v':{s:round(float(getattr(r,s)),1) for s in ORD}} for r in ls.sort_values('cons',ascending=False).itertuples()]
G0=['tr','espn','crafted','vegas'];G1=['opta','darko','br','cbs']
def avgpair(df,A,B): return float(np.mean([(df[a]-df[b]).abs().mean() for a in A for b in B if a!=b]))
ot=[]
for d,g in t.groupby('date'):
    if g[ORD].isna().any().any(): continue
    ot.append({'d':d,'w0':round(avgpair(g,G0,G0),2),'w1':round(avgpair(g,G1,G1),2),'b':round(avgpair(g,G0,G1),2),'all':round(avgpair(g,ORD,ORD),2),'vb':round(float((g.vegas-g.br).abs().mean()),2)})
sh=pd.read_csv('standings_history.csv'); sh=sh[sh.date>='2026-10-27']
cmap={'tr':'team_rankings','espn':'espn_bpi','crafted':'crafted','opta':'opta','darko':'darko','br':'basketball_reference','vegas':'vegas_consensus','dnt':'dnt','cbs':'cbs_sports'}
pl={}
for p,g in sh.sort_values('date').groupby('player'):
    pl[p]={'d':g.date.tolist(),'c0':g[[cmap[s] for s in G0]].mean(1).round(1).tolist(),'c1':g[[cmap[s] for s in G1]].mean(1).round(1).tolist(),
           'c2':g[[cmap[s] for s in ORD]].mean(1).round(1).tolist(),'act':g.actual_skins.tolist()}
ls['gap']=np.where(ls.pick=='W',1,-1)*(ls[G0].mean(1)-ls[G1].mean(1))
ls['lean']=np.where(ls.pick=='W',1,-1)*(ls.cons-41)
contrib=[{'team':r.team,'abbr':r.abbr,'player':r.player,'pick':r.pick,'gap':round(r.gap,2),'lean':round(r.lean,1)} for r in ls.itertuples()]
out=dict(order=ORD,names=NM,cl=CL,latest=latest,D_last=D_last,D_all=D_all,C=C,xy=xy,var=var,slope=slope,teams=teams,ot=ot,pl=pl,contrib=contrib)
print(var, slope)
print({p:round(sum(c['gap'] for c in contrib if c['player']==p),1) for p in pl}, {p:round(sum(c['lean'] for c in contrib if c['player']==p),1) for p in pl})
print(ot[0],ot[-1],len(ot))
print({p:(v['c0'][-1],v['c1'][-1],v['c2'][-1]) for p,v in pl.items()})
# --- additions: stretch-removed distance, weekly corr, lag, calibration ---
res=pd.DataFrame({s: last[s]-np.polyval(np.polyfit(cons,last[s],1),cons) for s in ORD})
D_res=[[round(float((res[a]-res[b]).abs().mean()),2) for b in ORD] for a in ORD]
C7=t.sort_values(['team','date']).groupby('team')[ORD].diff(7).dropna().corr().loc[ORD,ORD].round(2).values.tolist()
chd=t.sort_values(['team','date']).groupby('team')[ORD].diff(); chd['team']=t.sort_values(['team','date']).team.values
lag={}
for s in ORD:
    o=chd[[x for x in ORD if x!=s]].mean(1); r=[]
    for L in (0,1):
        sh=chd.groupby('team')[s].shift(-L); m=pd.concat([o,sh],axis=1).dropna(); r.append(round(float(m.corr().iloc[0,1]),2))
    lag[s]=r
TT=T.sort_values(['team','date']); lastT=TT[TT.date==TT.date.max()].set_index('team')
cal={}
for d0 in ['2026-10-27','2026-11-10']:
    a=TT[TT.date==d0].set_index('team'); g0=a.wins+a.losses; gN=lastT.wins+lastT.losses; ng=gN-g0; act=(lastT.wins-a.wins)/ng
    cal[d0]={}
    for s in ORD:
        m=pd.DataFrame({'p':(a[s]-a.wins)/(82-g0),'a':act,'n':ng}).dropna()
        b=float(np.polyfit(m.p,m.a,1)[0]); rng=np.random.default_rng(0); bs=[]
        for _ in range(2000):
            i=rng.integers(0,len(m),len(m)); bs.append(np.polyfit(m.p.values[i],m.a.values[i],1)[0])
        cal[d0][s]=dict(b=round(b,2),lo=round(float(np.percentile(bs,5)),2),hi=round(float(np.percentile(bs,95)),2),mae=round(float(((m.p-m.a).abs()*m.n).mean()),2),g=round(float(m.n.mean()),1))
# clustering stability (average linkage, k=4) across days
from itertools import combinations
from collections import Counter
def clus(df,k=4):
    Dm=np.array([[(df[a]-df[b]).abs().mean() for b in ORD] for a in ORD]); grp=[[i] for i in range(9)]
    while len(grp)>k:
        best=min(((np.mean([Dm[x][y] for x in grp[i] for y in grp[j]]),i,j) for i,j in combinations(range(len(grp)),2)))
        _,i,j=best; grp[i]+=grp[j]; del grp[j]
    return [sorted(ORD[x] for x in g) for g in grp]
same=Counter()
fd=[d for d,g in t.groupby('date') if not g[ORD].isna().any().any()]
for d in fd:
    cs=clus(t[t.date==d])
    for a,b in combinations(ORD,2):
        same[(a,b)]+=any(a in c and b in c for c in cs)
co=[[1.0 if a==b else round(same[tuple(sorted((a,b),key=ORD.index))]/len(fd),2) for b in ORD] for a in ORD]
out.update(D_res=D_res,C7=C7,lag=lag,cal=cal,co=co,ndays=len(fd))
tpl=open(os.path.join(HERE,'template.html')).read()
open(os.path.join(HERE,'model_clusters.html'),'w').write(tpl.replace('__DATA__',json.dumps(out)))
print('wrote',os.path.join(HERE,'model_clusters.html'))
print('lag',lag); print('cal27',{s:(v['b'],v['lo'],v['hi'],v['mae']) for s,v in cal['2026-10-27'].items()})
print('co',pd.DataFrame(co,index=ORD,columns=ORD))
