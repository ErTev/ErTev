#!/usr/bin/env python3
"""Generate bilingual portfolio statistics. No third-party dependencies."""
import datetime as dt
import html,json,os,sys,urllib.request
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
USER='ErTev'
COLORS=['#60a5fa','#fb923c','#a78bfa','#fbbf24','#94a3b8','#f472b6','#facc15','#2dd4bf']
def esc(s):return html.escape(str(s))
def render(data):
 def t(x,y,s,size=18,color='#e2e8f0',weight=500,anchor='start'):
  return f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{esc(s)}</text>'
 def rect(x,y,w,h,stroke='#334155',fill='#111827',r=12):
  return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" />'
 def pair(x,y,tr,en,size=18,color='#e2e8f0',anchor='start',weight=600):
  return t(x,y,tr,size,color,weight,anchor)+t(x,y+size+5,en,size,color,weight,anchor)
 s=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="570" viewBox="0 0 1100 570" role="img" aria-label="GitHub statistics, Turkish and English">', '<defs><linearGradient id="a"><stop stop-color="#10b981"/><stop offset="1" stop-color="#06b6d4"/></linearGradient><linearGradient id="b"><stop stop-color="#8b5cf6"/><stop offset="1" stop-color="#ec4899"/></linearGradient></defs>']
 s.extend([rect(1,1,541,351),rect(558,1,541,351),rect(1,366,1098,202)])
 s.extend(['<path d="M13 2 H530" stroke="url(#a)" stroke-width="4"/>','<path d="M570 2 H1087" stroke="url(#b)" stroke-width="4"/>'])
 s.append(pair(25,30,'Genel Bakış','Overview',21,'#6ee7b7',weight=700))
 s.append(pair(582,30,'Diller','Languages',21,'#d8b4fe',weight=700))
 labels=[('Toplam Yıldız','Total Stars','stars'),('Commit (Son 12 Ay)','Commits (Last 12 Months)','commits'),('Toplam PR','Total Pull Requests','prs'),('Toplam Issue','Total Issues','issues'),('Diğer Depolara Katkı','Other Repositories Contributed To','other')]
 for i,(tr,en,key) in enumerate(labels):
  y=91+i*50
  s.append(pair(25,y,tr,en,16,weight=500))
  s.append(t(510,y+11,data[key],24,COLORS[i],700,'end'))
  if i<4:s.append(f'<path d="M25 {y+30} H515" stroke="#243245"/>')
 langs=data['languages'][:8]
 left=582
 for i,(name,pct) in enumerate(langs):
  w=round(490*float(pct)/max(1,sum(float(v) for _,v in langs)),2)
  s.append(f'<rect x="{left}" y="81" width="{w}" height="12" fill="{COLORS[i]}"/>');left+=w
 for i,(name,pct) in enumerate(langs):
  col=i//4;row=i%4;x=582+col*245;y=132+row*43
  s.append(f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{COLORS[i]}"/>')
  s.append(t(x+17,y,name,16));s.append(t(x+220,y,f'{pct:.2f}%',16,'#a5f3fc',600,'end'))
 s.append(pair(582,314,'Dil oranı: kod baytları','Language share: code bytes',13,'#94a3b8',weight=500))
 s.append(pair(550,393,'Katkı Serisi','Contribution Streak',20,'#67e8f9','middle',700))
 for i,(tr,en,key,col) in enumerate([('Toplam Katkı','Total Contributions','total','#c084fc'),('Güncel Seri','Current Streak','current','#22d3ee'),('En Uzun Seri','Longest Streak','longest','#34d399')]):
  x=183+367*i
  s.append(t(x,467,data[key],36,col,700,'middle'))
  s.append(pair(x,493,tr,en,17,'#e2e8f0','middle',600))
  if i<2:s.append(f'<path d="M{366+367*i} 442 V525" stroke="#334155"/>')
 s.append(t(550,551,'Güncelleme / Updated: '+data['date'],14,'#94a3b8',500,'middle'))
 s.append('</svg>')
 return ''.join(s)
def light_theme(svg):
 replacements={
  '#111827':'#f8fafc','#334155':'#cbd5e1','#243245':'#e2e8f0',
  '#e2e8f0':'#1e293b','#6ee7b7':'#047857','#d8b4fe':'#6d28d9',
  '#a5f3fc':'#0369a1','#94a3b8':'#475569','#67e8f9':'#0369a1',
  '#60a5fa':'#2563eb','#fb923c':'#c2410c','#a78bfa':'#7c3aed',
  '#fbbf24':'#a16207','#c084fc':'#7e22ce','#22d3ee':'#087e99',
  '#34d399':'#047857'}
 import re
 return re.sub(r'#[0-9a-fA-F]{6}',lambda m:replacements.get(m.group(),m.group()),svg)
def gql(query,variables):
 token=os.environ['GH_TOKEN']
 req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':variables}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'ErTev-portfolio-stats'})
 with urllib.request.urlopen(req,timeout=35) as r:body=json.load(r)
 if body.get('errors'):raise RuntimeError(str(body['errors']))
 return body['data']['user']
def ztime(value):return value.isoformat(timespec='seconds').replace('+00:00','Z')
def collect():
 now=dt.datetime.now(dt.timezone.utc)
 start=now-dt.timedelta(days=365)
 q='''query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){createdAt repositories(first:100,privacy:PUBLIC,ownerAffiliations:OWNER){nodes{nameWithOwner isFork stargazerCount languages(first:100,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}} contributionsCollection(from:$from,to:$to){totalCommitContributions}}}'''
 user=gql(q,{'login':USER,'from':ztime(start),'to':ztime(now)})
 repos=user['repositories']['nodes'];counts=defaultdict(int)
 for r in repos:
  if r['isFork']:continue
  for e in r['languages']['edges']:counts[e['node']['name']]+=e['size']
 denom=sum(counts.values())
 languages=[(name,100*size/denom) for name,size in sorted(counts.items(),key=lambda v:v[1],reverse=True)[:8]] if denom else []
 year=int(user['createdAt'][:4]);days={}
 q2='''query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'''
 for y in range(year,now.year+1):
  a=dt.datetime(y,1,1,tzinfo=dt.timezone.utc)
  b=min(now,dt.datetime(y,12,31,23,59,59,tzinfo=dt.timezone.utc))
  cal=gql(q2,{'login':USER,'from':ztime(a),'to':ztime(b)})['contributionsCollection']['contributionCalendar']
  for wk in cal['weeks']:
   for day in wk['contributionDays']:
    daydate=dt.date.fromisoformat(day['date'])
    if a.date()<=daydate<=b.date():days[daydate]=day['contributionCount']
 longest=current=0
 for day in sorted(days):
  current=current+1 if days[day]>0 else 0
  longest=max(longest,current)
 d=now.date()
 if days.get(d,0)==0:d-=dt.timedelta(days=1)
 current=0
 while days.get(d,0)>0:current+=1;d-=dt.timedelta(days=1)
 return {'stars':sum(r['stargazerCount'] for r in repos if not r['isFork']),'commits':user['contributionsCollection']['totalCommitContributions'],'languages':languages,'total':sum(days.values()),'current':current,'longest':longest,'date':now.date().isoformat()}
if __name__=='__main__':
 if '--snapshot' in sys.argv:
  # User-supplied GitHub screenshot, 13 Dec 2026. No fabricated values.
  data={'stars':3,'commits':36,'prs':1,'issues':0,'other':0,'languages':[('Python',72.00),('HTML',22.95),('Jupyter Notebook',1.99),('Tcl',1.10),('C',.92),('C++',.57),('JavaScript',.30),('Cython',.19)],'total':72,'current':1,'longest':2,'date':'2026-12-13'}
 else:data=collect()
 
 def md(data):
  # Keep the native README layout compact and compatible with every GitHub theme.
  top=data['languages'][:3]
  other=max(0.0,100-sum(p for _,p in top)) if top else 0.0
  languages=top+([('Diğer / Other',other)] if other>=0.005 else [])
  colors=['#3776ab','#e34f26','#a855f7','#94a3b8']
  dots=['🔵','🟠','🟣','⚪']
  if languages:
   parts=[]
   x=0
   for i,(name,pct) in enumerate(languages):
    width=1000-x if i==len(languages)-1 else round(pct*10,3)
    parts.append(f'<rect x="{x}" width="{width}" height="12" fill="{colors[i]}"/>')
    x+=width
   svg='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="12" viewBox="0 0 1000 12"><defs><clipPath id="r"><rect width="1000" height="12" rx="6"/></clipPath></defs><g clip-path="url(#r)">'+''.join(parts)+'</g></svg>'
  else:
   svg='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="12"><rect width="1000" height="12" rx="6" fill="#94a3b8"/></svg>'
  (ROOT/'assets'/'stats-languages.svg').write_text(svg,encoding='utf-8')
  rows=[
   '<div align="center">','',
   '<table><tr>',
   f'<td align="center" width="33%"><strong>{data["total"]}</strong><br/>Katkı / Contributions</td>',
   f'<td align="center" width="33%"><strong>{data["commits"]}</strong><br/>Commit (12 ay / months)</td>',
   f'<td align="center" width="33%"><strong>{data["stars"]}</strong><br/>Yıldız / Stars</td>',
   '</tr></table>','</div>','',
   '**Diller / Languages**','',
   '<img src="https://raw.githubusercontent.com/ErTev/ErTev/main/assets/stats-languages.svg" width="100%" alt="Dil dağılımı / Language distribution" />','',
   ' · '.join(f'{dots[i]} **{name}** {pct:.2f}%' for i,(name,pct) in enumerate(languages)) if languages else 'Veri yok / No data','',
   f'<sub>Güncelleme / Updated: {data["date"]}</sub>'
  ]
  return "\n".join(rows)
 readme=ROOT/'README.md'
 old=readme.read_text(encoding='utf-8')
 a,b='<!-- STATS_START -->','<!-- STATS_END -->'
 assert old.count(a)==old.count(b)==1
 first,rest=old.split(a,1)
 _,last=rest.split(b,1)
 readme.write_text(first+a+'\n\n'+md(data)+'\n\n'+b+last,encoding='utf-8')
