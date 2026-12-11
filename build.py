from lxml import html, etree
from pathlib import Path
from urllib.parse import urlsplit, urljoin, urlunsplit, quote
from html import escape as e
from collections import Counter
import sys,re,json,hashlib,shutil
from PIL import Image, ImageOps
CACHE=Path(sys.argv[1] if len(sys.argv)>1 else "/tmp/nabe-crawl")
OUT=Path('dist')
HOST='7hillsnh.com'; BASE='https://'+HOST+'/'
def hashname(s):return hashlib.sha256(s.encode()).hexdigest()[:14]
def source(path):return BASE+path.strip('/')+('/' if path.strip('/') else '')
def pathkey(p):return '/'+p.strip('/')+'/' if p.strip('/') else '/'
def attrib(p):
 return urlsplit(p).hostname in {HOST,'www.'+HOST}
def norm(s):return ' '.join(str(s or '').split())
def cls(s):return f'contains(concat(" ",normalize-space(@class)," ")," {s} ")'
def txt(el):return norm(el.text_content())
def node(x):return html.fragment_fromstring(x)
def ser(x):return html.tostring(x,encoding='unicode',method='html',with_tail=False)
def tags(h,q):return h.xpath(q)
def load(p,default):
 try:return json.loads(p.read_text())
 except (FileNotFoundError,ValueError):return default
paths={pathkey(urlsplit(x).path):CACHE/(hashname(x)+'.html') for x,v in load(CACHE/'pages.json',{}).items() if v}
paths={p:f for p,f in paths.items() if b'<body' in f.read_bytes().lower()}
for p in ['','staff','board-and-partners','contact','donate','programs-services']:
 x=Path('/tmp/nabe-'+(p or 'live')+'.html')
 if x.exists():paths.setdefault(pathkey(p),x)
home=html.parse(str(paths['/'])).getroot()
nav_src=home.xpath('//*[@id="avia-menu"]')[0]
warnings=Counter(); used=set(); localized={}; originals=load(CACHE/'assets.json',{})
for x in load(CACHE/'assets.todo.json',[]):
 if x not in originals:
  f=hashname(x)+Path(urlsplit(x).path).suffix.lower()
  if (CACHE/'assets'/f).is_file():originals[x]=f
def image(url, origin):
 if url.startswith("/media/"):return url
 target=urljoin(origin,url)
 if not attrib(target):return target
 pu=urlsplit(target)
 canon=urlunsplit(('https',HOST,pu.path,'',''))
 if localized.get(canon):return localized[canon]
 f=originals.get(canon)
 if not f:return target
 src=CACHE/'assets'/f
 if not src.is_file():return target
 ext=src.suffix.casefold()
 if ext in ('.jpg','.jpeg','.png','.webp','.avif'):
  try:
   im=ImageOps.exif_transpose(Image.open(src))
   im.thumbnail((1800,1600), Image.Resampling.LANCZOS)
   if im.mode not in ('RGB','RGBA'): im=im.convert('RGBA' if 'transparency' in im.info else 'RGB')
   dest=OUT/'media'/(src.stem+'.webp')
   if not dest.is_file():im.save(dest,'WEBP',quality=86,method=3)
  except Exception:return target
 else:
  dest=OUT/'media'/src.name
  if not dest.is_file():shutil.copyfile(src,dest)
 localized[canon]='/media/'+dest.name
 return localized[canon]
def href(value,origin):
 if not value:return '#'
 if value.startswith('#'):return value
 dest=urljoin(origin,value); p=urlsplit(dest)
 if p.scheme not in ('http','https','mailto','tel'):return '#'
 if attrib(dest):
  if p.path.startswith('/wp-content/uploads/'): return image(dest,origin)
  key=pathkey(p.path)
  if key in paths and not p.query and key not in ('/cart/','/checkout/','/my-account/'):return key+('#'+p.fragment if p.fragment else '')
 return dest
def navbar(uls, origin, top=True):
 parts=[]
 for li in uls.xpath('./li'):
  a=li.find('a')
  if a is None:continue
  val=a.get('href','')
  if val in ('#','?s='):continue
  t=a.xpath('./span[contains(@class,"avia-menu-text")]/text()')
  label=norm(t[0] if t else a.text_content())
  dest=href(val,origin)
  current=' aria-current="page"' if dest==urlsplit(origin).path else ''
  link=f'<a href="{e(dest,quote=True)}"{current}>{e(label)}</a>'
  children=li.find('ul')
  if children is not None:
   parts.append(f'<li><details><summary>{e(label)}</summary><ul><li class="parent-link">{link}</li>{navbar(children,origin,False)}</ul></details></li>')
  else:parts.append(f'<li>{link}</li>')
 return ''.join(parts)
