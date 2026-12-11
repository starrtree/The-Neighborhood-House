"""Editorial treatment for evergreen information pages; preserves source prose and links."""
import re
from lxml import html
from html import escape

EVERGREEN={'about','programs-services','trauma-recovery-center','victims-of-crime-advocates-voca','volunteer-opportunities','volunteers','facilities','community-building','community-kitchen','tif-district','covid-19-resources','health-resources','childcare-at-the-neighborhood-houses'}
ABOUT_TERMS=r'Since 1961|West End Community|901 Findlay Street|18,000 square foot|2,500\s*[–—-]\s*3,000|quality of life|health and prosperity'
TERMS=re.compile(r'(?i)(community gathering space|West End Quality of Life Plan|Place Matters|social capital surveys|community share-outs|vulnerable communities|coping skills|community members|quality of life|counseling|court support|financial assistance|food pantry|micro-loan|public assistance|community benefits agreement|'+ABOUT_TERMS+')')

def T(e):return ' '.join(e.text_content().split())
def class_(e,name):e.set('class',(e.get('class','')+' '+name).strip())
def findklass(name):return f'contains(concat(" ",normalize-space(@class)," ")," {name} ")'
def wrap_terms(el,limit=3):
    count=0
    for x in list(el.iter()):
        if not isinstance(x.tag,str) or x.tag in ('script','style','code') or x.xpath('ancestor::a|ancestor::strong|ancestor::mark|ancestor::button'):continue
        for key in ('text','tail'):
            txt=getattr(x,key)
            if not txt or (key=='tail' and x is el) or (key=='text' and x.tag in ('a','strong','mark','button')) or count>=limit:continue
            matches=list(TERMS.finditer(txt))[:limit-count]
            if not matches:continue
            setattr(x,key,txt[:matches[0].start()])
            idx=0
            for j,m in enumerate(matches):
                mark=html.Element('mark',{'class':'nh-ink'})
                mark.text=m.group()
                mark.tail=txt[m.end():(matches[j+1].start() if j+1<len(matches) else len(txt))]
                if key=='text':x.insert(idx,mark);idx+=1
                else:
                    x.addnext(mark)
                    x=mark
                count+=1

def prose(h,main,p):
    slug=p.strip('/')
    if slug not in EVERGREEN and not slug.startswith('programs-services/'):return
    blocks=[e for e in main.xpath(f'.//*[{findklass("avia_textblock")}]') if len(T(e))>=145]
    if not blocks:return
    class_(h.xpath('//body')[0],'nh-editorial')
    eyebrow,title,deck=('Get involved',None,'') if 'volunteer' in slug else ('Our work',None,'')
    if slug=='about':eyebrow,title,deck='Rooted in the West End','The Seven Hills Neighborhood Houses Center','A gathering place and social services resource for Cincinnati’s West End.'
    elif slug=='programs-services/community-development-leadership':eyebrow,title,deck='Programs & Services',None,'Community partnerships, neighborhood plans, and resources for local businesses.'
    elif slug.startswith('programs-services/'):eyebrow='Programs & Services'
    elif slug=='programs-services':eyebrow='The Neighborhood House'
    heads=main.xpath(f'.//*[{findklass("av-special-heading-tag")}]')
    source=heads[0] if heads else None
    if not title:title=T(source) if source is not None else (h.xpath('/html/head/title/text()') or [slug])[0].split(' – ')[0]
    if not title:return
    if source is not None:
        target=source.getparent()
        if any(T(child) for child in target if child is not source):target=source
        class_(target,'nh-legacy-title')
    if slug=='about':
        for node in main.xpath('.//h3'):
            if T(node)==title:class_(node,'nh-legacy-title')
    header=html.fragment_fromstring(f'<header class="nh-story-head"><div class="nh-story-inner"><p class="nh-kicker">{escape(eyebrow)}</p><h1>{escape(title)}</h1>'+ (f'<p class="nh-deck">{escape(deck)}</p>' if deck else '')+'<span class="nh-stroke" aria-hidden="true"></span></div></header>')
    main.insert(0,header)
    if slug=='about':
        overview=next((b for b in blocks if 'Since 1961' in T(b)),None)
        if overview is not None:
            anchors=[]
            for child in list(overview):
                if child.tag in ('h2','h3','h4','h5') and T(child):
                    child.tag='h2'
                    ident='nh-'+re.sub(r'[^a-z0-9]+','-',T(child).lower()).strip('-')
                    child.set('id',ident);anchors.append((ident,T(child)))
                    if T(child).lower() in ('mission','vision'):
                        lead=child.getnext()
                        if lead is not None and lead.tag=='p':class_(lead,'nh-pull')
            if anchors:
                jumps=''.join(f'<a href="#{i}">{escape(s)}</a>' for i,s in anchors)
                header.addnext(html.fragment_fromstring(f'<nav class="nh-story-jumps" aria-label="On this page"><span>On this page</span>{jumps}</nav>'))
            for li in overview.xpath('./ul/li[./ul]'):
                li.text=li.text.strip() if li.text else ''
                if li.text:
                    name=html.Element('strong');name.text=li.text;li.text='';li.insert(0,name)
            intro=next((e for e in overview.xpath('./p') if 'Since 1961' in T(e)),None)
            if intro is not None:class_(intro,'nh-lead')
    for b in blocks:
        class_(b,'nh-prose')
        for ul in b.xpath('./ul[./li]'):
            if not any(T(li) for li in ul.xpath('./li')):continue
            class_(ul,'nh-list')
            for li in ul.xpath('./li'):
                if len(T(li))>30:class_(li,'nh-point')
        for el in b.xpath('./p|./ul/li'):
            txt=T(el)
            if not txt or el.xpath('.//div[.//img]'):continue
            if re.fullmatch('_+',txt):class_(el,'nh-legacy-title');continue
            if slug=='programs-services/community-development-leadership' and txt=='Business Resources':
                el.tag='h2';el.set('id','nh-business-resources');continue
            wrap_terms(el,5 if 'Since 1961' in txt else 2)
        if slug=='programs-services/community-development-leadership' and b.xpath('./ul/li[strong]'):
            class_(b,'nh-resource')
            group=None
            for el in list(b):
                if el.tag=='div' and 'avia-button-wrap' in el.get('class',''):
                    if group is None:
                        group=html.Element('div',{'class':'nh-resource-links'})
                        el.addprevious(group)
                    group.append(el)
                elif el.tag=='br' or (el.tag=='p' and not T(el) and not len(el)):
                    el.drop_tree()
                else:group=None
