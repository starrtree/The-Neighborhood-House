from lxml import html,etree
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit,urljoin
from html import escape
import hashlib,json,re,sys,copy
from editorial import prose
from page_layouts import apply_layout
from west_end import redesign
CACHE=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/nabe-crawl')
OUT=Path('dist')
BASE='https://7hillsnh.com/'
HOST='7hillsnh.com'
def key(s):return '/'+s.strip('/')+'/' if s.strip('/') else '/'
def H(s):return hashlib.sha256(s.encode()).hexdigest()[:14]
def load(p,d={}):
 try:return json.loads(p.read_text())
 except (FileNotFoundError,ValueError):return d
def E(s):return escape(str(s),quote=True)
def N(s):return html.fragment_fromstring(s)
def label(s):return ' '.join(s.text_content().split())
def has(s):return f'contains(concat(" ", normalize-space(@class), " "), " {s} ")'
def host(u):return urlsplit(u).hostname in (HOST,'www.'+HOST)
paths={p:f for u,v in load(CACHE/'pages.json').items() if v for p,f in [(key(urlsplit(u).path),CACHE/(H(u)+'.html'))] if (OUT/p.strip('/')/'index.html').exists() and f.exists()}
resources=load(Path('classic-resources.json'))
assets=resources.get('assets',{})
styles=resources.get('styles',{})
def asset(s,origin):
 if not s or s.startswith(('data:','#','/classic/','/media/')):return s
 u=urljoin(origin,s)
 if not host(u):return u if urlsplit(u).scheme in ('https','http') else ''
 a=urlsplit(u); canon=urlunsplit(('https',HOST,a.path,'',''))
 if assets.get(u) or assets.get(canon):return assets.get(u) or assets.get(canon)
 name=H(canon)
 for f in [OUT/'media'/(name+'.webp'),OUT/'media'/(name+Path(a.path).suffix.lower())]:
  if f.is_file():return '/media/'+f.name
 return u
def link(s,origin):
 if s.startswith('#'):return s
 u=urljoin(origin,s);a=urlsplit(u)
 if a.scheme not in ('http','https','mailto','tel'):return '#'
 if host(u):
  p=key(a.path)
  if a.path.startswith('/wp-content/uploads/'):return asset(u,origin)
  if not a.query and p in paths and p not in ('/cart/','/checkout/','/my-account/'):return p+('#'+a.fragment if a.fragment else '')
 return u
rx=re.compile(r'url\(\s*[\x27"]?([^\x27"\s)]+)[\x27"]?\s*\)',re.I)
def css(s,origin):
 def replacer(m):
  u=m.group(1)
  return m.group(0) if u.startswith(('data:','#')) else 'url("'+E(asset(u,origin))+'")'
 return rx.sub(replacer,s)
def live(p):
 return BASE+p.strip('/')+('/' if p.strip('/') else '')
def nav_markup(ul,origin):
 result=[]
 for li in ul.xpath('./li'):
  a=li.find('a')
  if a is None or a.get('href','') in ('#','?s='):continue
  url=link(a.get('href',''),origin)
  name=label(a)
  inner=li.find('ul')
  current=' aria-current="page"' if url==urlsplit(origin).path else ''
  result.append(f'<li><a href="{E(url)}"{current}>{E(name)}</a>'+ (f'<button class="classic-expand" type="button" aria-label="Show {E(name)} links" aria-expanded="false"></button><ul hidden>{nav_markup(inner,origin)}</ul>' if inner is not None else '')+'</li>')
 return ''.join(result)
def header(h,p):
 origin=live(p)
 nav=h.xpath('//*[@id="avia-menu"]')
 nav=nav_markup(nav[0],origin) if nav else ''
 return N(f'''<header class="classic-header"><div class="classic-bar"><div><span>Call us now: <a href="tel:+15134075362">513-407-5362</a></span><nav aria-label="Quick links"><a href="/contact/">Contact</a><a href="/donate/">Donate</a></nav></div></div><div class="classic-mainbar"><a href="/" class="classic-logo" aria-label="The Neighborhood House home"><img class="nh-symbol" src="/classic/nabe-silhouette-original.jpg" alt="" width="500" height="441"><img class="nh-wordmark" src="/classic/nabe-wordmark-original.png" alt="The Neighborhood House" width="914" height="303"></a><nav id="classic-nav" class="classic-nav" aria-label="Main navigation"><ul>{nav}</ul></nav><a class="classic-search" href="https://7hillsnh.com/?s=" aria-label="Search the live site"></a><button class="classic-menu" aria-expanded="false" aria-controls="classic-nav" type="button" aria-label="Menu"><span></span><span></span><span></span></button><a class="classic-cart" href="https://7hillsnh.com/cart/" aria-label="Shopping cart">🛒</a></div></header>''')