def safe_link(h, label, klass=''):
 return f'<a class="{e(klass)}" href="{e(h,quote=True)}">{e(label)}</a>'
def sanitize(h,origin):
 for x in list(h.xpath('.//script|.//style|.//noscript|.//link|.//meta|.//iframe|.//object|.//embed|.//svg|.//button|.//input|.//select|.//textarea|.//comment()')):
  if x.getparent() is not None:x.getparent().remove(x)
 for x in h.iter():
  if not isinstance(x.tag,str):continue
  keep_live=x.get('data-live') is not None
  for att in list(x.attrib):
   if att.startswith('on') or att.startswith('data-') or att in ('style','hidden','inert','aria-hidden','tabindex','autoplay','srcdoc','srcset','sizes','form','ping'):
    x.attrib.pop(att,None)
  if x.tag=='a' and x.get('href'):
   if not keep_live:x.set('href',href(x.get('href'),origin))
   if x.get('target')=='_blank':x.set('rel','noopener noreferrer')
  if x.tag in ('img','audio','video','source') and x.get('src'):
   old=x.get('src')
   if old.startswith('data:'):
    x.attrib.pop('src',None)
   else:
    target=image(old,origin);x.set('src',target);used.add(target)
   if x.tag=='img':
    x.set('loading','lazy');x.set('decoding','async');x.attrib.pop('height',None);x.attrib.pop('width',None)
   if x.tag in ('audio','video'):x.set('controls','');x.set('preload','none')
  if x.tag=='video' and x.get('poster'):x.set('poster',image(x.get('poster'),origin))
  if x.tag not in ('img','video','audio','source'):x.attrib.pop('src',None)
 return h
def replace_integrations(h,origin,p):
 for f in list(h.xpath('.//form')):
  if f.getparent() is None:continue
  ispay=p=='/donate/' or 'paypal.com' in f.get('action','')
  title='Continue to the official donation page' if ispay else 'Open the live form'
  notice='Donations are completed on the live site.' if ispay else 'To submit a form, use the live site.'
  live=safe_link(source(p),title,'button').replace('<a ', '<a data-live="1" ',1)
  f.getparent().replace(f,node(f'<div class="form-handoff"><p>{notice}</p>{live}</div>'))
 for frame in list(h.xpath('.//iframe')):
  src=frame.get('src') or frame.get('data-src') or ''
  if not src and frame.getparent() is not None: frame.getparent().remove(frame);continue
  tag='Open map' if ('google.' in src and 'maps' in src) else 'Open calendar' if 'calendar.google' in src else 'Open embedded content'
  if frame.getparent() is not None:frame.getparent().replace(frame,node(safe_link(href(src,origin),tag,'button secondary')))
def images_div(anchors, origin, css='photo-grid'):
 cards=[]
 for a in anchors:
  imgs=a.xpath('.//img[@src]')
  if not imgs:continue
  label=norm(' '.join(a.xpath('.//h2//text()|.//h3//text()|.//*[contains(@class,"aviaccordion-title")]//text()'))) or a.get('title') or imgs[0].get('alt') or txt(a)
  if not label:continue
  dest=href(a.get('href'),origin)
  pic=image(imgs[0].get('src'),origin);used.add(pic)
  cards.append(f'<a class="{"service-card" if css=="service-grid" else "photo-card"} reveal" href="{e(dest,quote=True)}"><img src="{e(pic,quote=True)}" loading="lazy" alt=""><strong>{e(label.strip())}</strong></a>')
 return f'<div class="{css}">{"".join(cards)}</div>' if cards else ''
