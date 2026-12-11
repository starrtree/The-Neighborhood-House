import subprocess, pathlib, json, re, concurrent.futures as cf, urllib.parse as u, hashlib, shutil
from lxml import html, etree
base='https://7hillsnh.com/'
root=pathlib.Path('/tmp/nabe-crawl');root.mkdir(exist_ok=True)
def get(url,dest,seconds=18):
 if dest.exists() and dest.stat().st_size:return True
 p=subprocess.run(['curl','-fsSL','--max-time',str(seconds),'--max-filesize','25000000',url,'-o',str(dest)+'.part'],capture_output=True)
 if p.returncode==0 and pathlib.Path(str(dest)+'.part').stat().st_size:
  pathlib.Path(str(dest)+'.part').rename(dest);return True
 pathlib.Path(str(dest)+'.part').unlink(missing_ok=True);return False
def name(url):return hashlib.sha256(url.encode()).hexdigest()[:14]
def local(url):return u.urlsplit(url).hostname in ('7hillsnh.com','www.7hillsnh.com')
def norm(url):return u.urlunsplit(('https','7hillsnh.com',u.urlsplit(url).path.rstrip('/')+'/', '', ''))
def locs(url):
 d=root/(name(url)+'.xml')
 if not get(url,d):return []
 try:return etree.parse(str(d)).xpath('//*[local-name()="loc"]/text()')
 except:return []
get(base,root/(name(base)+'.html'))
sm=locs(base+'wp-sitemap.xml')
urls={base}
with cf.ThreadPoolExecutor(8) as pool:
 for rows in pool.map(locs,[x for x in sm if 'posts-' in x]):
  urls.update(norm(x) for x in rows if local(x))
def page(url):
 d=root/(name(url)+'.html')
 if not get(url,d):return (url,None)
 try:return (url,html.parse(str(d)).getroot())
 except:return (url,None)
def meta(x):
 a=u.urlsplit(x)
 return local(x) and not a.query and not a.path.startswith(('/wp-','/feed','/comments','/author')) and not re.search(r'\.[a-zA-Z0-9]{2,6}$',a.path) and not re.search(r'/page/\d+/?$',a.path)
pages={}; assets=set()
with cf.ThreadPoolExecutor(12) as pool:
 for round in range(2):
  found=set()
  for url,h in pool.map(page,sorted(urls-set(pages))):
   pages[url]=bool(h is not None)
   if h is None:continue
   for x in h.xpath('//a/@href'):
    x=u.urljoin(url,x)
    if meta(x):found.add(norm(x))
   for x in h.xpath('//img/@src|//img/@data-src|//source/@src|//video/@src|//video/@poster|//a/@href'):
    x=u.urljoin(url,x);a=u.urlsplit(x)
    if local(x) and a.path.startswith('/wp-content/uploads/') and re.search(r'\.(jpe?g|png|gif|webp|avif|svg|ico|pdf|mp4|mp3|webm)$',a.path,re.I):assets.add(u.urlunsplit((a.scheme,a.netloc,a.path,'','')))
   for x in h.xpath('//*[@style]/@style|//img/@srcset|//source/@srcset'):
    for p in re.findall(r'(?:https?://[^\s\x27"(),]+)?/wp-content/uploads/[^\s\x27"(),]+\.(?:jpe?g|png|gif|webp|avif|svg|ico)',x,re.I):
     if local(u.urljoin(url,p)):assets.add(u.urljoin(url,p))
  urls.update(found)
  (root/'pages.json').write_text(json.dumps(pages,indent=2))
  (root/'assets.todo.json').write_text(json.dumps(sorted(assets)))
  print(round,len(pages),sum(pages.values()),len(assets),flush=True)
 (root/'assets').mkdir(exist_ok=True)
 def asset(url):
  p=u.urlsplit(url).path
  dest=root/'assets'/(name(url)+pathlib.Path(p).suffix.lower())
  return (url,dest.name if get(url,dest) else None)
 done={}
 for url,path in pool.map(asset,sorted(assets)):
  done[url]=path
  if len(done)%20==0:(root/'assets.json').write_text(json.dumps(done,indent=2))
 (root/'assets.json').write_text(json.dumps(done,indent=2))
 print('ASSETS',len(done),sum(bool(v) for v in done.values()),flush=True)
