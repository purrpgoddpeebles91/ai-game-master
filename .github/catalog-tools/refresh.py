"""Collect public metadata from bounded upstream views; merge by stable source identity."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit,urlunsplit,urljoin
from urllib.request import urlopen,Request
from xml.etree import ElementTree
from pathlib import Path
import hashlib,json,os,re,sys
SITE=Path(__file__).resolve().parents[2]
ARCHIVE=SITE/'catalog'; DATA='window.AGM_CATALOG_CHUNKS.push('; MANIFEST='window.AGM_CATALOG_FILES='
LOG_LIMIT=2000
LOG_POLICY='First-seen listing metadata and source links only; no game files, screenshots, video, full descriptions or reviews are mirrored. Upstream rights and media terms remain with each source.'
FEEDS=[('Browser / itch.io','itch.io','https://itch.io/games/newest/platform-web.xml'),('PICO-8','itch.io','https://itch.io/games/newest/free/platform-web/tag-pico-8.xml'),('TIC-80','itch.io','https://itch.io/games/newest/free/platform-web/tag-tic-80.xml'),('WASM-4','itch.io','https://itch.io/games/newest/tag-wasm-4.xml'),('PC / Steam','Steam','https://store.steampowered.com/feeds/newreleases.xml')]
# Publisher-provided RSS browse feeds: tags are source labels, not verified platform compatibility.
FEEDS += [(label, 'itch.io', f'https://itch.io/games/newest/platform-web/tag-{tag}.xml')
          for label, tag in [('PICO-8','pico-8'),('TIC-80','tic-80'),('WASM-4','wasm-4'),
            ('Bitsy','bitsy'),('GB Studio','gb-studio'),('MicroStudio','microstudio'),
            ('PuzzleScript','puzzlescript'),('Twine','twine'),('LowRes NX','lowres-nx'),
            ('Pixel Vision 8','pixel-vision-8'),('Pyxel','pyxel'),('Fantasy console (tag)','fantasy-console')]]
EMUS={'libretro/RetroArch':'RetroArch','mamedev/mame':'MAME','ares-emulator/ares':'ares','mgba-emu/mgba':'mGBA','dolphin-emu/dolphin':'Dolphin','PCSX2/pcsx2':'PCSX2','hrydgard/ppsspp':'PPSSPP','RPCS3/rpcs3':'RPCS3','stenzek/duckstation':'DuckStation'}

def get(url):
 req=Request(url,headers={'User-Agent':'AI-Game-Master (public metadata index)','Accept':'application/json' if '/repos/' in url else '*/*'})
 token=os.environ.get('AGM_GITHUB_TOKEN')
 if token and url.startswith('https://api.github.com/repos/'):
  req.add_unredirected_header('Authorization','Bearer '+token)
 with urlopen(req,timeout=16) as r:
  raw=r.read(2_000_001)
  if len(raw)>2_000_000: raise ValueError('response exceeded fetch safety budget')
  return raw.decode('utf8')
def safe(url,hosts):
 if url.startswith('http://'):url='https://'+url[7:]
 u=urlsplit(url)
 if not any(u.hostname==host or host.startswith('.') and (u.hostname or '').endswith(host) for host in hosts) or u.scheme!='https' or u.username or u.password:return ''
 return urlunsplit((u.scheme,u.netloc,u.path.rstrip('/'),'',''))
def row(title,platform,provider,url,date='',detail=''):
 key=('itch-web:' if provider=='itch.io' else 'steam:' if provider=='Steam' else provider+':')+url
 return [key,title.strip()[:240],platform,provider,url,date,detail]
def rss(spec):
 platform,provider,url=spec
 out=[]
 for item in ElementTree.fromstring(get(url)).findall('./channel/item'):
  title=item.findtext('title','');href=safe(item.findtext('link','').strip(), ['.itch.io'] if provider=='itch.io' else ['store.steampowered.com'])
  if provider=='Steam':
   match=re.search(r'https?://store\.steampowered\.com/app/(\d+)(?:/|[\"\'])',item.findtext('description',''))
   if not match or not title.startswith('Now Available on Steam - '):continue
   href='https://store.steampowered.com/app/'+match[1];title=title.removeprefix('Now Available on Steam - ')
  if not href or not title.strip():continue
  try: date=parsedate_to_datetime(item.findtext('pubDate')).astimezone(timezone.utc).date().isoformat()
  except (ValueError,TypeError,AttributeError):date=''
  out.append(row(title,platform,provider,href,date))
 return out
class CartParser(HTMLParser):
 def __init__(self,prefix): super().__init__();self.prefix=prefix;self.path='';self.title='';self.items={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a': self.path=a.get('href',''); self.path=self.path if re.fullmatch(self.prefix,self.path) else '';self.title=''
  if tag=='img' and self.path and a.get('alt','') not in ('','...'):self.title=a['alt']
 def handle_endtag(self,tag):
  if tag=='a' and self.path:
   self.items.setdefault(self.path,self.title or self.path.split('/')[-1].replace('-',' ').replace('_',' '));self.path='';self.title=''
def carts(url,platform,regex):
 p=CartParser(regex);p.feed(get(url))
 return [row(title,platform,platform,urljoin(url,path)) for path,title in p.items.items()]
def emulator(repo,name):
 # GitHub's public releases Atom feed also covers projects such as Dolphin that
 # publish tagged releases without a GitHub API 'latest release' object.
 feed_url=f'https://github.com/{repo}/releases.atom'
 root=ElementTree.fromstring(get(feed_url))
 ns={'atom':'http://www.w3.org/2005/Atom'}
 entries=root.findall('./atom:entry',ns)
 if not entries:raise ValueError('GitHub releases feed returned no entries')
 entry=entries[0]
 tag=(entry.findtext('atom:title','',ns) or '').strip()
 href=next((link.get('href','') for link in entry.findall('atom:link',ns) if link.get('rel')=='alternate'), '')
 u=safe(href,['github.com'])
 expected=f'https://github.com/{repo}/releases/tag/'
 if not tag or not u.startswith(expected):raise ValueError('GitHub release feed entry did not match the configured repository')
 updated=(entry.findtext('atom:updated','',ns) or '').strip()
 try: date=datetime.fromisoformat(updated.replace('Z','+00:00')).astimezone(timezone.utc).date().isoformat()
 except (ValueError,TypeError):date=''
 return [row(f'{name} {tag}','Emulators','GitHub Releases',u,date,name)]
def read(path,pre,suffix):
 text=path.read_text(); assert text.startswith(pre) and text.rstrip().endswith(suffix),path
 return json.loads(text[len(pre):].rstrip().removesuffix(suffix))
def write(path,pre,value,suffix):
 text=pre+json.dumps(value,ensure_ascii=True,separators=(',',':'))+suffix+'\n'
 if not path.exists() or path.read_text()!=text:path.write_text(text)
def bucket(row):return hashlib.sha256(row[0].encode()).hexdigest()[:1]
def main():
 ARCHIVE.mkdir(exist_ok=True)
 legacy=[f for f in ARCHIVE.glob('*.js') if re.fullmatch(r'[0-9a-f]{2}\.js',f.name)]
 old={r[0]:r for f in legacy for r in read(f,DATA,');')}
 for f in sorted(ARCHIVE.glob('*.json')):
  if re.fullmatch(r'[0-9a-f]\.json',f.name):
   old.update((r[0],r) for r in json.loads(f.read_text()))
 jobs=[(f[2],rss,(f,)) for f in FEEDS]+[('WASM-4 gallery',carts,('https://wasm4.org/play/','WASM-4 Gallery',r'/play/[a-zA-Z0-9-]+/?')),('TIC-80 recent',carts,('https://tic80.com/play/games/recent','TIC-80 Gallery',r'/dev/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+/?'))]+[(repo,emulator,(repo,name)) for repo,name in EMUS.items()]
 log_path=ARCHIVE/'discovery-log.json'
 if log_path.exists():
  log=json.loads(log_path.read_text())
  if log.get('schemaVersion')!=1 or not isinstance(log.get('entries'),list):raise ValueError('Discovery log schema is invalid; inspect it before refresh')
 else: log={'schemaVersion':1,'policy':LOG_POLICY,'entries':[]}
 logged={e.get('id') for e in log['entries'] if isinstance(e,dict) and isinstance(e.get('id'),str)}
 additions=[];errors=0
 with ThreadPoolExecutor(max_workers=5) as pool:
  for (name,_,_),future in zip(jobs,[pool.submit(fn,*a) for _,fn,a in jobs]):
   try:
    batch=future.result();
    if not batch:raise ValueError('upstream returned zero eligible records')
    for r in batch:
     prev=old.get(r[0]);
     if prev and prev[3]=='itch.io' and prev[2]!='Browser / itch.io' and r[2] in ('Browser / itch.io', 'Fantasy console (tag)'):continue
     if r[0] not in old and r[0] not in logged:
      additions.append({'id':r[0],'title':r[1],'platform':r[2],'provider':r[3],'url':r[4],'sourceDate':r[5],'firstSeen':datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z')})
      logged.add(r[0])
     old[r[0]]=r
    print(f'{name}: {len(batch)} valid records seen')
   except Exception as e: errors+=1;print(f'{name}: {type(e).__name__}: {e}',file=sys.stderr)
 if errors==len(jobs):raise SystemExit('All upstream sources unavailable; retained snapshot unchanged')
 groups={}
 for r in old.values():groups.setdefault(bucket(r),[]).append(r)
 for k,rows in groups.items():write(ARCHIVE/(k+'.json'),'',sorted(rows),'')
 write(ARCHIVE/'index.json','',{'count':len(old),'shards':sorted(groups)},'')
 if additions:
  log['policy']=LOG_POLICY
  log['entries']=(log['entries']+additions)[-LOG_LIMIT:]
 write(log_path,'',log,'')
 for f in legacy+[ARCHIVE/'index.js']:f.unlink(missing_ok=True)
 print(f'{len(old)} cumulative unique source records; {len(jobs)-errors}/{len(jobs)} upstream checks returned records; {len(additions)} first-seen listings logged')
 if os.environ.get('AGM_FEED_REPORT'):
  Path(os.environ['AGM_FEED_REPORT']).write_text('partial\n' if errors else 'checked\n')
if __name__=='__main__':main()
