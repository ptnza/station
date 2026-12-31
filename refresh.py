"""Refreshes the homepage's data.json and img/. Usage: python3 refresh.py SITE_DIR
Needs Pillow and ffmpeg. Set RAINDROP_TOKEN to save bookmarks too, for a site that can't load them live.
Pictures already in data.json are kept without fetching them again; changes.json lists the img/ files to add and remove."""
import json,re,html,io,sys,os,shutil,tempfile,subprocess,urllib.request,datetime as D
from concurrent.futures import ThreadPoolExecutor as T
from itertools import zip_longest
from urllib.parse import urlparse,quote
from PIL import Image,ImageStat,ImageChops
OUT=sys.argv[1]; IMG=os.path.join(OUT,'img'); os.makedirs(IMG,exist_ok=True)
NOW=D.datetime.now(D.timezone.utc)
# Are.na boards per picture row. motion: only GIFs and videos, which play on hover.
BOARDS=dict(
 ui=(True,20,['ui-delicatessenwinkel','expensive-ui','ui-motion-ziakzcwhd1a','web-ui-1-aby1sqbgi']),
 viz=(True,27,['chart-diagrams','data-vis-o7811jb8xfq','big-data-dqmx7uhmlfi']),
 brand=(False,28,['brand-guidelines-dg6dmrkc2zk','branding-social','brand-identity-system','brand-identity-hjfjl1dr_iy']))
# Raindrop folders a public site may show, by path, with their highlight. Anything not listed stays private, and so does a folder that gets renamed or moved.
CURATED={'Creatives/Studio':'work','Creatives/Motion':'work','Creatives/Data Viz':'work','Of Note':'to-read','Curations/Galleries':'to-read','Curations/Directories':'',
 'Useful/Tools':'to-use','Useful/Dev':'to-use','Useful/AI':'','Useful/Reading':'','Resources/Type Foundries':'assets','Resources/Mockups':'assets','Resources/Books':'assets'}
TOKEN=os.environ.get('RAINDROP_TOKEN','').strip()
FF=shutil.which('ffmpeg')
if not FF:
    try: import imageio_ffmpeg; FF=imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: sys.exit('needs ffmpeg: pip install imageio-ffmpeg')
# stock portraits, a logo sheet, ads and scenes with no data in them: add an Are.na block id to hide it for good
NOT={46515310,46514698,44956685,49989824,54481636,54481611,54481608,54481604,54481526,52547815,52417617,23060484}
def get(u,head=False):
    a=['curl','-sSf','--max-time','25','-A','homepage-refresh']+(['-o','/dev/null','-w','%{redirect_url}'] if head else [])+[u]
    return subprocess.run(a,capture_output=True,check=True).stdout
def J(u): return json.loads(get(u))
def dom(u): return re.sub(r'^www\w?\.','',urlparse(u).hostname or '')
def clean(s): 
    s=re.sub(r'\s+',' ',re.sub('<[^>]+>','',html.unescape(html.unescape(s or '').replace('<![CDATA[','').replace(']]>','')))).strip()
    s=re.sub(r'(^|[\s(\[])"',r'\1“',s).replace('"','”')
    return re.sub(r"(^|[\s(\[])'",r'\1‘',s).replace("'",'’')
def short(s,n=120):
    """Whole sentences if they fit, else cut at a word."""
    s=clean(s); s=re.sub(r'^[^\w“"\'(]+','',s)
    if len(s)<=n: return s
    out=''
    for p in re.split(r'(?<=[.!?])\s+',s):
        if len(out)+len(p)+1>n: break
        out=(out+' '+p).strip()
    return out if len(out)>25 else s[:n].rsplit(' ',1)[0].rstrip(',;:–—- ')+'…'
def full(s): return re.sub(r'^[^\w“"\'(]+','',clean(s))[:400]   # the whole description, for the scrolling row
def hn():
    with T(12) as t: it=list(t.map(lambda i:J(f'https://hacker-news.firebaseio.com/v0/item/{i}.json'),J('https://hacker-news.firebaseio.com/v0/topstories.json')[:30]))
    out=[]
    for x in it:
        u=(x or {}).get('url')
        if not u or len(out)==10: continue
        t=clean(re.sub(r'^(Show|Launch) HN: ','',x['title'])); d=dom(u); s=''
        m=re.split(r'\s[–—]\s',t,maxsplit=1)
        if len(m)==2 and len(m[0])<40: t,s=m
        g=re.match(r'https://github\.com/([^/]+/[^/#?]+)',u)
        if g and not s:
            try: s=J('https://api.github.com/repos/'+g[1]).get('description') or ''
            except Exception: pass
        out.append(dict(t=t,u=u,d=d,s=short(s) or d,f=full(s) or d))
    return out