def extract_team(h,origin):
 blocks=[]
 for s in list(h.xpath(f'.//*[ {cls("avia-team-member")} ]')):
  names=s.xpath(f'.//*[ {cls("team-member-name")} ]')
  if not names:continue
  name=txt(names[0]); roles=s.xpath(f'.//*[ {cls("team-member-job-title")} ]')
  role=txt(roles[0]) if roles else ''
  desc=s.xpath(f'.//*[ {cls("team-member-description")} ]')
  bios=''.join(ser(d) for d in desc)
  imgs=s.xpath('.//img[@src]')
  if imgs:
   pic=imgs[0].get('src'); portrait=f'<img class="team-photo" loading="lazy" src="{e(pic,quote=True)}" alt="{e(name,quote=True)}">'
  else:
   initials=''.join(x[0] for x in re.sub(r'^(?:Mrs?|Ms|Dr)\.\s*','',name).split()[:2])
   portrait=f'<div class="placeholder" aria-hidden="true">{e(initials)}</div>'
  blocks.append(f'<article class="team-card reveal">{portrait}<div class="team-copy"><h2>{e(name)}</h2><div class="team-member-job-title">{e(role)}</div>{bios}</div></article>')
  s.getparent().remove(s)
 return '<div class="team-grid">'+''.join(blocks)+'</div>'
def filt(h):
 for x in list(h.xpath('./*')):
  if x.tag in ('script','footer') or x.get('id')=='socket' or x.get('id','').startswith('layer_slider_') or 'avia-post-nav' in (x.get('class','')):
   h.remove(x)
 for x in list(h.xpath('.//main')):x.tag='div'
 for x in list(h.xpath(f'.//*[{cls("image-overlay")} or {cls("avia-slideshow-dots")} or {cls("avia-slideshow-arrows")} or {cls("avia-post-nav")} or {cls("team-member-image")} or {cls("avia-slideshow-controls")}]')):
  if x.getparent() is not None:x.getparent().remove(x)