def hero(h):
 a=[('About Us','/about/','AboutUs-1.gif'),('Donate','/donate/','Dontate-1.gif'),('Programs & Services','/programs-services/','Programs-1.gif')]
 photo=assets.get('https://7hillsnh.com/wp-content/uploads/2018/03/sliderBKG3.png') or '/classic/hero-reference.png'
 tiles=''.join(f'<a href="{u}"><img src="{E(asset("https://7hillsnh.com/wp-content/uploads/2017/01/"+f,BASE))}" alt="{E(n)}" width="471" height="157"></a>' for n,u,f in a)
 return N(f'<section class="classic-hero" aria-label="The Neighborhood House"><div class="classic-hero-actions">{tiles}</div><img class="classic-hero-photo" src="{E(photo)}" alt="Children together on the steps. Building strong communities one family at a time." width="921" height="470" fetchpriority="high"></section>')
def swap(x,y):
 if x.getparent() is not None:y.tail=x.tail;x.getparent().replace(x,y)
def accordion(el,origin):
 cards=[]
 for a in el.xpath('.//a[.//img]'):
  title=a.xpath(f'.//*[{has("aviaccordion-title")}]')
  lab=label(title[0]) if title else label(a)
  img=a.xpath('.//img[@src]')
  if not img or not lab:continue
  cards.append(f'<a class="classic-panel" href="{E(link(a.get("href",""),origin))}"><img src="{E(asset(img[0].get("src"),origin))}" alt="" loading="lazy"><span>{E(lab)}</span></a>')
 if not cards:return
 target=el.get('id') or 'nh-slides'
 swap(el,N(f'<section class="classic-accordion" id="{E(target)}" aria-label="Browse programs and pages"><div class="classic-track">{"".join(cards)}</div><div class="classic-slide-controls"><button aria-label="Previous panel" type="button" data-slide="-1">‹</button><button aria-label="Next panel" type="button" data-slide="1">›</button></div></section>'))