def link(t,u,d): return dict(t=clean(t),u=clean(u),s=short(d),f=full(d))
def feed(u,item='item'):
    """One getter per entry, for reading a tag's text."""
    return [lambda k,m=m:(re.search(rf'<{k}\b[^>]*>(.*?)</{k}>',m,re.S) or ['',''])[1] for m in re.findall(rf'<{item}>(.*?)</{item}>',get(u).decode(),re.S)]
def desengs():
    ts=get('https://raw.githubusercontent.com/remvze/desengs/HEAD/src/data/resources.ts').decode()
    f=lambda b,k:(re.search(k+r":\s*(['\"])(.*?)(?<!\\)\1,",b,re.S) or ['']*3)[2].replace("\\'","'")
    a=[link(f(b,'title'),f(b,'url'),f(b,'description')) for b in re.findall(r'\{\s*date:.*?\n  \}',ts,re.S)][::-1]
    return [i for i in a if i['s']]
def hoverstates():
    """Posts in bursts, so a different two of its 25 latest sites show each day."""
    n=J('https://www.hoverstat.es/page-data/index/page-data.json')['result']['data']['allFeatures']['nodes']
    h=[link(x['title'],x['websiteUrl'],x['description']['description']) for x in n if x.get('websiteUrl') and x.get('description')]
    k=NOW.toordinal()*2%max(1,len(h)); return h[k:]+h[:k]
def nicethat():
    """Minus the career advice, and one at a time from any series ("Review of the Year: ...")."""
    b,series=[],set()
    for g in feed('https://feeds2.feedburner.com/itsnicethat/SlXC','entry'):
        t,u=clean(g('title')),clean(g('id')); k=t.split(':')[0]
        if 'Career' in t or ':' in t and k in series or not u.startswith('https://www.itsnicethat.com/'): continue
        series.add(k); b.append(link(t,u,g('summary')))
    return b
def brandidentity():
    """The description is a picture, the intro, then a "read more" link: keep the intro."""
    return [link(g('title'),g('link'),next((p for p in re.findall(r'<p>(.*?)</p>',html.unescape(g('description')),re.S) if not p.startswith('<a ')),'')) for g in feed('https://the-brandidentity.com/rss.xml')]
def minimal():
    """No descriptions, so its tags stand in."""
    out=[]
    for m in re.findall(r'<item>(.*?)</item>',get('https://minimal.gallery/feed/').decode(),re.S):
        g=lambda k:(re.search(rf'<{k}>(.*?)</{k}>',m,re.S) or ['',''])[1]
        tags=[c for c in map(clean,re.findall(r'<category>(.*?)</category>',m,re.S)) if c!='Uncategorized']
        out.append(link(g('title'),g('link'),', '.join(tags[:3])))
    return out
def design():
    """One from each source in turn. If a source is down, the others fill its place."""
    lists=[]
    for f in (desengs,brandidentity,hoverstates,nicethat,minimal):
        try:
            got=f()[:10]
            if not got: raise ValueError('nothing came back')
            lists.append(got)
        except Exception as e: print('  ',f.__name__,'failed:',e)
    out,seen=[],set()
    for p in [v for z in zip_longest(*lists) for v in z if v]:
        k=p['t'].lower()
        if k in seen or not p['u'].startswith('http') or len(out)==10: continue
        p['d']=dom(p['u']); seen.add(k); out.append(p)
    if len(out)<10: raise ValueError('too few design links')
    return out
