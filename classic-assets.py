import hashlib,json,pathlib,subprocess,re
from lxml import html
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin,urlsplit
out=pathlib.Path('dist/classic')
out.mkdir(exist_ok=True)
source=pathlib.Path('/tmp/nabe-live.html')
if not source.exists():
 subprocess.run(['curl','-fsSL','https://7hillsnh.com/','-o',str(source)],check=True)
h=html.parse(str(source))
links={x.get('href'):x.get('id','source') for x in h.xpath('//link[@rel="stylesheet"][@href]')}
links={u:i for u,i in links.items() if urlsplit(u).hostname=='7hillsnh.com' and not any(x in i for x in ['site-preloader','wpedon'])}
extra=['https://7hillsnh.com/wp-content/uploads/2018/08/The-Neighborhood-House-FINAL-Mixed-with-OldSM2-1-300x80.jpg','https://7hillsnh.com/wp-content/uploads/2017/01/AboutUs-1.gif','https://7hillsnh.com/wp-content/uploads/2017/01/Dontate-1.gif','https://7hillsnh.com/wp-content/uploads/2017/01/Programs-1.gif','https://7hillsnh.com/wp-content/uploads/2018/03/sliderBKG3.png']
def local(url):
 a=urlsplit(url);return a.hostname=='7hillsnh.com' and a.path.startswith('/wp-content/')
def basename(url):
 return hashlib.sha256(url.encode()).hexdigest()[:12]+'-'+pathlib.Path(urlsplit(url).path).name
def get(url):
 name=basename(url);p=out/name
 if p.is_file():return '/classic/'+name
 r=subprocess.run(['curl','-fsSL','--max-time','13','--max-filesize','5000000',url,'-o',str(p)+'.tmp'],capture_output=True)
 temp=pathlib.Path(str(p)+'.tmp')
 if r.returncode==0 and temp.is_file() and temp.stat().st_size:
  temp.rename(p);return '/classic/'+name
 temp.unlink(missing_ok=True)
 return None
rx=re.compile(r'url\(\s*[\x27"]?([^\x27"\s)]+)[\x27"]?\s*\)',re.I)
with ThreadPoolExecutor(12) as pool:
 values=dict(zip(links,pool.map(get,links)))
 assets=list(dict.fromkeys(extra+[urljoin(u,v) for u,f in values.items() if f for v in rx.findall((out/pathlib.Path(f).name).read_text(errors='replace')) if not v.startswith(('data:','#')) and local(urljoin(u,v))]))
 have=dict(zip(assets,pool.map(get,assets)))
 for u,f in values.items():
  if not f:continue
  p=out/pathlib.Path(f).name
  css=p.read_text(errors='replace')
  def sub(m):
   v=m.group(1)
   if v.startswith(('data:','#','/classic/')):return m.group(0)
   full=urljoin(u,v)
   if full.startswith('javascript:'):return 'none'
   return 'url("'+(have.get(full) or full)+'")'
  css=rx.sub(sub,css)
  p.write_text(css)
pathlib.Path('classic-resources.json').write_text(json.dumps({'styles':values,'assets':have},indent=2))
print('Localized styles',sum(bool(v) for v in values.values()),'of',len(values),'resources',sum(bool(v) for v in have.values()),'of',len(have))
