from pathlib import Path
from lxml import html
from collections import Counter
from urllib.parse import urlsplit
import json
web=Path('dist')
stats=Counter()
missing=[]
for f in web.rglob('index.html'):
 page=html.parse(str(f));stats['pages']+=1
 for url in page.xpath('//a/@href|//img/@src|//script/@src|//link[@rel="stylesheet"]/@href'):
  if url.startswith('/') and not url.startswith('//'):
   stats['local_references_verified']+=1
   dest=web/urlsplit(url).path.lstrip('/')
   if not dest.is_file() and not (dest/'index.html').is_file():missing.append((str(f),url))
def get(p):return html.parse(str(web/p.strip('/')/'index.html'))
main=get('/')
assert main.xpath('//*[@class="classic-hero-actions"]/a/@href') == ['/about/', '/donate/', '/programs-services/']
assert main.xpath('//*[@class="we-page-directory"]//a[contains(@class,"classic-panel")]/@href') == ['/programs-services/', '/about/', '/donate/', '/contact/']
assert main.xpath('//*[@class="we-notice"]//a/@href') == ['/request-for-proposals-rfp-financial-management-consulting-services/']
assert main.xpath('//*[@id="main"]//a[contains(@href,"list-manage.com/subscribe")]')
assert main.xpath('//*[@id="home-program-areas"]//a[contains(@class,"classic-panel")]/@href') == get('/programs-services/').xpath('//a[contains(@class,"classic-panel")]/@href')
for srcset in get('/staff/').xpath('//*[@class="we-team-grid"]//img/@srcset'):
 for candidate in srcset.split(','):
  assert (web / candidate.strip().split()[0].lstrip('/')).is_file()
for p in ['/about/','/programs-services/','/staff/','/board-and-partners/','/news/','/calendar/','/contact/','/donate/','/trauma-recovery-center/']:
 assert get(p).xpath('//*[@id="main"]'),p
programs=get('/programs-services/')
panels=programs.xpath('//a[contains(@class,"classic-panel")]/@href')
assert len(panels)==6 and '/programs-services/advocacy/' in panels
for p,n in {'staff':13,'board-and-partners':6}.items():
 assert len(get(p).xpath('//section[contains(concat(" ", normalize-space(@class), " "), " avia-team-member ")]'))==n,p
for p in ('contact','donate','calendar'):
 assert f'https://7hillsnh.com/{p}/' in get(p).xpath('//*[contains(@class,"classic-handoff")]//a/@href')
assert not missing,missing[:25]
assert not list(web.rglob('*.part'))
print(json.dumps(stats,indent=2))