SKIP=re.compile(r'\b(skills?|agents?|agentic|prompts?|claude|codex|cursor|llm|vibe|awesome|ai|mcp)\b',re.I)
def github():
    since=(NOW-D.timedelta(days=90)).date(); out={}
    for t in ['typography','creative-coding','generative-art','webgl','data-visualization','svg']:
        for r in J('https://api.github.com/search/repositories?sort=stars&per_page=15&q='+quote(f'topic:{t} stars:>150 created:>{since}'))['items']:
            d=r['description'] or ''
            if not d or SKIP.search(d+' '+r['name'].replace('-',' ')) or not d.isascii() and re.search(r'[\u0400-\uffff]',re.sub(r'[\U00002010-\U00002bff\ufe0f]','',d)): continue
            out.setdefault(r['full_name'],(t,dict(t=r['name'],u=r['html_url'],d='github.com',s=short(d,100),f=full(d),l=r['language'] or '')))
    # one per topic first, so a single trend can't fill the row
    pick,used=[],set()
    for t,v in out.values():
        if t not in used: used.add(t); pick.append(v)
    pick+=[v for _,v in out.values() if v not in pick]
    return pick[:10]
def moving(b):
    a,im=b.get('attachment') or {},b.get('image') or {}
    if 'video' in (a.get('content_type') or ''): return a['url'],a.get('file_size') or 0
    if im.get('content_type')=='image/gif': return im['src'],im.get('file_size') or 0
def flat(i): return ImageStat.Stat(i.convert('L').resize((64,64))).stddev[0]
def look(id):
    """A 64-bit sketch of the picture, to spot the same one saved twice."""
    p=list(Image.open(f'{IMG}/{id}.jpg').convert('L').resize((9,8)).getdata()); return '%016x'%sum((p[r*9+c]>p[r*9+c+1])<<(r*8+c) for r in range(8) for c in range(8))
