#!/usr/bin/env python3
"""Gera o README e os SVGs do perfil.
python3 scripts/build_profile.py            # usa os dados salvos
python3 scripts/build_profile.py --refresh  # atualiza com dados públicos do GitHub
"""
from pathlib import Path
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo
from html import escape
from html.parser import HTMLParser
from urllib.request import urlopen, Request
import argparse, hashlib, json, math, random, re, subprocess, textwrap
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets" / "profile"
DATA = HERE / "profile-data.json"
USER = "meninbom"

THEMES = {
 "dark": dict(text="#e6edf3", soft="#c9d1d9", muted="#8b949e", line="#30363d", chip="#161b22", bg="#0d1117", accent="#c084fc",
              red=["#161b22", "#3b1764", "#5b21b6", "#7e3aed", "#a855f7", "#d8a4ff"]),
 "light": dict(text="#1f2328", soft="#31373d", muted="#59636e", line="#d1d9e0", chip="#f6f8fa", bg="#ffffff", accent="#7e22ce",
              red=["#ebedf0", "#ead5fd", "#d8b4fe", "#b56cf5", "#9333ea", "#6b21a8"]),
}
T = THEMES["dark"]
DATA_CACHE = {}

def fetch(url):
 req = Request(url, headers={"User-Agent": "meninbom-profile", "Accept": "application/vnd.github+json"})
 with urlopen(req, timeout=30) as r:
  return r.read().decode("utf-8")

class Contributions(HTMLParser):
 def __init__(self):
  super().__init__()
  self.ids, self.days, self.tip = {}, {}, None
 def handle_starttag(self, tag, attrs):
  a = dict(attrs)
  if tag == "td" and a.get("data-date"):
   self.ids[a.get("id")] = a["data-date"]
  if tag == "tool-tip":
   self.tip = a.get("for")
   self.buf = ""
 def handle_data(self, data):
  if self.tip is not None:
   self.buf += data
 def handle_endtag(self, tag):
  if tag == "tool-tip" and self.tip is not None:
   if self.tip in self.ids:
    m = re.match(r"\s*(No|[\d,]+)\s+contribution", self.buf)
    if not m:
     raise ValueError("Não reconheci a contagem de contribuições: " + self.buf)
    self.days[self.ids[self.tip]] = 0 if m.group(1) == "No" else int(m.group(1).replace(",", ""))
   self.tip = None

def refresh():
 p = Contributions()
 p.feed(fetch(f"https://github.com/users/{USER}/contributions"))
 if len(p.days) < 300:
  raise RuntimeError("Calendário público incompleto; dados anteriores preservados.")
 repos, page = [], 1
 while True:
  batch = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}"))
  repos += batch
  if len(batch) < 100:
   break
  page += 1
 repos = [r for r in repos if not r["fork"] and not r["private"]]
 langs = {}
 for r in repos:
  for k, v in json.loads(fetch(r["languages_url"])).items():
   langs[k] = langs.get(k, 0) + v
 d = dict(collected_at=datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat(),
          days=dict(sorted(p.days.items())), repos=len(repos), stars=sum(r["stargazers_count"] for r in repos),
          languages=dict(sorted(langs.items(), key=lambda x: -x[1])))
 DATA.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
 return d

def tx(x, y, s, size=15, cls="t", anchor="start", bold=False, extra=""):
 weight = ' font-weight="700"' if bold else ""
 return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" class="{cls}" text-anchor="{anchor}"{weight} {extra}>{escape(str(s))}</text>'

def group(body, kind="rise", delay=0):
 return f'<g class="{kind}" style="animation-delay:{min(delay,2):.2f}s">{body}</g>'

def rect(x, y, w, h, fill=None, rx=8, stroke=None):
 return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill or T["chip"]}" stroke="{stroke or T["line"]}"/>'

def svg(h, body, title, w=960, css=""):
 return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title, quote=True)}">
<title>{escape(title)}</title>
<style>
text{{font-family:'JetBrains Mono','Fira Code','SFMono-Regular',ui-monospace,Menlo,Consolas,'DejaVu Sans Mono',monospace}}
.t{{fill:{T['text']}}}.s{{fill:{T['soft']}}}.m{{fill:{T['muted']}}}.a{{fill:{T['accent']}}}
.rise{{animation:rise .65s ease-out backwards}}
.fade{{animation:fade .7s ease-out backwards}}
.pop{{transform-box:fill-box;transform-origin:center;animation:pop .6s ease-out backwards}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.15)}}to{{opacity:1;transform:scale(1)}}}}
.slide{{animation:slide .55s ease-out backwards}}
@keyframes slide{{from{{opacity:0;transform:translateX(-16px)}}to{{opacity:1;transform:translateX(0)}}}}
.fly{{animation:fly 1.5s cubic-bezier(.2,.75,.25,1) backwards}}
@keyframes fly{{0%{{opacity:0;transform:translate(var(--x),var(--y))}}15%{{opacity:.55;transform:translate(var(--x),var(--y))}}100%{{opacity:1;transform:translate(0,0)}}}}
.lit{{animation:lit .9s ease-out backwards}}
@keyframes lit{{0%{{opacity:0;fill:{T['red'][1]}}}45%{{opacity:1;fill:{T['red'][2]}}}100%{{opacity:1;fill:var(--final)}}}}
.draw{{animation:draw 1.2s ease-out backwards}}
@keyframes draw{{from{{stroke-dashoffset:var(--l)}}to{{stroke-dashoffset:0}}}}
.flowdot{{animation:flowdot 1.6s linear infinite}}
@keyframes flowdot{{0%{{opacity:0;transform:translateX(0)}}20%{{opacity:1}}80%{{opacity:1}}100%{{opacity:0;transform:translateX(10px)}}}}
.flowdown{{animation:flowdown 1.6s linear infinite}}
@keyframes flowdown{{0%{{opacity:0;transform:translateY(0)}}20%{{opacity:1}}80%{{opacity:1}}100%{{opacity:0;transform:translateY(12px)}}}}
.pulse{{animation:pulse 2s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
.blink{{animation:blink 1.4s steps(2) infinite}}
@keyframes blink{{50%{{opacity:.2}}}}
.flow{{animation:flow 2.4s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-24}}}}
{css}