def transform(p,f):
 origin=live(p)
 d=html.parse(str(f)); h=d.getroot()
 body=(h.xpath('//body') or [None])[0]
 head=(h.xpath('//head') or [None])[0]
 main=(h.xpath('//*[@id="main"]') or [None])[0]
 if body is None or head is None or main is None:return False
 # Keep the original generated theme CSS and the page-specific builder layout.
 for x in list(h.xpath('//script|//noscript|//base|//object|//embed|//comment()|//meta[@http-equiv]|//link[not(@rel="stylesheet") and not(@rel="icon")]|//style[contains(text(),"wp-emoji")]')):
  if x.getparent() is not None:x.getparent().remove(x)
 for x in h.xpath('//link[@rel="stylesheet"][@href]'):
  u=x.get('href')
  if urlsplit(u).hostname not in (HOST,'fonts.googleapis.com'):x.drop_tree();continue
  x.set('href',styles.get(u) or u)
 for x in h.xpath('//style'):
  x.text=css(x.text or '',origin)
 original=h.xpath('//*[@id="header"]')
 if original:swap(original[0],header(h,p))
 home=h.xpath('//*[@id="layer_slider_1"]') if p=='/' else []
 if home:swap(home[0],hero(h))
 for x in list(h.xpath(f'//*[{has("avia-accordion")}][.//a[.//img]]')):accordion(x,origin)
 for x in list(h.xpath('//form')):
  ispay=p=='/donate/' or 'paypal.com' in x.get('action','')
  tag='Continue to the official donation page' if ispay else 'Open the live form'
  swap(x,N(f'<p class="classic-handoff"><a data-live="true" href="{E(origin)}">{tag}</a></p>'))
 for x in list(h.xpath('//iframe')):
  s=x.get('src') or x.get('data-src') or ''
  if not s:x.drop_tree();continue
  swap(x,N(f'<p class="classic-handoff"><a data-live="true" href="{E(link(s,origin))}">Open {"live calendar" if "calendar.google" in s else "embedded content"}</a></p>'))
 if p=='/':
  for widget in main.xpath('.//*[contains(@class,"simcal-calendar-list")]'):
   swap(widget,N('<div class="classic-calendar-live"><p>See what’s coming up at The Neighborhood House.</p><a data-live="true" href="https://7hillsnh.com/calendar/">View the current calendar</a></div>'))
 if p=='/calendar/':main.insert(0,N(f'<p class="classic-handoff"><a data-live="true" href="{origin}">Open the live calendar</a></p>'))
 for x in list(h.xpath('//*[@id="fb-root"]|//*[@id="wpadminbar"]|//*[starts-with(@id,"cookie-law")]')):
  x.drop_tree()
 for x in h.iter():
  if not isinstance(x.tag,str):continue
  for a in list(x.attrib):
   if a.lower().startswith('on') or a in ('srcdoc','autoplay','ping'):x.attrib.pop(a,None)
  if x.get('href') and x.tag!='link' and not x.get('data-live'):x.set('href',link(x.get('href'),origin))
  if x.get('target')=='_blank':x.set('rel','noopener noreferrer')
  if x.get('src') and x.tag in ('img','audio','video','source','track'):x.set('src',asset(x.get('src'),origin))
  if x.get('poster'):x.set('poster',asset(x.get('poster'),origin))
  if x.get('style'):x.set('style',css(x.get('style'),origin))
  for a in ('srcset','data-srcset','data-sizes'):
   if x.tag in ('img','source'):x.attrib.pop(a,None)
  if x.tag=='img' and not x.get('src'):x.set('src',asset(x.get('data-src') or '',origin))
  if x.tag=='svg':
   for child in list(x.xpath('.//*[local-name()="script" or local-name()="foreignObject" or local-name()="use"]')):child.getparent().remove(child)
  if x.tag in ('video','audio'):x.set('controls','');x.set('preload','none')
  if x.get('class','').find('avia-lazy')>=0 and x.tag=='img':x.set('class',x.get('class').replace('avia-lazy-loading','classic-loaded'))
 for x in h.xpath('//meta[@name="robots"]'):x.drop_tree()
 head.append(N('<meta name="robots" content="noindex,nofollow">'))
 head.append(N('<link rel="stylesheet" href="/classic/faithful.css?v=4">'))
 head.append(N('<script src="/classic/faithful.js?v=4" defer></script>'))
 body.set('class',body.get('class','')+' classic-preview'+(' classic-team-page' if p in ('/staff/','/board-and-partners/') else ''))
 body.insert(0,N('<a class="classic-skip" href="#main">Skip to content</a>'))
 main.set('role','main')
 main.set('tabindex','-1')
 if p in ('/board-and-partners/','/programs-services/'):
  titles=main.xpath(f'.//*[{has("av-special-heading-tag")}]')
  if titles:titles[0].tag='h1';titles[0].set('class',titles[0].get('class','')+' classic-page-title')
 if p=='/staff/':
  wrap=main.xpath(f'.//*[{has("container_wrap_first")}]')
  (wrap[0] if wrap else main).insert(0,N('<div class="classic-directory-heading"><h1>Staff</h1></div>'))
 if p in ('/staff/','/board-and-partners/'):
  for s in h.xpath(f'//*[{has("avia-team-member")}]'):
   if not s.xpath('.//img[@src]'):
    name=s.xpath(f'.//*[{has("team-member-name")}]')
    who=label(name[0]) if name else ''
    initials=''.join(x[0] for x in re.sub(r'^(?:Mrs?|Ms|Dr)\.\s*','',who).split()[:2])
    s.insert(0,N(f'<div class="classic-portrait-placeholder" aria-hidden="true">{E(initials)}</div>'))
 prose(h,main,p)
 apply_layout(h,main,p)
 redesign(h,main,p)
 f=OUT/p.strip('/')/'index.html'
 f.write_text(html.tostring(h,encoding='unicode',doctype='<!doctype html>'))
 return True
count=0
for p,f in sorted(paths.items()):
 if transform(p,f):count+=1
print('Original layouts restored:',count)