def still(b):
    i=Image.open(io.BytesIO(get(b['image']['medium']['src']))).convert('RGB')
    if flat(i)<22: return                      # nearly blank
    w,h=i.size; L=lambda x,y:sum(i.getpixel((x,y)))
    if max(L(1,1),L(w-2,1),L(1,h-2),L(w-2,h-2))<60 and L(w//2,2)>500 and L(2,h//2)>500:  # rounded corners flattened to black
        c=int(min(w,h)*.02); i=i.crop((c,c,w-c,h-c))
    i.thumbnail((640,640)); i.save(f"{IMG}/{b['id']}.jpg",quality=80,optimize=True,progressive=True)
    return True
def clip(b):
    """A silent square loop of up to 6 s, and a still of its first frame. It starts on the fullest frame, since many begin blank."""
    u,_=moving(b)
    with tempfile.TemporaryDirectory() as t:
        src,out=t+'/in',f"{IMG}/{b['id']}"
        open(src,'wb').write(get(u)); sq="crop='min(iw,ih)':'min(iw,ih)'"
        run=lambda *a:subprocess.run([FF,'-v','error','-y','-threads','2',*a],capture_output=True,check=True,timeout=90).stdout
        raw=run('-t','20','-i',src,'-vf',f'{sq},scale=64:64,fps=5','-f','rawvideo','-pix_fmt','gray','-')
        F=[Image.frombytes('L',(64,64),raw[k:k+4096]) for k in range(0,len(raw)-4095,4096)]
        if len(F)<5: return                    # under a second
        sd=[ImageStat.Stat(f).stddev[0] for f in F]; k=max(range(len(F)),key=lambda n:sd[n])
        n=min(30,len(F)); W=[F[(k+x)%len(F)] for x in range(n)]
        mv=sum(ImageStat.Stat(ImageChops.difference(W[0],f)).mean[0] for f in W)/n
        if sd[k]<22 or mv<2: return            # nearly blank, or barely moves
        run('-stream_loop','1','-i',src,'-ss',str(k/5),'-t',str(n/5),'-an','-vf',f'{sq},scale=448:448:flags=lanczos,fps=24,format=yuv420p','-c:v','libx264','-crf','29','-preset','slow','-movflags','+faststart',out+'.mp4')
        run('-i',out+'.mp4','-frames:v','1','-q:v','4',out+'.jpg')
        if os.path.getsize(out+'.mp4')>1500000: os.remove(out+'.mp4'); os.remove(out+'.jpg'); return
    return True
def pictures(prev):
    had={p['id']:p for g in prev.values() if isinstance(g,list) for p in g} if 'brand' in prev else {}
    def one(a):
        s,mo,n=a; api='https://api.are.na/v3/channels/'+s; name=clean(re.sub(r'[^\w\s/&*-]','',J(api).get('title',s))).strip('* '); got=[]
        for b in J(api+'/contents?per=100&sort=created_at_desc')['data']:
            if len(got)==n: break
            im=b.get('image') or {}; m=moving(b)
            if b['id'] in NOT or b['type'] not in ('Image','Attachment') or not .6<=(im.get('aspect_ratio') or 0)<=1.9: continue
            if re.search(r'\bmaps?\b',b.get('title') or '',re.I) or bool(m)!=mo or m and m[1]>16e6: continue
            if b['id'] in had: got.append(dict(had[b['id']],c=name)); continue
            try: ok=clip(b) if mo else still(b)
            except Exception: ok=False
            if ok: got.append(dict(id=b['id'],c=name,h=look(b['id'])))
        return got
    jobs=[(k,(s,mo,-(-n//len(S)))) for k,(mo,n,S) in BOARDS.items() for s in S]
    with T(6) as t: R=list(t.map(lambda a:one(a[1]),jobs))
    out,seen={k:[] for k in BOARDS},[]
    for (k,_),g in zip(jobs,R):
        for p in g:
            if all(p['id']!=q['id'] and bin(int(p['h'],16)^int(q['h'],16)).count('1')>6 for q in seen): seen.append(p); out[k].append(p)
    assert all(len(v)>=5 for v in out.values()),{k:len(v) for k,v in out.items()}
    return out
def raindrop(p):
    q=urllib.request.Request('https://api.raindrop.io/rest/v1/'+p,headers={'Authorization':'Bearer '+TOKEN,'User-Agent':'homepage-refresh'})
    with urllib.request.urlopen(q,timeout=25) as a: d=json.load(a)
    if not d.get('result'): raise ValueError('Raindrop said no')
    return d['items']
def curated():
    """The newest 95 links from the folders in CURATED. Other folders are never asked for."""
    C={c['_id']:c for c in raindrop('collections')+raindrop('collections/childrens')}
    def where(c):
        up=(c.get('parent') or {}).get('$id'); return (where(C[up])+'/' if up in C else '?/' if up else '')+c['title']
    L=[]
    for i,c in C.items():
        w=where(c)
        if w not in CURATED: continue
        for n in (0,1):
            got=raindrop(f'raindrops/{i}?perpage=50&page={n}&sort=-created')
            L+=[dict(title=b['title'],link=b['link'],c=c['title'],k=CURATED[w],at=b['created']) for b in got if (b.get('collection') or {}).get('$id')==i]
            if len(got)<50: break
    out,seen=[],set()
    for b in sorted(L,key=lambda b:b['at'],reverse=True):
        if not re.match('https?://',b['link']) or re.search(r'(^|\.)are\.na$',dom(b['link'])) or b['link'] in seen: continue
        seen.add(b['link']); del b['at']; out.append(b)
    return out[:95]
path=os.path.join(OUT,'data.json'); old=json.load(open(path)) if os.path.exists(path) else {}
new=dict(old,updated=NOW.isoformat(timespec='seconds'))
may={w.split('/')[-1] for w in CURATED}; new['curated']=[b for b in old.get('curated',[]) if b['c'] in may]   # yesterday's, minus folders since taken off the list
if not TOKEN: del new['curated']
for k,f in dict(hn=hn,design=design,github=github,pics=lambda:pictures(old.get('pics',{})),**(dict(curated=curated) if TOKEN else {})).items():
    try:
        v=f(); assert len(v)>=3; new[k]=v; print(k,'ok')
    except Exception as e: print(k,'kept previous:',repr(e)[:160])   # one dead source never empties the page
json.dump(new,open(path,'w'),ensure_ascii=False,indent=1)
def files(d): return {f"img/{p['id']}.{x}" for k,g in d.get('pics',{}).items() for p in g for x in (('jpg','mp4') if BOARDS.get(k,(0,))[0] else ('jpg',))}
a,b=files(old),files(new)
for f in os.listdir(IMG):
    if 'img/'+f not in b: os.remove(os.path.join(IMG,f))
json.dump(dict(add=sorted(b-a),remove=sorted(a-b)),open(os.path.join(os.path.dirname(os.path.abspath(OUT)),'changes.json'),'w'),indent=1)