def clean_page(h,p):
 origin=source(p)
 title=norm(' '.join(h.xpath('//title/text()')))
 title=re.sub(r'\s+[–|—-]\s+(?:The Neighborhood House|Seven Hills Neighborhood Houses?).*','',title).strip() or p.strip('/').split('/')[-1].replace('-',' ').title()
 if p=='/staff/':title='Staff'
 if p=='/board-and-partners/':title='Board and Partners'
 if p=='/':title='The Neighborhood House'
 main=(h.xpath('//*[@id="main"]|//main') or h.xpath('//body'))[0]
 if main is None:return
 canonical=h.xpath('//link[@rel="canonical"]/@href')
 if canonical and pathkey(urlsplit(canonical[0]).path)!=p:warnings['canonical variants']+=1
 # Recover the hero photograph and named card links from the original home accordion.
 special=''
 if p=='/':
  pics=main.xpath('.//div[@id="accordion_slider_1"]//a[.//img]')
  if pics:
   special=images_div(pics,origin)
   for x in main.xpath('.//div[@id="accordion_slider_1"]'):x.getparent().remove(x)
 if p=='/programs-services/':
  for x in main.xpath(f'.//*[{cls("avia-accordion")}][.//a[.//img]]'):
   special=images_div(x.xpath('.//a[.//img]'),origin,'service-grid') or special
   if special:
    x.getparent().replace(x,node(special));special=''
 replace_integrations(main,origin,p)
 sanitize(main,origin)
 staff=extract_team(main,origin) if p in ('/staff/','/board-and-partners/') else ''
 filt(main)
 for v in main.xpath('.//h1'):
  if txt(v).strip().lower()==title.lower():v.drop_tree()
  else:v.tag='h2'
 sections=[]
 for x in main:
  if not isinstance(x.tag,str):continue
  if p=='/' and x.get('id')=='after_section_1':
   x.set('class',(x.get('class','')+' home-news').strip())
  if p=='/' and x.xpath('.//dl[.//a[contains(@href,"calendar/event")]]'):
   x.set('class',(x.get('class','')+' home-calendar').strip())
   x.insert(0,node('<div class="form-handoff"><p>Events shown here are a snapshot.</p><a class="button" href="https://7hillsnh.com/calendar/">Open the live calendar</a></div>'))
  if not txt(x) and not x.xpath('.//img[@src]|.//video|.//audio'):continue
  x.set('class',(x.get('class','')+' reveal').strip())
  sections.append(ser(x))
 contents=''.join(sections)
 if p=='/calendar/':contents=f'<div class="form-handoff">{safe_link(source(p),"Open the live calendar","button")}</div>'+contents
 if p in ('/cart/','/checkout/','/my-account/'):contents=f'<div class="form-handoff">{safe_link(source(p),"Open the official page","button")}</div>'
 if p=='/':
  hero_asset=image('https://7hillsnh.com/wp-content/uploads/2020/07/20180414_135351-1210x423.jpg',origin);used.add(hero_asset)
  actions=''.join(safe_link(href(u,origin),label,k) for u,label,k in [('/programs-services/','Programs & Services','button'),('/about/','About','button secondary'),('/contact/','Contact','button secondary')])
  head=f'<section class="hero"><img class="hero-photo" src="{e(hero_asset,quote=True)}" alt="" fetchpriority="high"><div class="wd"><span class="eyebrow">West End · Cincinnati</span><h1>The Neighborhood House</h1><div class="actions">{actions}</div></div></section>'
  contents=special+contents
 else:head=f'<header class="page-top"><div class="wd"><span class="eyebrow">The Neighborhood House</span><h1>{e(title)}</h1></div></header>'
 logo='<img src="/media/neighborhood-house-logo.webp" alt=""><span>The Neighborhood<br>House</span>'
 nav=navbar(nav_src,origin)
 nav+=f'<li>{safe_link(BASE+"?s=","Search")}</li>'
 footlinks=''.join(safe_link(href(x,origin),t) for x,t in [('/programs-services/','Programs & Services'),('/about/','About'),('/donate/','Donate'),('/contact/','Contact'),('/cart/','Shopping Cart')])
 social=[]
 for a in h.xpath('//a[@href]'):
  url=a.get('href')
  if any(s in url for s in ('facebook.com/','instagram.com/','twitter.com/','youtube.com/','linkedin.com/')) and 'share' not in url and url not in [v for v,_ in social]:
   net=urlsplit(url).hostname or ''
   label=next((n for n in ('Facebook','Instagram','Twitter','YouTube','LinkedIn') if n.lower() in net),None)
   if label:social.append((url,label))
 for u,t in social[:5]:footlinks+=safe_link(href(u,origin),t)
 htmltext=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{e(title)}{' | The Neighborhood House' if p!='/' else ''}</title><link rel="icon" href="/media/neighborhood-house-logo.webp"><link rel="stylesheet" href="/house.css"><script src="/house.js" defer></script></head><body><a class="skip" href="#content">Skip to content</a><div class="meter" aria-hidden="true"></div><div class="utility"><div class="bar"><span>Private website review</span>{safe_link('tel:+15134075362','513-407-5362')}</div></div><header class="site-head"><div class="bar"><a class="brand" href="/">{logo}</a><button class="nav-toggle" type="button" aria-expanded="false" aria-controls="primary">Menu</button><nav class="primary" id="primary" aria-label="Main navigation"><ul>{nav}</ul></nav>{safe_link(href('/donate/',origin),'Donate','pill')}</div></header><main id="content">{head}<div class="wd prose">{staff}{contents}<div class="source-note">{safe_link(origin,'View this page on the live site')}</div></div></main><footer class="site-foot"><div class="wd"><div class="foot-row"><a class="brand" href="/">{logo}</a><div class="foot-links">{footlinks}</div></div><small>The Neighborhood House · Cincinnati, Ohio</small></div></footer></body></html>'''
 out=OUT/p.strip('/')/'index.html'
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(htmltext)
 return {'path':p,'title':title,'body_chars':len(txt(main))}
OUT.mkdir(exist_ok=True);(OUT/'media').mkdir(exist_ok=True)
# Preserve gathered files even if not used in the primary layout; all stay private.
for url,f in originals.items():
 if f:image(url,BASE)
report=[]
for p,f in sorted(paths.items()):
 try:
  h=html.parse(str(f)).getroot();r=clean_page(h,p)
  if r:report.append(r)
 except Exception as err:
  print('PAGE ERROR',p,type(err).__name__,str(err)[:160])
counts={'pages':len(report),'localized_files':len(localized),'captured_upload_urls':len(originals),'local_files_used_in_markup':sum(x.startswith('/media/') for x in used),'source_image_urls_used':sum(not x.startswith('/media/') for x in used),'source':BASE,'warnings':dict(warnings)}
Path('review-audit.json').write_text(json.dumps({'totals':counts,'pages':report,'failed_assets':[k for k,v in originals.items() if not v]},indent=2))
print(json.dumps(counts))