</style>
{body}
</svg>
'''

_uid=0
def typed(x,y,text,size=13,cls="m",delay=.25,bold=False,cps=45):
 global _uid
 _uid+=1
 cid=f"ty{_uid}"
 text=str(text)
 n=max(1,len(text));cw=size*.61
 dur=max(.2,n/cps)
 vals=";".join(f"{i*cw:.1f}" for i in range(n+1))+f";{n*cw+80:.1f}"
 return (f'<clipPath id="{cid}"><rect x="{x-1:.1f}" y="{y-size*1.2:.1f}" width="0" height="{size*1.7:.1f}">'
  f'<animate attributeName="width" values="{vals}" dur="{dur:.2f}s" begin="{delay:.2f}s" fill="freeze" calcMode="discrete"/>'
  f'</rect></clipPath>'
  +'<g clip-path="url(#'+cid+')">'+tx(x,y,text,size,cls,bold=bold)+'</g>')

def drawn(x1,y1,x2,y2,delay=.3,dur=1.2,color=None):
 length=abs(x2-x1)+abs(y2-y1)
 return (f'<line class="draw" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color or T["red"][4]}" stroke-width="2" '
         f'stroke-dasharray="{length:.1f}" style="--l:{length:.1f}px;animation-delay:{delay:.2f}s;animation-duration:{dur:.2f}s"/>')

def head(label, cmd, x=4, y=28):
 return (f'<rect class="pop" x="{x}" y="{y-12}" width="12" height="12" rx="2" fill="{T["accent"]}"/>'
  + group(tx(x+21,y,label,17,bold=True),"fade",.05)
  + (typed(x+21+len(label)*10.3+15,y,cmd,13,"m",.25,cps=55) if cmd else ""))

def lines(s, width):
 return textwrap.wrap(s, width=width, break_long_words=False, break_on_hyphens=False)

def para(x,y,s,width,size=15,cls="s",lh=23):
 ls=lines(s,width)
 return "".join(tx(x,y+i*lh,l,size,cls) for i,l in enumerate(ls)),len(ls)

FONT = {
"A":"01110 10001 10001 11111 10001 10001 10001",
"K":"10001 10010 10100 11000 10100 10010 10001",
"U":"10001 10001 10001 10001 10001 10001 01110",
"0":"01110 10001 10011 10101 11001 10001 01110",
"1":"00100 01100 00100 00100 00100 00100 01110",
"2":"01110 10001 00001 00110 01000 10000 11111",
"3":"11110 00001 00001 01110 00001 00001 11110",
"4":"00010 00110 01010 10010 11111 00010 00010",
"5":"11111 10000 10000 11110 00001 00001 11110",
"6":"00110 01000 10000 11110 10001 10001 01110",
"7":"11111 00001 00010 00100 01000 01000 01000",
"8":"01110 10001 10001 01110 10001 10001 01110",
"9":"01110 10001 10001 01111 00001 00010 01100",
".":"0 0 0 0 0 0 1",
"+":"00000 00100 00100 11111 00100 00100 00000",
"%":"11001 11010 00010 00100 01000 01011 10011",
}
def pixels(word,x,y,cell,seed=1):
 rng=random.Random(seed); out=[]; col=0
 for ch in word:
  base="A" if ch=="Ã" else ch
  rows=FONT[base].split()
  def sq(c,r):
   dx=rng.uniform(-1,1)*(85 if cell>12 else 45)
   dy=rng.uniform(-1,1)*(40 if cell>12 else 25)
   return (f'<rect class="fly" style="--x:{dx:.1f}px;--y:{dy:.1f}px;animation-delay:{rng.uniform(.1,.9):.2f}s" x="{x+(col+c)*cell:.1f}" y="{y+r*cell:.1f}" '
           f'width="{cell*.84:.1f}" height="{cell*.84:.1f}" rx="{cell*.14:.1f}" fill="{T["red"][rng.choice([3,4,4,4,5])]}"/>')
  for r,row in enumerate(rows):
   for c,b in enumerate(row):
    if b=="1": out.append(sq(c,r))
  if ch=="Ã":
   for c,r in [(0,-2),(1,-3),(2,-3),(3,-2),(4,-3)]:out.append(sq(c,r))
  col += len(rows[0])+1
 return "".join(out)

def cube(cx,cy):
 # Rotating voxel cube. First frame is the fallback when animation is disabled.
 tilt=math.radians(28)
 faces=[]
 for k in range(4):
  a=k*math.pi/2
  nx,nz=math.sin(a),math.cos(a); ux,uz=math.cos(a),-math.sin(a)
  faces.append(((nx-ux,1,nz-uz),(2*ux,0,2*uz),(0,-2,0),(nx,0,nz)))
 faces.append(((-1,1,-1),(2,0,0),(0,0,2),(0,1,0)))
 def rot(p,th):
  x,y,z=p
  x,z=x*math.cos(th)+z*math.sin(th),-x*math.sin(th)+z*math.cos(th)
  y,z=y*math.cos(tilt)-z*math.sin(tilt),y*math.sin(tilt)+z*math.cos(tilt)
  return x,y,z
 nframes=20; period=5
 out=[]
 for f in range(nframes):
  th=math.radians(28)+(math.pi/2)*f/nframes
  body=[]
  for org,u,v,n in faces:
   rn=rot(n,th)
   if rn[2]<=.01:continue
   level=5 if rn[1]>.8 else (3 if rn[0]<0 else 4)
   for i in range(5):
    for j in range(5):
     pts=[]
     for di,dj in [(0,0),(1,0),(1,1),(0,1)]:
      a=(i+.07+.86*di)/5;b=(j+.07+.86*dj)/5
      p=[org[k]+u[k]*a+v[k]*b for k in range(3)]
      X,Y,_=rot(p,th)
      pts.append(f"{cx+X*82:.1f},{cy-Y*82:.1f}")
     lv=max(1,min(5,level-(1 if (i*3+j*2)%7==0 else 0)))
     body.append(f'<polygon points="{" ".join(pts)}" fill="{T["red"][lv]}"/>')
  delay=f*period/nframes-period
  out.append(f'<g class="cf {"cf0" if f==0 else ""}" style="animation-delay:{delay:.2f}s">{"".join(body)}</g>')
 for k in range(-6,7):
  out.append(f'<rect x="{cx+k*14-4}" y="{cy+139}" width="8" height="4" rx="1" fill="{T["red"][1]}" opacity="{.3+.6*(1-abs(k)/7):.2f}"/>')
 css=(f".cf{{visibility:hidden;animation:spin {period}s step-end infinite}}.cf0{{visibility:visible}}"
      "@keyframes spin{0%{visibility:visible}5%{visibility:hidden}100%{visibility:hidden}}"
      "@media(prefers-reduced-motion:reduce){.cf{visibility:hidden}.cf0{visibility:visible}}")
 # Intro assembles the first frame tile by tile, then the existing loop rotates it.
 first_end=len(out)-13
 first=out[0]
 rng=random.Random(12)
 assembled=re.sub(r'<polygon ',lambda m:f'<polygon class="pop" style="animation-delay:{rng.uniform(.1,1.7):.2f}s" ',first)
 assembled=assembled.replace('<g class="cf cf0" style="animation-delay:-5.00s">','<g>',1)
 intro=('<g opacity="0"><set attributeName="opacity" to="1" begin="0s" dur="2.4s"/>'+assembled+'</g>')
 rotating=('<g><set attributeName="opacity" to="0" begin="0s" dur="2.4s"/>'+"".join(out[:first_end])+'</g>')
 shadows=""
 for k in range(13):
  shadows+=group(out[first_end+k],"fade",1.4+abs(k-6)*.06)
 return intro+rotating+shadows,css


def hero():
 c,css=cube(150,160)
 b=c+pixels("KAUÃ",338,56,17,2)
 b+=typed(338,216,"CS Leader · Dados · IA · Web",21,"t",1.5,True,cps=40)
 b+=group(tx(338,246,"Lidero Customer Success, estudo Economia",16,"s")+tx(338,270,"e faço sites e ferramentas próprias.",16,"s"),"rise",1.5)
 loc="Londrina, PR · kaua-melo.com"
 b+=group(f'<rect x="338" y="297" width="10" height="10" rx="2" fill="{T["accent"]}"/>'+tx(357,307,loc,14,"m")+f'<rect class="blink" x="{365+len(loc)*8.5:.1f}" y="295" width="8" height="14" fill="{T["accent"]}"/>',"fade",1.1)
 return svg(330,b,"Kauã Melo, CS Leader, dados, IA e web, em Londrina, PR",css=css)


def about():
 b=head("sobre","cat sobre.txt")
 p,n=para(4,64,"Lidero Customer Success numa carteira de mais de 1.200 clientes e estudo Ciências Econômicas na UEL. No trabalho, uso bastante dados e IA. Fora do expediente, faço sites pelo mwllo.dev e programo ferramentas para mim.",91,16,"s",25)
 b+=group(p,"fade",.15)
 entries=[
 ("CS","lidero Customer Success para mais de 1.200 clientes",True),
 ("nov/2026","análise de cancelamentos com IA apresentada no CS Summit",False),
 ("UEL","estudo Ciências Econômicas",False),
 ("mwllo.dev","desenho e construo sites sob medida",False),
 ("sites","Mercado Vivo, Renasc e textos em kaua-melo.com",False),
 ("código","apps de desktop, integrações MCP e skills abertas",False),
 ]
 top=64+n*25+24
 b+=drawn(13,top,13,top+(len(entries)-1)*31,.3,1.2)
 for i,(tag,msg,first) in enumerate(entries):
  y=top+i*31
  b+=group(rect(7,y-6,12,12,T["bg"] if first else T["red"][4],2,T["red"][4]),"pop",.3+i*.13)+group(tx(34,y+5,tag,14,"m")+tx(145,y+5,msg,15,"t",bold=first),"slide",.35+i*.13)
 return svg(top+(len(entries)-1)*31+23,b,"Sobre Kauã Melo: Customer Success, CS Summit, UEL, mwllo.dev e projetos próprios")

def metrics():
 b=head("customer success","cat indicadores.txt  # 2026")
 items=[("2","MRR aproximado","milhões de reais"),("1.200+","clientes","maioria contabilidades"),("95%+","retenção de receita","em 2026")]
 starts=[4,344,700]
 cell=8.5
 for i,(num,a,c) in enumerate(items):
  x=starts[i]
  b+=pixels(num,x,55,cell,3+i)
  if i==0:
   b+=tx(x+57,77,"~R$",18,"a",bold=True)+tx(x+57,107,"milhões",25,"a",bold=True)
  b+=group(tx(x,149,a,16,bold=True)+tx(x,172,c,13,"m"),"fade",.7+i*.2)
 return svg(190,b,"Customer Success: aproximadamente R$ 2 milhões em MRR, mais de 1.200 clientes e retenção de receita de 95% ou mais em 2026")

STACK=[("typescript","TypeScript"),("javascript","JavaScript"),("python","Python"),(None,"SQL"),(None,"C#"),("html5","HTML / CSS"),("docker","Docker"),("vercel","Vercel"),("git","Git"),("modelcontextprotocol","Agents / MCP")]
def stack():
 b=head("stack",f"ls ~/stack    # {len(STACK)}")
 for i,(slug,label) in enumerate(STACK):
  r,c=divmod(i,5)
  cx=96+c*192
  if slug:
   root=ET.fromstring((HERE/"icons"/f"{slug}.svg").read_text())
   color=root.attrib.get("fill",T["text"])
   rgb=[int(color[k:k+2],16) for k in (1,3,5)]
   lum=sum(a*v for a,v in zip(rgb,[.2126,.7152,.0722]))
   if (T is THEMES["dark"] and lum<85) or (T is THEMES["light"] and lum>180):color=T["text"]
   paths="".join(f'<path d="{p.attrib["d"]}"/>' for p in root.iter() if p.tag.endswith("path"))
   ic=f'<g transform="translate({cx-16},59) scale(1.333)" fill="{color}">{paths}</g>'
  else:
   ic=rect(cx-21,58,42,34,T["chip"],5)+tx(cx,81,label,15,"a","middle",True)
  b+=f'<g transform="translate(0,{r*91})">'+group(ic+tx(cx,119,label,14,"t","middle"),"rise",.2+i*.07)+'</g>'
 return svg(230,b,"Stack: "+", ".join(l for _,l in STACK))

def counting(x,y,value,size,cls="t",anchor="start",bold=False,end=1.2):
 # SMIL frames count up to the actual value; final value remains the fallback.
 value=int(value)
 if value<=0:return tx(x,y,value,size,cls,anchor,bold)
 steps=min(value,8)
 start=.25
 out=""
 for k in range(steps+1):
  v=round(value*k/steps)
  t0=start+(end-start)*k/steps
  if k<steps:
   t1=start+(end-start)*(k+1)/steps
   out+=f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t0:.2f}s" dur="{t1-t0:.2f}s"/>{tx(x,y,v,size,cls,anchor,bold)}</g>'
  else:
   out+=f'<g>{tx(x,y,v,size,cls,anchor,bold)}<set attributeName="opacity" to="0" begin="0s" dur="{t0:.2f}s"/></g>'
 return out

def stats(d):
 st=streak_data(d)
 b=head("stats","gh api users/meninbom")
 vals=[(sum(d["days"].values()),"contribuições"),(st["active"],"dias ativos"),(st["longest"],"maior sequência"),(d["repos"],"repos públicos"),(d["stars"],"estrelas")]
 mx=max(1,max(v for v,_ in vals));base=244
 for i,(v,label) in enumerate(vals):
  n=max(1,round(math.log10(v+1)/math.log10(mx+1)*13)) if v else 0
  x=8+i*88
  sub=""
  for j in range(n):
   lv=5 if j==n-1 else 4 if j>n*.6 else 3
   for c in range(5):
    sub+=f'<rect class="pop" style="animation-delay:{.3+i*.15+j*.055:.2f}s" x="{x+c*12}" y="{base-(j+1)*12}" width="10" height="10" rx="1.5" fill="{T["red"][lv]}"/>'
  if not v:sub+=f'<rect x="{x}" y="{base-3}" width="58" height="3" fill="{T["line"]}"/>'
  sub+=counting(x+29,base-n*12-10,v,16,"t","middle",True,end=.4+i*.15+n*.055)
  b+=sub
  # Labels are split only when long.
  label_map={"contribuições":"contribuições","maior sequência":"maior sequência","repos públicos":"repos públicos"}
  ls={"contribuições":["contribuições"],"maior sequência":["maior","sequência"],"repos públicos":["repos","públicos"]}.get(label,[label])
  for k,l in enumerate(ls):
   center=max(x+29,3+len(l)*3.4)
   b+=tx(center,base+22+k*16,l,11,"m","middle")
 b+=head("linguagens","repos públicos",x=480)
 total=sum(d["languages"].values()) or 1
 langs=sorted(d["languages"].items(),key=lambda x:-x[1])
 rows=[(k,v/total) for k,v in langs[:5]]
 if len(langs)>5:rows.append(("Outras",sum(v for _,v in langs[5:])/total))
 shades=[5,4,3,2,1,0]
 seq=[]
 acc=0
 for i,(_,p) in enumerate(rows):
  end=round((sum(v for _,v in rows[:i+1]))*100)
  seq += [i]*max(0,end-len(seq))
 seq=(seq+[max(0,len(rows)-1)]*100)[:100]
 random.Random(8).shuffle(seq)
 def color(i):return T["red"][shades[i]] if shades[i] else T["line"]
 for k,i in enumerate(seq):
  r,c=divmod(k,10)
  b+=f'<rect class="pop" style="animation-delay:{.3+k*.012:.2f}s" x="{480+c*17}" y="{57+r*17}" width="14" height="14" rx="2.5" fill="{color(i)}"/>'
 for i,(k,p) in enumerate(rows):
  y=70+i*28
  b+=group(f'<rect x="666" y="{y-11}" width="12" height="12" rx="2" fill="{color(i)}"/>'+tx(687,y,k,14)+tx(950,y,f"{p*100:.1f}%".replace(".",","),14,"m","end"),"slide",.6+i*.12)
 b+=tx(480,266,"Escala das barras: logarítmica" ,11,"m")
 # Keep scale note next to the chart legend area.
 b=b.replace(tx(480,266,"Escala das barras: logarítmica",11,"m"),tx(480,257,"Linguagens por bytes; barras em escala logarítmica.",12,"m"))
 return svg(292,b,"Estatísticas públicas do GitHub e distribuição de linguagens")

def streak_data(d):
 counts=list(d["days"].values());longest=cur=0
 for c in counts:
  cur=cur+1 if c else 0;longest=max(longest,cur)
 current=0
 seq=counts[:]
 if seq and not seq[-1]:seq=seq[:-1]
 for c in reversed(seq):
  if not c:break
  current+=1
 best=max(d["days"],key=d["days"].get)
 return dict(longest=longest,current=current,active=sum(bool(c) for c in counts),best=best)

def streak(d):
 days=d["days"];total=sum(days.values());st=streak_data(d)
 b=head("contribuições",f"últimos 12 meses    # {total} contribuições")
 first=date.fromisoformat(min(days));start=first-timedelta(days=(first.weekday()+1)%7)
 ox,oy=43,73
 weeks=(date.fromisoformat(max(days))-start).days//7+1
 cell=min(17, (956-ox)/weeks);sq=cell-3
 for lab,r in [("seg",1),("qua",3),("sex",5)]:b+=tx(4,oy+r*cell+11,lab,11,"m")
 months=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
 seen=set()
 for ds,c in days.items():
  dt=date.fromisoformat(ds);wk=(dt-start).days//7;dow=(dt.weekday()+1)%7
  x=ox+wk*cell;y=oy+dow*cell
  if dt.day<=7 and dow==0 and (dt.year,dt.month) not in seen:
   seen.add((dt.year,dt.month));b+=tx(x,oy-11,months[dt.month-1],11,"m")
  lv=0 if not c else 1 if c==1 else 2 if c<=3 else 3 if c<=5 else 4 if c<=8 else 5
  b+=f'<rect class="{"lit" if lv else "fade"}" style="--final:{T["red"][lv]};animation-delay:{.15+wk*.04+dow*.012:.2f}s" x="{x:.1f}" y="{y:.1f}" width="{sq:.1f}" height="{sq:.1f}" rx="2" fill="{T["red"][lv]}"><title>{c} em {dt.strftime("%d/%m/%Y")}</title></rect>'
 def dd(n):return f"{n} dia" if n==1 else f"{n} dias"
 vals=[(str(st["longest"])+" dias","maior sequência"),(dd(st["current"]),"sequência atual"),(str(st["active"]),"dias ativos"),(str(days[st["best"]]),"melhor dia · "+date.fromisoformat(st["best"]).strftime("%d/%m/%Y"))]
 if st["longest"]==1:vals[0]=("1 dia","maior sequência")
 y=oy+7*cell+34
 for i,(v,l) in enumerate(vals):
  x=43+i*230
  b+=group(tx(x,y,v,19,"a" if i==0 else "t",bold=True)+tx(x,y+20,l,12.5,"m"),"rise",1+i*.1)
 b+=tx(43,y+47,"Dados públicos coletados em "+date.fromisoformat(d["collected_at"]).strftime("%d/%m/%Y")+".",11.5,"m")
 return svg(int(y+59),b,f"Calendário de contribuições: {total} nos últimos 12 meses")

def arrow(x1,y,x2,dash=True):
 return f'<path class="flow" d="M{x1:.1f},{y:.1f} H{x2:.1f}" stroke="{T["accent"]}" stroke-width="1.8" stroke-dasharray="{"4 4" if dash else "none"}" fill="none"/><path d="M{x2-5:.1f},{y-4:.1f} L{x2:.1f},{y:.1f} L{x2-5:.1f},{y+4:.1f}" stroke="{T["accent"]}" stroke-width="1.8" fill="none"/>'

def chips(items,y):
 b="";x=4
 for i,s in enumerate(items):
  w=len(s)*7.8+32
  if x+w>956:x=4;y+=36
  b+=group(rect(x,y,w,27,rx=5)+f'<rect x="{x+10}" y="{y+10}" width="6" height="6" rx="1" fill="{T["accent"]}"/>'+tx(x+23,y+18,s,12.5),"pop",.5+i*.08)
  x+=w+9
 return b,y+27

def architecture():
 b=head("mapa","tree ~/projetos")
 b+=tx(4,59,"O que eu faço no trabalho e nos projetos pessoais.",15,"m")
 cols=[
 ("01","TRABALHO","Dados e CS",[("Customer Success","1.200+ clientes"),("Cancelamentos","análise com IA"),("CS Summit","novembro de 2026")]),
 ("02","WEB","Sites e textos",[("mwllo.dev","sites sob medida"),("kaua-melo.com","economia, tech e IA"),("Portfólio","trabalho profissional")]),
 ("03","INTERATIVOS","Simulação e arte",[("Mercado Vivo","simulação de mercado"),("Preço","surge nas negociações"),("Renasc","arte e estoicismo")]),
 ("04","DESKTOP","Apps próprios",[("Orquestra","diagramas animados"),("Capturo","captura e gravação"),("Caderno","notas e tarefas")]),
 ("05","AGENTES","IA e automações",[("skills","Claude, Cursor, Codex"),("WhatsApp MCP","decisão para agentes"),("dominio-mcp","somente leitura")]),
 ]
 cw=180;gap=13;top=80
 for i,(num,tag,title,items) in enumerate(cols):
  x=4+i*(cw+gap)
  part=rect(x,top,cw,278)+tx(x+13,top+25,f"{num} · {tag}",11.5,"a",bold=True)+tx(x+13,top+50,title,14.5,bold=True)
  for j,(a,c) in enumerate(items):
   y=top+91+j*66
   part+=group(f'<rect x="{x+13}" y="{y-9}" width="8" height="8" rx="1" fill="{T["red"][4-j%2]}"/>'+tx(x+28,y,a,13.5,bold=True)+tx(x+28,y+21,c,11.5,"m"),"slide",.45+i*.15+j*.12)
  b+=group(part,"rise",.2+i*.15)
  if i<len(cols)-1:
   for k in range(3):
    b+=f'<rect class="flowdot" x="{x+cw+1:.1f}" y="{top+132+k*7}" width="4" height="4" rx="1" fill="{T["red"][5-k]}" style="animation-delay:{k*.3+i*.12:.2f}s"/>'
 b+=tx(4,385,"FOCO",12,"a",bold=True)
 ch,end=chips(["Dados","CS Ops","Agentes de IA","Web","Economia"],397)
 return svg(end+5,b+ch,"Mapa das áreas e projetos de Kauã Melo")

def agents():
 b=head("agentes e dados","cat fluxo.txt")
 b+=tx(4,59,"O dominio-mcp permite que um agente consulte o banco SQL Anywhere",15,"m")
 b+=tx(4,81,"sem alterar os dados.",15,"m")
 steps=[
 ("AGENTE","Faz a consulta",["Integração","para agentes","de IA."]),
 ("MCP","dominio-mcp",["Servidor MCP","somente leitura."]),
 ("CONEXÃO","ODBC",["Faz a ligação","entre o servidor","e o banco."]),
 ("BANCO","SQL Anywhere",["Banco de dados","consultado pelo","servidor."]),
 ]
 ly=121;sw=238
 b+=f'<line x1="14" y1="{ly}" x2="760" y2="{ly}" stroke="{T["line"]}" stroke-width="2"/>'
 b+=drawn(14,ly,760,ly,.4,1.6)
 b+=f'<line x1="14" y1="{ly}" x2="760" y2="{ly}" stroke="{T["bg"]}" stroke-width="1" class="flow" stroke-dasharray="3 21"/>'
 for i,(tag,title,desc) in enumerate(steps):
  x=4+i*sw
  part=group(rect(x+3,ly-10,20,20,T["red"][4],3,T["red"][4]),"pop",.3+i*.25)+tx(x,ly+42,f"0{i+1} {tag}",12,"a",bold=True)+tx(x,ly+66,title,17,bold=True)
  part+="".join(tx(x,ly+91+k*21,l,14,"m") for k,l in enumerate(desc))
  b+=group(part,"rise",.3+i*.25)
 b+=f'<rect class="packet" x="8" y="{ly-6}" width="12" height="12" rx="2" fill="{T["accent"]}"/>'
 b+=tx(4,303,"OUTRAS INTEGRAÇÕES",12,"a",bold=True)
 ch,end=chips(["whatsapp-mcp-decider","skills para Claude","skills para Cursor","skills para Codex"],316)
 css=".packet{animation:packet 3.8s linear infinite}@keyframes packet{0%{transform:translateX(0);opacity:0}10%{opacity:1}85%{opacity:1}100%{transform:translateX(714px);opacity:0}}"
 return svg(end+6,b+ch,"dominio-mcp: agente, servidor MCP somente leitura, ODBC e SQL Anywhere",css=css)

def highlights():
 b=head("destaques","cat destaques.txt")
 hs=[
 ("CS SUMMIT","Cancelamentos com IA","Análise de cancelamentos que apresentei no CS Summit, em novembro de 2026.","Dados aplicados ao trabalho"),
 ("ECONOMIA","Formação de preço","No Mercado Vivo, compradores e vendedores negociam em tempo real.","O preço se forma sozinho"),
 ("WEB","Sites sob medida","No mwllo.dev, desenho e construo sites. Tem alguns publicados em exemplos.mwllo.dev.","Estúdio mwllo.dev"),
 ("HISTÓRIA","Renascimento","O Renasc é um projeto interativo sobre arte, estoicismo e história econômica.","Projeto interativo"),
 ]
 cw=467;ch=139
 for i,(tag,title,desc,foot) in enumerate(hs):
  r,c=divmod(i,2);x=4+c*(cw+18);y=49+r*(ch+13)
  p,_=para(x+16,y+80,desc,51,14,"s",20)
  dots="".join(f'<rect x="{x+cw-37+k*10}" y="{y+14}" width="6" height="6" rx="1" fill="{T["red"][3+k]}"/>' for k in range(3))
  part=rect(x,y,cw,ch)+dots+tx(x+16,y+22,tag,11.5,"a",bold=True)+tx(x+16,y+48,title,17,bold=True)+p
  b+=group(part,"rise",.2+i*.15)
 return svg(49+2*ch+13+5,b,"Destaques: CS Summit, Mercado Vivo, mwllo.dev e Renasc")

SITES=[
 ("mwllo","mwllo.dev","Estúdio","https://mwllo.dev","Estúdio de sites sob medida. Alguns projetos estão publicados em exemplos.mwllo.dev.",["Sites","Design"]),
 ("pessoal","kaua-melo.com","Site","https://kaua-melo.com","Site pessoal com textos sobre economia, tecnologia, IA e CS.",["Economia","Tecnologia","IA"]),
 ("portfolio","portfolio.kaua-melo.com","Portfólio","https://portfolio.kaua-melo.com","Meu portfólio profissional.",["Trabalho","Projetos"]),
 ("mercado-vivo","Mercado Vivo","Simulador","https://mercadovivo.kaua-melo.com","Compradores e vendedores negociam em tempo real e o preço se forma sozinho.",["Mercado","Tempo real"]),
 ("renasc","Renasc","Interativo","https://renasc.kaua-melo.com","Projeto interativo sobre Renascimento, arte, estoicismo e história econômica.",["Arte","História"]),
 ("skills","skills","Open source","https://github.com/meninbom/skills","Coleção aberta de skills para Claude, Cursor e Codex: landing pages, geração de imagem e microinterações.",["Claude","Cursor","Codex"]),
]
TOOLS=[
 ("orquestra","Orquestra","Desktop / web","https://github.com/meninbom/orquestra","Quadro branco local para desenhar e apresentar diagramas animados, no navegador ou como app Windows.",["Diagramas","Windows"]),
 ("capturo","Capturo","Windows","https://github.com/meninbom/capturo","Captura de tela, OCR e gravação de GIF e vídeo para Windows num único .exe.",["C#","OCR","GIF"]),
 ("caderno","Caderno","Windows","https://github.com/meninbom/caderno-desktop","App de anotações com tarefas, calendário, clipper e transcrição local de áudio.",["Notas","Áudio"]),
 ("whatsapp","whatsapp-mcp-decider","MCP","https://github.com/meninbom/whatsapp-mcp-decider","Integração MCP de WhatsApp com camada de decisão para agentes.",["WhatsApp","MCP","Agentes"]),
 ("dominio","dominio-mcp","MCP","https://github.com/meninbom/dominio-mcp","Servidor MCP somente leitura para consulta ao banco SQL Anywhere via ODBC.",["SQL Anywhere","ODBC"]),
]

def card(item,idx):
 slug,name,badge,url,desc,tags=item
 w,h=470,181
 d=.1+(idx%2)*.2
 bw=len(badge)*7.4+20
 name_size=18 if len(name)<21 else 16
 b=rect(1,1,w-2,h-2)+typed(18,34,name,name_size,"a",d+.15,True,cps=40)
 b+=group(rect(w-18-bw,16,bw,25,T["bg"],4)+tx(w-18-bw/2,33,badge,11.5,"a","middle"),"fade",d+.55)
 p,_=para(18,68,desc,46,14.5,"s",21)
 # Keep description readable without making the whole card appear at once.
 for j,line in enumerate(re.findall(r'<text\b.*?</text>',p)):
  b+=group(line,"fade",d+.65+j*.1)
 x=18
 for i,tg in enumerate(tags):
  b+=group(f'<circle cx="{x+4}" cy="153" r="4.5" fill="{T["red"][4-i%2]}"/>'+tx(x+15,158,tg,12.5,"s"),"fade",d+1+i*.1)
  x+=len(tg)*7.6+36
 return svg(h,group(b,"rise",d),f"{name}: {desc}",w=w)


def personal():
 b=head("fora do expediente","cat interesses.txt")
 rows=[("time","Santos FC"),("jogos","Counter-Strike"),("leitura","Antifrágil, do Nassim Taleb"),("também","Anime, Economia, Renascimento e estoicismo")]
 for i,(a,c) in enumerate(rows):
  y=65+i*38
  d=.2+i*.4
  part=group(f'<rect x="4" y="{y-11}" width="10" height="10" rx="2" fill="{T["accent"]}"/>',"pop",d)+typed(25,y,a,15,"a",d,cps=50)+group(tx(145,y,c,15,"s"),"fade",d+.25)
  b+=part
 return svg(190,b,"Interesses: Santos FC, Counter-Strike, Antifrágil, anime, Economia, Renascimento e estoicismo")


CONTACTS=[
 ("portfolio","Portfólio","portfolio.kaua-melo.com","https://portfolio.kaua-melo.com"),
 ("site","Site pessoal","kaua-melo.com","https://kaua-melo.com"),
 ("mwllo","Estúdio","mwllo.dev","https://mwllo.dev"),
 ("email","E-mail","contato@mwllo.dev","mailto:contato@mwllo.dev"),
]
def button(item,idx):
 _,label,sub,_=item
 w,h=470,65
 b=rect(1,1,w-2,h-2)+f'<rect class="blink" x="18" y="25" width="14" height="14" rx="3" fill="{T["accent"]}"/>'
 b+=tx(47,27,label,16,bold=True)+tx(47,48,sub,14,"m")+tx(w-20,39,"↗",19,"a","end")
 return svg(h,group(b,"rise",.15+idx*.1),f"{label}: {sub}",w=w)

# Versões verticais para telas de celular.
MW=480
def mh(label):
 return f'<rect class="pop" x="4" y="16" width="14" height="14" rx="2" fill="{T["accent"]}"/>'+typed(28,29,label,23,"t",.15,True,cps=50)

def mp(x,y,s,width=34,size=20,cls="s",lh=28,bold=False):
 ls=lines(s,width)
 return "".join(tx(x,y+i*lh,l,size,cls,bold=bold) for i,l in enumerate(ls)),len(ls)*lh

def mhero():
 c,css=cube(240,128)
 b=f'<g transform="translate(96,0) scale(.6)">{c}</g>'
 b+=pixels("KAUÃ",66,215,15,2)
 title="CS Leader · Dados · IA · Web"
 b+=typed(240-len(title)*23*.61/2,359,title,23,"t",1.4,True,cps=40)
 b+=group(tx(240,394,"Customer Success e Economia na UEL",19,"s","middle")+tx(240,423,"Sites e ferramentas próprias",19,"s","middle"),"rise",1.8)
 b+=group(tx(240,463,"Londrina, PR · kaua-melo.com",18,"a","middle"),"fade",2)
 b+=f'<rect class="blink" x="414" y="451" width="10" height="14" fill="{T["accent"]}"/>'
 return svg(482,b,"Kauã Melo, CS Leader, dados, IA e web, em Londrina, PR",w=MW,css=css)

def mabout():
 b=mh("sobre")
 p,h=mp(4,66,"Lidero Customer Success numa carteira de mais de 1.200 clientes e estudo Ciências Econômicas na UEL. No trabalho, uso bastante dados e IA. Fora do expediente, faço sites pelo mwllo.dev e programo ferramentas para mim.",37,20)
 b+=p;y=66+h+17
 entries=[("CS","Lidero Customer Success"),("nov/2026","Análise de cancelamentos com IA no CS Summit"),("UEL","Ciências Econômicas"),("mwllo.dev","Sites sob medida"),("sites","Mercado Vivo, Renasc e kaua-melo.com"),("código","Apps, integrações MCP e skills abertas")]
 for i,(tag,msg) in enumerate(entries):
  p,h=mp(30,y+25,msg,34,19)
  if i<len(entries)-1:
   b+=drawn(11,y,11,y+h+34,.3+i*.2,.3)
  b+=group(rect(5,y-10,12,12,T["red"][4],2,T["red"][4]),"pop",.3+i*.2)+group(tx(30,y,tag,16,"a")+p,"slide",.35+i*.2)
  y+=h+34
 return svg(y-12,b,"Sobre Kauã Melo",w=MW)

def mmetrics():
 b=mh("customer success")
 items=[("2","milhões de reais em MRR (aprox.)"),("1.200+","clientes na carteira"),("95%+","retenção de receita em 2026")]
 y=49
 for i,(n,a) in enumerate(items):
  b+=rect(2,y,476,111)
  b+=pixels(n,18,y+16,6.6,20+i)
  if i==0:b+=tx(18+53,y+53,"~ R$",21,"a")
  b+=tx(18,y+91,a,21,"t",bold=True)
  y+=123
 return svg(y-3,b,"Indicadores de Customer Success",w=MW)

def mstack():
 b=mh("stack")
 for i,(slug,label) in enumerate(STACK):
  r,c=divmod(i,2);x=2+c*242;y=49+r*64
  start=len(b)
  b+=rect(x,y,234,54,rx=6)
  if slug:
   root=ET.fromstring((HERE/"icons"/f"{slug}.svg").read_text())
   color=root.attrib.get("fill",T["text"])
   rgb=[int(color[k:k+2],16) for k in (1,3,5)]
   lum=sum(a*v for a,v in zip(rgb,[.2126,.7152,.0722]))
   if (T is THEMES["dark"] and lum<85) or (T is THEMES["light"] and lum>180):color=T["text"]
   paths="".join(f'<path d="{p.attrib["d"]}"/>' for p in root.iter() if p.tag.endswith("path"))
   b+=f'<g transform="translate({x+14},{y+14}) scale(1.08)" fill="{color}">{paths}</g>'
  else:b+=f'<g transform="translate({x+14},{y+14})"><ellipse cx="13" cy="6" rx="11" ry="5" fill="none" stroke="{T["accent"]}" stroke-width="2"/><path d="M2,6 V23 C2,29 24,29 24,23 V6 M2,14 C2,20 24,20 24,14" fill="none" stroke="{T["accent"]}" stroke-width="2"/></g>'
  if label=="C#":
   # Replace the database glyph used above for SQL.
   pos=b.rfind(f'<g transform="translate({x+14},{y+14})">')
   b=b[:pos]+tx(x+27,y+34,"#",21,"a","middle",True)
  b+=tx(x+52,y+34,label,17)
  b=b[:start]+group(b[start:],"slide",.2+i*.1)
 return svg(49+5*64-3,b,"Stack: "+", ".join(l for _,l in STACK),w=MW)

def mstats(d):
 st=streak_data(d);b=mh("stats")
 vals=[(sum(d["days"].values()),"contribuições"),(st["active"],"dias ativos"),(st["longest"],"maior sequência"),(d["repos"],"repositórios públicos")]
 for i,(v,l) in enumerate(vals):
  r,c=divmod(i,2);x=2+c*242;y=48+r*100
  b+=group(rect(x,y,234,88)+counting(x+16,y+40,v,31,"a","start",True,end=1.1+i*.15)+tx(x+16,y+69,l,17,"s"),"rise",.2+i*.15)
 b+='<g transform="translate(0,246)">'+mh("linguagens")+'</g>' 
 total=sum(d["languages"].values()) or 1
 langs=sorted(d["languages"].items(),key=lambda x:-x[1])
 rows=[(k,v/total) for k,v in langs[:5]]
 if len(langs)>5:rows.append(("Outras",sum(v for _,v in langs[5:])/total))
 for i,(k,p) in enumerate(rows):
  y=312+i*57
  b+=tx(4,y,k,19)+tx(476,y,f"{p*100:.1f}%".replace(".",","),19,"m","end")
  count=max(1,round(p*60))
  for j in range(32):
   fill=T["red"][4] if j<max(1,round(p*32)) else T["red"][0]
   b+=f'<rect class="pop" style="animation-delay:{.4+i*.12+j*.018:.2f}s" x="{4+j*14.8:.1f}" y="{y+10}" width="11.5" height="12" rx="2" fill="{fill}"/>'
 return svg(312+len(rows)*57-13,b,"Estatísticas do GitHub e linguagens",w=MW)

def mstreak(d):
 # Full year split into two halves so cells remain visible on a phone.
 days=d["days"];st=streak_data(d)
 b=mh("contribuições")
 b+=tx(4,64,f"{sum(days.values())} contribuições nos últimos 12 meses",19,"s")
 first=date.fromisoformat(min(days));start=first-timedelta(days=(first.weekday()+1)%7)
 months=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
 cell=17.4;seen=set()
 for ds,c in days.items():
  dt=date.fromisoformat(ds);wk=(dt-start).days//7;dow=(dt.weekday()+1)%7
  half=wk//27;x=4+(wk%27)*cell;oy=101+half*160;y=oy+dow*cell
  if dt.day<=7 and dow==0 and (dt.year,dt.month) not in seen:
   seen.add((dt.year,dt.month));b+=tx(x,oy-10,months[dt.month-1],14,"m")
  lv=0 if not c else 1 if c==1 else 2 if c<=3 else 3 if c<=5 else 4 if c<=8 else 5
  b+=f'<rect class="{"lit" if lv else "fade"}" style="--final:{T["red"][lv]};animation-delay:{.15+wk*.03:.2f}s" x="{x:.1f}" y="{y:.1f}" width="14.4" height="14.4" rx="2" fill="{T["red"][lv]}"><title>{c} em {dt.strftime("%d/%m/%Y")}</title></rect>'
 vals=[(st["longest"],"dias na maior sequência"),(st["current"],"dias na sequência atual"),(st["active"],"dias ativos"),(days[st["best"]],"melhor dia: "+date.fromisoformat(st["best"]).strftime("%d/%m"))]
 for i,(v,l) in enumerate(vals):
  r,c=divmod(i,2);x=4+c*242;y=420+r*70
  b+=group(tx(x,y,v,25,"a" if i==0 else "t",bold=True)+tx(x,y+25,l,16,"m"),"rise",1+i*.1)
 b+=tx(4,544,"Dados públicos de "+date.fromisoformat(d["collected_at"]).strftime("%d/%m/%Y"),16,"m")
 return svg(558,b,"Calendário de contribuições do GitHub",w=MW)

def mlist(label,items,numbered=False):
 b=mh(label);y=49
 for i,(tag,title,desc) in enumerate(items):
  txt="\n".join(desc) if isinstance(desc,list) else desc
  ls=[]
  for segment in txt.split("\n"):ls+=lines(segment,35)
  h=66+len(ls)*27+10
  part=rect(2,y,476,h)+tx(18,y+27,(f"0{i+1} · " if numbered else "")+tag,15,"a",bold=True)+tx(18,y+55,title,22,"t",bold=True)
  part+="".join(tx(18,y+85+j*27,l,19,"s") for j,l in enumerate(ls))
  b+=group(part,"slide",.15+i*.15)
  if i<len(items)-1:
   b+=f'<rect class="flowdown" x="236" y="{y+h}" width="8" height="5" rx="1" fill="{T["accent"]}" style="animation-delay:{i*.2:.2f}s"/>'
  y+=h+12
 return svg(y-4,b,label,w=MW)

def marchitecture():
 return mlist("mapa",[
 ("TRABALHO","Dados e Customer Success",["Mais de 1.200 clientes","Análise de cancelamentos com IA","CS Summit, novembro de 2026"]),
 ("WEB","Sites e textos",["mwllo.dev: sites sob medida","kaua-melo.com: economia, tech e IA","Portfólio profissional"]),
 ("INTERATIVOS","Economia e história",["Mercado Vivo: simulação de mercado","Renasc: arte, história e estoicismo"]),
 ("DESKTOP","Apps próprios",["Orquestra: diagramas animados","Capturo: captura e gravação","Caderno: notas e tarefas"]),
 ("AGENTES","IA e automações",["skills: Claude, Cursor e Codex","WhatsApp MCP","dominio-mcp: somente leitura"])
 ])

def magents():
 return mlist("agentes e dados",[
 ("AGENTE","Integração de IA","Consulta por meio do MCP."),
 ("MCP","dominio-mcp","Servidor MCP somente leitura."),
 ("CONEXÃO","ODBC","Ligação com o banco de dados."),
 ("BANCO","SQL Anywhere","Banco consultado pelo dominio-mcp."),
 ("OUTROS PROJETOS","Agentes e skills",["whatsapp-mcp-decider","Skills para Claude, Cursor e Codex"])
 ])

def mhighlights():
 return mlist("destaques",[
 ("CS SUMMIT","Cancelamentos com IA","Análise de cancelamentos apresentada no CS Summit, em novembro de 2026."),
 ("ECONOMIA","Formação de preço","No Mercado Vivo, compradores e vendedores negociam em tempo real e o preço se forma sozinho."),
 ("WEB","Sites sob medida","No mwllo.dev, desenho e construo sites. Tem exemplos publicados em exemplos.mwllo.dev."),
 ("HISTÓRIA","Renascimento","O Renasc é um projeto interativo sobre arte, estoicismo e história econômica.")
 ])

def mpersonal():
 b=mh("fora do expediente")
 rows=[("time","Santos FC"),("jogos","Counter-Strike"),("leitura","Antifrágil, do Nassim Taleb"),("também","Anime, Economia, Renascimento e estoicismo")]
 y=66
 for i,(a,c) in enumerate(rows):
  d=.3+i*.4
  b+=typed(4,y,a,16,"a",d,cps=50)
  p,h=mp(4,y+28,c,36,20)
  b+=group(p,"fade",d+.25);y+=h+48
 return svg(y-22,b,"Interesses fora do expediente",w=MW)

def mcard(item,idx):
 slug,name,badge,url,desc,tags=item
 w=240
 b=rect(1,1,w-2,398,rx=8)
 b+=tx(13,27,badge,15,"a",bold=True)
 names=lines(name,15)
 # Keep portfolio domain readable by splitting at dots.
 if name=="portfolio.kaua-melo.com":names=["portfolio.","kaua-melo.com"]
 if name=="whatsapp-mcp-decider":names=["whatsapp-mcp-","decider"]
 y=58
 for n in names:
  b+=typed(13,y,n,22,"a",.2+(y-58)/28*.45,True,cps=40);y+=28
 y=max(y+12,116)
 p,h=mp(13,y,desc,19,17,"s",23)
 b+=p
 # Tags arranged vertically with wrapping.
 y2=max(y+h+20,310)
 for i in range(0,len(tags),2):
  b+=tx(13,y2," · ".join(tags[i:i+2]),15,"m")
  y2+=23
 return svg(400,group(b,"rise",.1+(idx%2)*.2),f"{name}: {desc}",w=w)

def mbutton(item,idx):
 _,label,sub,_=item
 w,h=240,112
 subs=lines(sub,18)
 if sub=="portfolio.kaua-melo.com":subs=["portfolio.","kaua-melo.com"]
 if sub=="contato@mwllo.dev":subs=["contato@","mwllo.dev"]
 b=rect(1,1,w-2,h-2)+f'<rect class="blink" x="13" y="17" width="11" height="11" rx="2" fill="{T["accent"]}"/>'
 b+=tx(33,28,label,19,bold=True)
 for i,su in enumerate(subs):b+=tx(13,59+i*23,su,17,"s")
 return svg(h,group(b,"rise",.15+idx*.1),f"{label}: {sub}",w=w)



def showcase_visual(slug):
 R=T["red"]
 def box(x,y,w,h,fill=None,stroke=None,rx=6):
  return rect(x,y,w,h,fill or T["bg"],rx,stroke or T["line"])
 def label(x,y,t,size=13,cls="s",anchor="middle",bold=False):
  return tx(x,y,t,size,cls,anchor,bold)
 def conn(path):
  return f'<path class="flow" d="{path}" fill="none" stroke="{T["accent"]}" stroke-width="2" stroke-dasharray="5 7"/>'
 b=box(0,0,400,280,T["bg"],T["line"],8)
 for gx in range(20,400,20):
  for gy in range(20,280,20):
   b+=f'<circle cx="{gx}" cy="{gy}" r="1" fill="{T["line"]}"/>'
 if slug=="mwllo":
  b+=box(30,25,340,230,T["chip"])
  for k in range(3):b+=f'<rect x="{45+k*14}" y="39" width="8" height="8" rx="1" fill="{R[3+k]}"/>'
  b+=f'<path d="M30,60 H370" stroke="{T["line"]}"/>'
  b+=label(50,101,"mwllo.dev",25,"a","start",True)
  b+=label(50,127,"sites sob medida",14,"s","start")
  for k in range(3):
   x=50+k*102
   b+=box(x,151,90,82,T["bg"])
   b+=f'<rect class="pulse" style="animation-delay:{k*.4}s" x="{x+12}" y="164" width="{66-k*10}" height="24" rx="3" fill="{R[3+k%3]}"/>'
   b+=f'<rect x="{x+12}" y="199" width="62" height="6" rx="2" fill="{R[2]}"/><rect x="{x+12}" y="213" width="43" height="6" rx="2" fill="{R[1]}"/>'
  b+=f'<path d="M0,0 L0,23 L6,17 L11,28 L16,25 L11,15 L21,14 Z" fill="{T["accent"]}" stroke="{T["bg"]}" stroke-width="1.5"><animateTransform attributeName="transform" type="translate" values="300,95;205,175;320,210;300,95" dur="3.6s" repeatCount="indefinite"/></path>'
 elif slug=="mercado-vivo":
  b+=label(200,40,"negociações em tempo real",14,"m")
  b+=box(20,70,112,65,T["chip"])+label(76,108,"compra",15,"t",bold=True)
  b+=box(268,70,112,65,T["chip"])+label(324,108,"venda",15,"t",bold=True)
  b+=conn("M132,102 H260")+conn("M200,135 V168")
  b+=box(140,78,120,50,T["chip"],T["accent"])+label(200,109,"troca",14,"a",bold=True)
  b+=box(115,168,170,64,T["chip"],R[4])+label(200,194,"preço",20,"a",bold=True)+label(200,217,"formado no mercado",12,"s")
  b+=f'<rect x="-5" y="-5" width="10" height="10" rx="2" fill="{R[5]}"><animateMotion path="M76,140 L132,140 L200,150 L200,168" dur="2s" repeatCount="indefinite"/></rect>'
  b+=f'<rect x="-5" y="-5" width="10" height="10" rx="2" fill="{R[5]}"><animateMotion path="M324,140 L268,140 L200,150 L200,168" dur="2s" repeatCount="indefinite"/></rect>'
 elif slug=="renasc":
  b+=f'<circle cx="200" cy="130" r="91" fill="none" stroke="{R[3]}" stroke-width="1.5" stroke-dasharray="3 6"/>'
  b+='<g><animateTransform attributeName="transform" type="rotate" from="0 200 130" to="360 200 130" dur="12s" repeatCount="indefinite"/>'
  b+=f'<rect x="195" y="34" width="10" height="10" rx="2" fill="{R[5]}"/><rect x="195" y="216" width="10" height="10" rx="2" fill="{R[4]}"/></g>'
  for k in range(4):
   b+=f'<ellipse cx="200" cy="130" rx="{72-k*21}" ry="72" fill="none" stroke="{R[3+k%3]}" stroke-width="1.4"/>'
  for yy,rx in [(130,72),(94,62),(166,62)]:
   b+=f'<ellipse cx="200" cy="{yy}" rx="{rx}" ry="9" fill="none" stroke="{R[3]}" stroke-width="1.2"/>'
  b+=label(55,135,"arte",13,"s")+label(343,135,"história",13,"s")+label(200,255,"Renascimento",15,"a",bold=True)
 elif slug=="orquestra":
  b+=conn("M200,78 V112 H103 V145")+conn("M200,112 H297 V145")+conn("M103,197 V222 H297 V197")
  b+=box(125,30,150,48,T["chip"],R[4])+label(200,60,"ideia",17,"a",bold=True)
  b+=box(35,145,136,52,T["chip"])+label(103,177,"diagrama",16,"t",bold=True)
  b+=box(229,145,136,52,T["chip"])+label(297,177,"apresentação",16,"t",bold=True)
  b+=f'<rect class="pulse" x="193" y="215" width="14" height="14" rx="2" fill="{R[5]}"/>'
  b+=label(200,256,"quadro branco local",13,"m")
 elif slug=="capturo":
  b+=box(43,30,314,180,T["chip"])
  for k in range(3):b+=f'<rect x="{58+k*14}" y="44" width="8" height="8" rx="1" fill="{R[3+k]}"/>'
  b+=f'<path d="M75,88 V70 H95 M305,70 H325 V88 M325,170 V188 H305 M95,188 H75 V170" fill="none" stroke="{T["accent"]}" stroke-width="2.5"/>'
  for k,w in enumerate([170,200,135,180]):
   b+=f'<rect x="98" y="{88+k*22}" width="{w}" height="8" rx="2" fill="{R[2+k%2]}"/>'
  b+=f'<rect x="80" y="73" width="240" height="3" fill="{R[5]}"><animate attributeName="y" values="73;185;73" dur="3s" repeatCount="indefinite"/></rect>'
  for k,t in enumerate(["tela","OCR","GIF","vídeo"]):
   x=43+k*81
   b+=box(x,229,71,30,T["chip"])+label(x+35.5,249,t,13,"s")
 elif slug=="skills":
  for k,t in enumerate(["Claude","Cursor","Codex"]):
   x=22+k*126
   b+=conn(f"M200,112 V153 H{x+52} V185")
   b+=box(x,185,104,49,T["chip"],R[3])+label(x+52,215,t,15,"t",bold=True)
  b+=box(115,35,170,77,T["chip"],R[4])+label(200,69,"skills",25,"a",bold=True)+label(200,94,"coleção aberta",13,"s")
  b+=f'<rect class="pulse" x="194" y="147" width="12" height="12" rx="2" fill="{R[5]}"/>'
 return b

def showcase(mobile=False):
 by={it[0]:it for it in SITES+TOOLS}
 order=["mwllo","mercado-vivo","renasc","orquestra","capturo","skills"]
 items=[by[k] for k in order]
 urls=["mwllo.dev","mercadovivo.kaua-melo.com","renasc.kaua-melo.com","github.com/meninbom/orquestra","github.com/meninbom/capturo","github.com/meninbom/skills"]
 n=len(items);total=n*4
 w,h=(480,812) if mobile else (960,476)
 b=rect(1,1,w-2,h-2,T["chip"],10)
 b+=f'<path d="M1,47 H{w-1}" stroke="{T["line"]}"/>'
 for k in range(3):
  b+=f'<rect x="{20+k*16}" y="19" width="10" height="10" rx="2" fill="{T["red"][3+k]}"/>'
 def cycle(i,content):
  start=i/n;end=(i+1)/n;fade=.28/total
  if i==0:
   times=[0,end-fade,end,1];vals=[1,1,0,0]
  elif i==n-1:
   times=[0,start,start+fade,1-fade,1];vals=[0,0,1,1,0]
  else:
   times=[0,start,start+fade,end-fade,end,1];vals=[0,0,1,1,0,0]
  kt=";".join(f"{t:.4f}" for t in times);vs=";".join(str(v) for v in vals)
  return f'<g opacity="{1 if i==0 else 0}"><animate attributeName="opacity" values="{vs}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>{content}</g>'
 x0=20 if mobile else 22; fullw=440 if mobile else 916; yy=787 if mobile else 450
 b+=rect(x0,yy,fullw,4,T["line"],2,T["line"])
 if not mobile:
  for i,it in enumerate(items):
   x=22+i*916/n
   b+=tx(x+916/n/2,425,it[1],13,"s","middle")
 else:
  for i,it in enumerate(items):
   r,c=divmod(i,2);x=20+c*224;y=642+r*44
   b+=rect(x,y,216,36,T["bg"],5)+tx(x+108,y+24,it[1],16,"s","middle")
 for i,it in enumerate(items):
  slug,name,badge,url,desc,tags=it
  slide=""
  if not mobile:
   slide+=tx(480,29,urls[i],13,"m","middle")+tx(w-22,29,f"0{i+1} / 0{n}",12,"a","end")
   slide+=tx(28,94,badge.upper(),13,"a",bold=True)+tx(28,139,name,31,"t",bold=True)
   desc_svg,_=para(28,181,desc,43,16,"s",25)
   slide+=desc_svg
   x=28
   for tg in tags:
    tw=len(tg)*8+25
    slide+=rect(x,307,tw,29,T["bg"],5)+tx(x+tw/2,326,tg,12.5,"s","middle")
    x+=tw+9
   slide+='<g transform="translate(490,72) scale(1.1)">'+showcase_visual(slug)+'</g>'
   tx0=22+i*916/n
   slide+=f'<path d="M{tx0+20:.1f},436 H{tx0+916/n-20:.1f}" stroke="{T["accent"]}" stroke-width="2"/>'
  else:
   slide+=tx(458,30,f"0{i+1}/0{n}",16,"a","end")
   slide+=tx(22,81,badge.upper(),16,"a",bold=True)+tx(22,120,name,30,"t",bold=True)
   slide+=tx(22,151,urls[i],16,"m")
   desc_svg,_=mp(22,190,desc,35,19,lh=27)
   slide+=desc_svg
   slide+='<g transform="translate(20,313) scale(1.1)">'+showcase_visual(slug)+'</g>'
   r,c=divmod(i,2);x=20+c*224;y=642+r*44
   slide+=rect(x,y,216,36,T["bg"],5,T["accent"])+tx(x+108,y+24,name,16,"a","middle",True)
  slide+=f'<rect x="{x0}" y="{yy}" width="{fullw*(i+1)/n:.1f}" height="4" rx="2" fill="{T["accent"]}"/>'
  b+=cycle(i,slide)
 return svg(h,b,"Vitrine animada: mwllo.dev, Mercado Vivo, Renasc, Orquestra, Capturo e skills",w=w)


def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--refresh",action="store_true")
 args=ap.parse_args()
 d=refresh() if args.refresh else json.loads(DATA.read_text(encoding="utf-8"))
 OUT.mkdir(parents=True,exist_ok=True)
 generated={}
 def save(stem,fn):
  names={}
  global T
  for theme in ("dark","light"):
   T=THEMES[theme]
   content=fn()
   ET.fromstring(content)
   digest=hashlib.sha256(content.encode()).hexdigest()[:8]
   name=f"{stem}-{theme}.{digest}.svg"
   generated[name]=content
   names[theme]=name
  return names
 def pic(stem,fn,alt,width="100%",mobile=None):
  names=save(stem,fn)
  extra=""
  if mobile:
   m=save(stem+"-mobile",mobile)
   extra=(f'<source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="./assets/profile/{m["light"]}" />'
          f'<source media="(max-width: 600px)" srcset="./assets/profile/{m["dark"]}" />')
  return (f'<picture>{extra}<source media="(prefers-color-scheme: light)" srcset="./assets/profile/{names["light"]}" />'
          f'<img src="./assets/profile/{names["dark"]}" width="{width}" alt="{escape(alt,quote=True)}" /></picture>')
 blocks=[]
 def add(s):blocks.append(f'<p align="center">\n{s}\n</p>')
 mobile_map={
 "hero":mhero,"sobre":mabout,"indicadores":mmetrics,"stack":mstack,
 "stats":lambda:mstats(d),"contribuicoes":lambda:mstreak(d),"mapa":marchitecture,
 "agentes":magents,"destaques":mhighlights,"interesses":mpersonal}
 def full(stem,fn,alt):add(pic(stem,fn,alt,mobile=mobile_map.get(stem)))
 def section(stem,label,cmd):add(pic(stem,lambda:svg(42,head(label,cmd),label),label,mobile=lambda:svg(43,mh(label),label,w=MW)))
 full("hero",hero,"Kauã Melo · CS Leader, dados, IA e web")
 full("sobre",about,"Sobre Kauã Melo: Customer Success, CS Summit, UEL, mwllo.dev e projetos próprios")
 full("indicadores",metrics,"Mais de 1.200 clientes, aproximadamente R$ 2 milhões em MRR, retenção de receita de 95% ou mais em 2026")
 full("stack",stack,"Stack: "+", ".join(l for _,l in STACK))
 full("stats",lambda:stats(d),"Estatísticas do GitHub e linguagens dos repositórios públicos")
 full("contribuicoes",lambda:streak(d),"Calendário de contribuições do GitHub nos últimos 12 meses")
 full("mapa",architecture,"Mapa das áreas e projetos")
 full("agentes",agents,"Como o dominio-mcp consulta o banco SQL Anywhere somente para leitura")
 full("destaques",highlights,"Destaques: CS Summit, Mercado Vivo, mwllo.dev e Renasc")
 section("vitrine","vitrine","open https://portfolio.kaua-melo.com")
 add('<a href="https://portfolio.kaua-melo.com">'+pic("vitrine-projetos",showcase,"Vitrine animada: mwllo.dev, Mercado Vivo, Renasc, Orquestra, Capturo e skills",mobile=lambda:showcase(True))+'</a>')
 blocks.append('<p align="center"><sub>Alguns projetos meus. Tem mais no <a href="https://portfolio.kaua-melo.com">portfólio</a> e em <a href="https://exemplos.mwllo.dev">exemplos.mwllo.dev</a>.</sub></p>')
 for stem,label,cmd,items in [
  ("projetos","projetos","ls ~/sites",SITES),
  ("ferramentas","open source","ls ~/ferramentas",TOOLS)]:
  section(stem,label,cmd)
  if stem=="ferramentas":
   blocks.append('<p align="center">Fiz essas ferramentas para uso próprio e deixei o código aberto.</p>')
  cards=[f'<a href="{it[3]}">{pic("card-"+it[0],lambda it=it,i=i:card(it,i),it[1]+": "+it[4],"49%",mobile=lambda it=it,i=i:mcard(it,i))}</a>' for i,it in enumerate(items)]
  add("\n".join(cards))
 full("interesses",personal,"Fora do expediente: Santos FC, Counter-Strike, anime, livros, Renascimento e estoicismo")
 section("contato","contato","whoami")
 add("\n".join(f'<a href="{it[3]}">{pic("btn-"+it[0],lambda it=it,i=i:button(it,i),it[1]+": "+it[2],"49%",mobile=lambda it=it,i=i:mbutton(it,i))}</a>' for i,it in enumerate(CONTACTS)))
 blocks.append("""### O que eu faço

Sou o Kauã Melo, moro em Londrina e estudo Ciências Econômicas na UEL. Lidero Customer Success numa carteira de mais de 1.200 clientes, a maioria escritórios de contabilidade, com cerca de R$ 2 milhões em MRR.

Nos meus horários livres, toco o [mwllo.dev](https://mwllo.dev) e escrevo no [kaua-melo.com](https://kaua-melo.com) sobre economia, tecnologia, IA e CS. Também faço aplicativos para resolver problemas meus, e alguns estão [abertos aqui no GitHub](https://github.com/meninbom?tab=repositories).

<sub>Customer Success lead, economics student at UEL and web builder based in Londrina, Brazil.</sub>

Para falar comigo: [contato@mwllo.dev](mailto:contato@mwllo.dev).""")
 for old in OUT.glob("*.svg"):
  if old.name not in generated:old.unlink()
 for name,content in generated.items():(OUT/name).write_text(content,encoding="utf-8")
 (ROOT/"README.md").write_text("\n\n".join(blocks)+"\n",encoding="utf-8")

if __name__=="__main__":
 main()
